"""Pixibox Live Bridge — Socket.IO v4 client for Blender.

Connects to the server's /bridge Socket.IO namespace using raw WebSocket
(Engine.IO v4 protocol). No python-socketio dependency — uses only
websocket-client which is a single pip install.

Protocol summary (Engine.IO v4 over WebSocket):
  Engine.IO packets:  0=open  2=ping  3=pong  4=message
  Socket.IO packets:  0=connect  2=event  (prefixed inside EIO message packet)

Install:
  Blender ≥ 4.x ships its own Python — install websocket-client into it:
    <blender-python>/bin/python -m pip install websocket-client
  On macOS for Blender 5.x:
    /Applications/Blender.app/Contents/Resources/5.1/python/bin/python3.11 -m pip install websocket-client

See server/src/sockets/index.ts  initBridgeNamespace() for the backend.
"""

import json
import os
import re
import threading
import time
import queue
import tempfile
from typing import Optional, Callable, Any, Dict, List
import ssl

try:
    import websocket  # websocket-client
except ImportError:
    websocket = None


class PixiboxLiveBridge:
    """Socket.IO client for the /bridge namespace.

    Uses a background thread for the WebSocket connection and a
    thread-safe message queue that Blender operators drain via a timer.
    """

    # Default server origin — override via constructor
    BASE_URL = "wss://pixibox.ai"
    RECONNECT_DELAY = 5
    MAX_RECONNECT_ATTEMPTS = 10

    def __init__(self, api_key: str, base_url: str = ""):
        self.api_key = api_key
        origin = (base_url or self.BASE_URL).rstrip("/")
        # Convert http(s) to ws(s)
        origin = re.sub(r"^http", "ws", origin)
        # Socket.IO v4 WebSocket transport URL
        self.ws_url = f"{origin}/socket.io/?EIO=4&transport=websocket"

        self.ws: Any = None
        self.thread: Optional[threading.Thread] = None
        self.is_running = False
        self.connected = False
        self.sid: Optional[str] = None
        self.message_queue: queue.Queue = queue.Queue()
        self.callbacks: Dict[str, Callable] = {}
        self._lock = threading.Lock()
        self.reconnect_count = 0
        self._ping_interval = 25
        self._ping_timeout = 20

    # ── public API ───────────────────────────────────────────

    def start(self) -> bool:
        """Start the WebSocket connection in a background thread."""
        if websocket is None:
            print("[Pixibox Bridge] websocket-client not installed. "
                  "Run: <blender-python> -m pip install websocket-client")
            return False
        if self.is_running:
            return False

        self.is_running = True
        self.connected = False
        self.reconnect_count = 0
        self.thread = threading.Thread(target=self._ws_loop, daemon=True)
        self.thread.start()
        return True

    def stop(self):
        """Disconnect and stop the background thread."""
        self.is_running = False
        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
        self.ws = None
        with self._lock:
            self.connected = False

    def is_connected(self) -> bool:
        with self._lock:
            return self.connected

    def on(self, event: str, callback: Callable):
        """Register a callback for a Socket.IO event.

        Args:
            event: Event name (e.g. 'dcc_push', 'generation_complete')
            callback: fn(data_dict) — called from the WS thread; for Blender
                      ops, put a message on the queue and drain with a timer.
        """
        self.callbacks[event] = callback

    def emit(self, event: str, data: Any = None):
        """Emit a Socket.IO event to the /bridge namespace.

        Args:
            event: Event name
            data: JSON-serializable payload
        """
        if not self.connected or not self.ws:
            return False
        # Socket.IO event packet: 42/bridge,["event", data]
        payload = json.dumps([event, data] if data is not None else [event])
        packet = f"42/bridge,{payload}"
        try:
            self.ws.send(packet)
            return True
        except Exception:
            return False

    def get_messages(self) -> List[dict]:
        """Drain all queued messages (thread-safe)."""
        msgs = []
        try:
            while True:
                msgs.append(self.message_queue.get_nowait())
        except queue.Empty:
            pass
        return msgs

    # ── internal ─────────────────────────────────────────────

    def _ws_loop(self):
        """Reconnect loop running in the background thread."""
        while self.is_running:
            try:
                self._connect_and_listen()
            except Exception as e:
                print(f"[Pixibox Bridge] Error: {e}")
                with self._lock:
                    self.connected = False

            if not self.is_running:
                break

            if self.reconnect_count >= self.MAX_RECONNECT_ATTEMPTS:
                print("[Pixibox Bridge] Max reconnect attempts reached — giving up")
                break

            self.reconnect_count += 1
            delay = min(self.RECONNECT_DELAY * (2 ** self.reconnect_count), 60)
            print(f"[Pixibox Bridge] Reconnecting in {delay}s (attempt {self.reconnect_count})…")
            time.sleep(delay)

    def _connect_and_listen(self):
        """Single connection lifecycle."""
        if websocket is None:
            raise RuntimeError("websocket-client not installed")

        sslopt = {"cert_reqs": ssl.CERT_REQUIRED}

        self.ws = websocket.WebSocket(sslopt=sslopt)
        self.ws.connect(self.ws_url)

        # 1) Receive Engine.IO OPEN packet: 0{...}
        raw = self.ws.recv()
        if not raw or raw[0] != '0':
            raise RuntimeError(f"Expected EIO open, got: {raw[:80]}")

        eio_data = json.loads(raw[1:])
        self.sid = eio_data.get("sid")
        self._ping_interval = eio_data.get("pingInterval", 25000) / 1000
        self._ping_timeout = eio_data.get("pingTimeout", 20000) / 1000

        # 2) Send Socket.IO CONNECT to /bridge namespace with auth token + DCC identity
        connect_packet = f'40/bridge,{json.dumps({"token": self.api_key, "dcc_tool": "blender", "dcc_version": "2.1.0"})}'
        self.ws.send(connect_packet)

        # 3) Receive Socket.IO CONNECT ack: 40/bridge,{...}
        raw = self.ws.recv()
        if raw and raw.startswith("40/bridge"):
            with self._lock:
                self.connected = True
            self.reconnect_count = 0
            print("[Pixibox Bridge] Connected to /bridge namespace")
        else:
            # Might be an error packet 44/bridge,...
            raise RuntimeError(f"Bridge connect failed: {raw[:120]}")

        # 4) Listen loop
        self.ws.settimeout(self._ping_interval + self._ping_timeout)
        while self.is_running:
            try:
                raw = self.ws.recv()
                if raw is None or raw == '':
                    break
                self._handle_packet(raw)
            except websocket.WebSocketTimeoutException:
                # No data within ping window — send a ping ourselves
                try:
                    self.ws.send("2")
                except Exception:
                    break
            except websocket.WebSocketConnectionClosedException:
                break
            except Exception as e:
                print(f"[Pixibox Bridge] Recv error: {e}")
                break

        with self._lock:
            self.connected = False

    def _handle_packet(self, raw: str):
        """Parse Engine.IO / Socket.IO packets."""
        if not raw:
            return

        eio_type = raw[0]

        if eio_type == '2':
            # Engine.IO PING → respond with PONG
            try:
                self.ws.send("3")
            except Exception:
                pass
            return

        if eio_type == '3':
            # Engine.IO PONG — ignore
            return

        if eio_type == '4':
            # Engine.IO MESSAGE → contains a Socket.IO packet
            sio_raw = raw[1:]
            self._handle_sio_packet(sio_raw)
            return

        # Sometimes Socket.IO packets arrive without the EIO '4' prefix
        # when the server uses WebSocket transport directly
        if eio_type in ('0', '1', '2', '4'):
            return

        # Try to parse as a bare Socket.IO event (42/bridge,[...])
        self._handle_sio_packet(raw)

    def _handle_sio_packet(self, raw: str):
        """Parse a Socket.IO packet (after EIO message prefix removed)."""
        if not raw:
            return

        sio_type = raw[0]

        if sio_type == '2':
            # Socket.IO EVENT
            # Format: 2/bridge,["event_name", {...}]  or  42/bridge,["event_name",{...}]
            rest = raw[1:]
            # Strip namespace prefix
            if rest.startswith("/bridge,"):
                rest = rest[len("/bridge,"):]

            try:
                arr = json.loads(rest)
                if isinstance(arr, list) and len(arr) >= 1:
                    event = arr[0]
                    data = arr[1] if len(arr) > 1 else {}
                    self._dispatch_event(event, data)
            except json.JSONDecodeError:
                pass
            return

        if sio_type == '0':
            # Socket.IO CONNECT (namespace ack) — already handled
            return

        if sio_type == '1':
            # Socket.IO DISCONNECT
            print("[Pixibox Bridge] Server disconnected namespace")
            return

        if sio_type == '4':
            # Socket.IO ERROR
            print(f"[Pixibox Bridge] Server error: {raw}")
            return

    def _dispatch_event(self, event: str, data: Any):
        """Route a received Socket.IO event to callbacks and the message queue."""
        msg = {"type": event, "data": data, "timestamp": time.time()}
        self.message_queue.put(msg)

        if event in self.callbacks:
            try:
                self.callbacks[event](data)
            except Exception as e:
                print(f"[Pixibox Bridge] Callback error ({event}): {e}")

        # Handle well-known events with default logging
        if event == "ping":
            # Server keepalive — respond
            self.emit("pong", {})
        elif event == "dcc_push":
            print(f"[Pixibox Bridge] Received dcc_push: {len(data.get('models', []))} model(s)")
        elif event == "generation_complete":
            gid = data.get("generation_id", "?")
            print(f"[Pixibox Bridge] Generation complete: {gid}")
        elif event == "generation_progress":
            gid = data.get("generation_id", "?")
            pct = data.get("progress", "?")
            print(f"[Pixibox Bridge] Progress {gid}: {pct}%")
        elif event == "generation_failed":
            gid = data.get("generation_id", "?")
            err = data.get("errorMessage", "unknown")
            print(f"[Pixibox Bridge] Generation failed {gid}: {err}")


# ── Helper: download GLB for Blender import ──────────────────

def download_glb_for_import(url: str, filename: str = "pixibox_push.glb") -> Optional[str]:
    """Download a GLB file to a temp directory, return the local path.

    Args:
        url: Public URL of the .glb file
        filename: Filename to save as

    Returns:
        Local file path, or None on failure
    """
    import urllib.request
    try:
        dest = os.path.join(tempfile.gettempdir(), filename)
        urllib.request.urlretrieve(url, dest)
        return dest
    except Exception as e:
        print(f"[Pixibox Bridge] Download failed: {e}")
        return None
