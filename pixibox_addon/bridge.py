"""
Live Bridge WebSocket client for real-time Pixibox sync
"""

import json
import threading
import time
from typing import Any, Callable, Optional

try:
    import websocket
except ImportError:
    websocket = None


class PixiboxBridge:
    """WebSocket client for Live Bridge real-time generation sync"""

    def __init__(
        self,
        api_token: str,
        api_url: str = "https://pixibox.ai",
        on_generation: Optional[Callable[[dict], None]] = None,
    ) -> None:
        """
        Initialize Live Bridge client

        Args:
            api_token: Authentication token
            api_url: Base URL for Pixibox (for WebSocket URL)
            on_generation: Callback when generation is received
        """
        self.api_token = api_token
        self.api_url = api_url.rstrip("/")
        self.on_generation = on_generation

        self.ws: Optional[websocket.WebSocket] = None
        self.connected = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._reconnect_attempts = 0
        self._max_reconnect_attempts = 5
        self._reconnect_delay = 2

    def _get_ws_url(self) -> str:
        """Convert API URL to WebSocket URL"""
        base_url = self.api_url.replace("https://", "wss://").replace("http://", "ws://")
        return f"{base_url}/api/v1/bridge/ws"

    def _connect_ws(self) -> bool:
        """
        Establish WebSocket connection

        Returns:
            True if connection successful, False otherwise
        """
        if not websocket:
            raise RuntimeError("websocket-client library required: pip install websocket-client")

        try:
            ws_url = self._get_ws_url()
            self.ws = websocket.WebSocketApp(
                ws_url,
                header={"Authorization": f"Bearer {self.api_token}"},
                on_open=self._on_open,
                on_message=self._on_message,
                on_error=self._on_error,
                on_close=self._on_close,
            )
            return True
        except Exception as e:
            raise RuntimeError(f"Failed to create WebSocket: {str(e)}") from e

    def _on_open(self, ws: Any) -> None:
        """Handle WebSocket connection opened"""
        self.connected = True
        self._reconnect_attempts = 0

    def _on_message(self, ws: Any, message: str) -> None:
        """
        Handle incoming WebSocket message

        Args:
            ws: WebSocket instance
            message: Message data
        """
        try:
            data = json.loads(message)
            event_type = data.get("type")

            if event_type == "generation_complete":
                if self.on_generation:
                    self.on_generation(data.get("data", {}))
            elif event_type == "ping":
                # Respond to ping
                if ws:
                    ws.send(json.dumps({"type": "pong"}))
        except json.JSONDecodeError as e:
            pass  # Ignore invalid JSON
        except Exception as e:
            pass  # Ignore other errors

    def _on_error(self, ws: Any, error: Any) -> None:
        """Handle WebSocket error"""
        self.connected = False

    def _on_close(self, ws: Any, close_status_code: Any, close_msg: Any) -> None:
        """Handle WebSocket connection closed"""
        self.connected = False

    def _run_connection(self) -> None:
        """Run WebSocket connection in background thread"""
        while not self._stop_event.is_set():
            try:
                self._connect_ws()
                if self.ws:
                    self.ws.run_forever()
            except Exception:
                pass

            # Attempt reconnection
            if not self._stop_event.is_set() and self._reconnect_attempts < self._max_reconnect_attempts:
                self._reconnect_attempts += 1
                self._stop_event.wait(self._reconnect_delay)

    def connect(self) -> None:
        """
        Connect to Live Bridge (non-blocking)

        Raises:
            RuntimeError: If already connected or connection fails
        """
        if self.connected:
            raise RuntimeError("Already connected")

        if self._thread and self._thread.is_alive():
            raise RuntimeError("Connection thread already running")

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_connection, daemon=True)
        self._thread.start()

        # Wait briefly for connection
        for _ in range(10):
            if self.connected:
                return
            time.sleep(0.1)

    def disconnect(self) -> None:
        """Disconnect from Live Bridge"""
        self._stop_event.set()
        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
        self.ws = None
        self.connected = False

        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None

    def reconnect(self) -> None:
        """Reconnect to Live Bridge"""
        self.disconnect()
        time.sleep(0.5)
        self.connect()

    def send_message(self, message_type: str, data: Optional[dict] = None) -> None:
        """
        Send message to Live Bridge

        Args:
            message_type: Type of message
            data: Message data
        """
        if not self.connected or not self.ws:
            raise RuntimeError("Not connected to Live Bridge")

        try:
            message = {
                "type": message_type,
                "data": data or {},
            }
            self.ws.send(json.dumps(message))
        except Exception as e:
            raise RuntimeError(f"Failed to send message: {str(e)}") from e

    @property
    def status(self) -> str:
        """Get connection status"""
        if self.connected:
            return "connected"
        return "disconnected"

    def __del__(self) -> None:
        """Cleanup on deletion"""
        try:
            self.disconnect()
        except Exception:
            pass
