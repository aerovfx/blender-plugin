"""Core Blender operators for Pixibox AI — quick generate, bridge, push."""

import bpy
import os
import tempfile
import webbrowser
from bpy.props import StringProperty, EnumProperty, BoolProperty, IntProperty
from .api import PixiboxAPI
from .preferences import get_preferences
from .bridge import PixiboxLiveBridge, download_glb_for_import

# ─── Module-level bridge instance (shared) ────────────────────────────────────
_bridge: PixiboxLiveBridge | None = None
_bridge_timer_running = False


def get_bridge() -> PixiboxLiveBridge | None:
    return _bridge


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SET API KEY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PIXIBOX_OT_set_api_key(bpy.types.Operator):
    """Enter or update your Pixibox API key."""

    bl_idname = "pixibox.set_api_key"
    bl_label = "Set API Key"
    bl_options = {"REGISTER"}

    api_key: StringProperty(name="API Key", subtype="PASSWORD")

    def execute(self, context):
        prefs = get_preferences()
        prefs.api_key = self.api_key

        api = PixiboxAPI(self.api_key)
        ok, msg = api.validate_api_key()
        if ok:
            self.report({"INFO"}, f"Key valid — {msg}")
        else:
            self.report({"ERROR"}, f"Invalid key — {msg}")
            return {"CANCELLED"}
        return {"FINISHED"}

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=420)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# OPEN DASHBOARD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PIXIBOX_OT_open_dashboard(bpy.types.Operator):
    bl_idname = "pixibox.open_dashboard"
    bl_label = "Open Dashboard"

    def execute(self, context):
        prefs = get_preferences()
        url = (prefs.server_url or "https://pixibox.ai") + "/account"
        webbrowser.open(url)
        return {"FINISHED"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# QUICK GENERATE  (N-panel one-image shortcut)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PIXIBOX_OT_generate(bpy.types.Operator):
    """Generate a 3D model from a single image or text prompt."""

    bl_idname = "pixibox.generate"
    bl_label = "Generate 3D Model"
    bl_options = {"REGISTER"}

    _timer = None
    _gen_id: str = ""

    def execute(self, context):
        prefs = get_preferences()
        scn = context.scene
        if not prefs or not prefs.api_key:
            self.report({"ERROR"}, "API key not set")
            return {"CANCELLED"}

        input_type = scn.pixibox_input_type
        model = scn.pixibox_model

        if input_type == "text":
            prompt = scn.pixibox_text_prompt.strip()
            if not prompt:
                self.report({"ERROR"}, "Enter a text prompt")
                return {"CANCELLED"}
            input_value = prompt
        else:
            path = bpy.path.abspath(scn.pixibox_image_path)
            if not path or not os.path.isfile(path):
                self.report({"ERROR"}, "Select a valid image file")
                return {"CANCELLED"}
            input_value = path

        api = PixiboxAPI(prefs.api_key, base_url=prefs.server_url)
        ok, gen_id, msg = api.generate(input_type, input_value, model)
        if not ok:
            self.report({"ERROR"}, msg)
            return {"CANCELLED"}

        self._gen_id = gen_id
        self.report({"INFO"}, f"Generating… ({gen_id[:12]})")

        # Add to studio results list
        px = scn.pixibox
        r = px.results.add()
        r.generation_id = gen_id
        r.ai_model = model
        r.status = "processing"
        r.source_name = os.path.basename(input_value) if input_type == "image" else input_value[:30]

        # Start polling
        wm = context.window_manager
        self._timer = wm.event_timer_add(2.0, window=context.window)
        wm.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type != "TIMER":
            if event.type == "ESC":
                context.window_manager.event_timer_remove(self._timer)
                self.report({"WARNING"}, "Cancelled")
                return {"CANCELLED"}
            return {"PASS_THROUGH"}

        prefs = get_preferences()
        api = PixiboxAPI(prefs.api_key, base_url=prefs.server_url)
        status, url, msg = api.check_status(self._gen_id)

        # Update result item
        px = context.scene.pixibox
        for r in px.results:
            if r.generation_id == self._gen_id:
                r.status = status
                if url:
                    r.glb_url = url
                break

        if status == "completed":
            context.window_manager.event_timer_remove(self._timer)
            if url and context.scene.pixibox_auto_import:
                self._do_import(context, url)
            self.report({"INFO"}, "Generation complete!")
            return {"FINISHED"}

        if status == "failed":
            context.window_manager.event_timer_remove(self._timer)
            self.report({"ERROR"}, f"Failed: {msg}")
            return {"CANCELLED"}

        return {"RUNNING_MODAL"}

    def _do_import(self, context, url: str):
        prefs = get_preferences()
        api = PixiboxAPI(prefs.api_key, base_url=prefs.server_url)
        tmp = os.path.join(tempfile.gettempdir(), f"pixibox_{self._gen_id}.glb")
        ok, msg = api.download_model(url, tmp)
        if ok:
            try:
                bpy.ops.import_scene.gltf(filepath=tmp, merge_vertices=True)
            except Exception as e:
                self.report({"WARNING"}, f"Import failed: {e}")
            finally:
                try:
                    os.remove(tmp)
                except OSError:
                    pass


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GENERATE FROM VIEWPORT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PIXIBOX_OT_generate_from_viewport(bpy.types.Operator):
    """Take a viewport screenshot and generate 3D from it."""

    bl_idname = "pixibox.generate_from_viewport"
    bl_label = "From Viewport"
    bl_options = {"REGISTER"}

    def execute(self, context):
        scn = context.scene
        tmp = os.path.join(tempfile.gettempdir(), "pixibox_viewport.png")

        orig = scn.render.filepath
        scn.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        scn.render.filepath = orig

        if not os.path.exists(tmp):
            self.report({"ERROR"}, "Viewport render failed")
            return {"CANCELLED"}

        scn.pixibox_input_type = "image"
        scn.pixibox_image_path = tmp
        bpy.ops.pixibox.generate()
        return {"FINISHED"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LIVE BRIDGE  (connect / disconnect)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _bridge_timer() -> float | None:
    """Drain bridge message queue on Blender main thread (runs every 0.5 s)."""
    global _bridge, _bridge_timer_running

    if _bridge is None or not _bridge.is_running:
        _bridge_timer_running = False
        return None

    for msg in _bridge.get_messages():
        ev = msg.get("type", "")
        data = msg.get("data", {})

        if ev == "dcc_push":
            models = data.get("models", [])
            for m in models:
                url = m.get("url")
                name = m.get("name", "pixibox_model")
                if not url:
                    continue
                path = download_glb_for_import(url, f"{name}.glb")
                if path and os.path.exists(path):
                    try:
                        bpy.ops.import_scene.gltf(filepath=path, merge_vertices=True)
                        print(f"[Pixibox] Auto-imported: {name}")
                    except Exception as e:
                        print(f"[Pixibox] Import failed: {e}")
                    finally:
                        try:
                            os.remove(path)
                        except OSError:
                            pass

        elif ev == "generation_complete":
            gid = data.get("generation_id", "?")
            model_url = data.get("modelUrl")
            if model_url and bpy.context.scene.pixibox_bridge_auto_push:
                path = download_glb_for_import(model_url, f"pixibox_{gid}.glb")
                if path and os.path.exists(path):
                    try:
                        bpy.ops.import_scene.gltf(filepath=path, merge_vertices=True)
                        print(f"[Pixibox] Bridge auto-import: {gid}")
                    except Exception as e:
                        print(f"[Pixibox] Bridge import error: {e}")
                    finally:
                        try:
                            os.remove(path)
                        except OSError:
                            pass

    return 0.5


class PIXIBOX_OT_toggle_live_bridge(bpy.types.Operator):
    bl_idname = "pixibox.toggle_live_bridge"
    bl_label = "Toggle Live Bridge"
    bl_options = {"REGISTER"}

    def execute(self, context):
        global _bridge, _bridge_timer_running
        prefs = get_preferences()

        if not prefs or not prefs.api_key:
            self.report({"ERROR"}, "API key not set")
            return {"CANCELLED"}

        if _bridge and _bridge.is_connected():
            _bridge.stop()
            _bridge = None
            self.report({"INFO"}, "Bridge disconnected")
        else:
            base = prefs.server_url or "https://pixibox.ai"
            _bridge = PixiboxLiveBridge(prefs.api_key, base_url=base)
            if _bridge.start():
                if not _bridge_timer_running:
                    bpy.app.timers.register(_bridge_timer, first_interval=0.5)
                    _bridge_timer_running = True
                self.report({"INFO"}, "Bridge connecting…")
            else:
                self.report({"ERROR"}, "Bridge failed — is websocket-client installed?")
                _bridge = None
                return {"CANCELLED"}

        return {"FINISHED"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PUSH SELECTION → WEB
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PIXIBOX_OT_push_to_dcc(bpy.types.Operator):
    """Export selected objects as GLB and push to pixibox.ai via Live Bridge."""

    bl_idname = "pixibox.push_to_dcc"
    bl_label = "Push to Pixibox Web"
    bl_options = {"REGISTER"}

    def execute(self, context):
        global _bridge
        if not _bridge or not _bridge.is_connected():
            self.report({"ERROR"}, "Bridge not connected")
            return {"CANCELLED"}

        selected = [o for o in context.selected_objects if o.type == "MESH"]
        if not selected:
            self.report({"ERROR"}, "Select at least one mesh")
            return {"CANCELLED"}

        tmp = os.path.join(tempfile.gettempdir(), "pixibox_push.glb")
        bpy.ops.export_scene.gltf(
            filepath=tmp,
            export_format="GLB",
            use_selection=True,
        )

        if not os.path.exists(tmp):
            self.report({"ERROR"}, "GLB export failed")
            return {"CANCELLED"}

        # Read file and send via bridge
        with open(tmp, "rb") as f:
            data = f.read()

        _bridge.send_event("blender:push", {
            "filename": "scene.glb",
            "size": len(data),
            "objects": [o.name for o in selected],
        })

        try:
            os.remove(tmp)
        except OSError:
            pass

        self.report({"INFO"}, f"Pushed {len(selected)} object(s) to pixibox.ai")
        return {"FINISHED"}
