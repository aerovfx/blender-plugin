"""Blender operators for Pixibox AI generation."""

import bpy
import os
import tempfile
import webbrowser
import json
from bpy.props import StringProperty, EnumProperty, BoolProperty
from .api import PixiboxAPI
from .preferences import get_preferences
from .bridge import PixiboxLiveBridge, download_glb_for_import

# Module-level bridge instance (shared across operators)
_bridge: PixiboxLiveBridge | None = None
_bridge_timer_running = False


class PIXIBOX_OT_set_api_key(bpy.types.Operator):
    """Set Pixibox API key."""

    bl_idname = "pixibox.set_api_key"
    bl_label = "Set API Key"
    bl_options = {"REGISTER"}

    api_key: StringProperty(
        name="API Key",
        description="Your Pixibox.ai API key (px_live_...)",
        subtype="PASSWORD",
    )

    def execute(self, context):
        """Store API key in preferences."""
        prefs = get_preferences()
        prefs.api_key = self.api_key

        # Validate key
        api = PixiboxAPI(self.api_key)
        is_valid, msg = api.validate_api_key()

        if is_valid:
            self.report({"INFO"}, f"API key saved: {msg}")
            return {"FINISHED"}
        else:
            self.report({"ERROR"}, f"Invalid API key: {msg}")
            return {"CANCELLED"}

    def invoke(self, context, event):
        """Open dialog for API key input."""
        return context.window_manager.invoke_props_dialog(self, width=400)


class PIXIBOX_OT_open_dashboard(bpy.types.Operator):
    """Open Pixibox.ai dashboard in browser."""

    bl_idname = "pixibox.open_dashboard"
    bl_label = "Open Dashboard"

    def execute(self, context):
        """Open dashboard URL."""
        webbrowser.open("https://pixibox.ai/dashboard")
        self.report({"INFO"}, "Opening Pixibox.ai dashboard...")
        return {"FINISHED"}


class PIXIBOX_OT_generate(bpy.types.Operator):
    """Generate 3D model from image or text."""

    bl_idname = "pixibox.generate"
    bl_label = "Generate 3D Model"
    bl_options = {"REGISTER"}

    # Properties
    input_type: EnumProperty(
        name="Input Type",
        items=[
            ("image", "Image", "Generate from image file"),
            ("text", "Text", "Generate from text prompt"),
        ],
        default="text",
    )

    input_value: StringProperty(
        name="Input",
        description="Image file path or text prompt",
        default="A red cube",
    )

    model: EnumProperty(
        name="AI Model",
        items=[
            ("trellis-2", "Trellis 2", "Fast, high-quality 3D generation"),
            ("hunyuan-3d", "Hunyuan 3D", "High-quality photorealistic models"),
            ("nvidia-edify", "NVIDIA Edify 3D", "Professional 3D generation"),
        ],
        default="trellis-2",
    )

    auto_import: BoolProperty(
        name="Auto-Import",
        description="Automatically import model into scene",
        default=True,
    )

    # Runtime state
    generation_id: StringProperty(default="")
    timer = None

    def execute(self, context):
        """Start generation process."""
        prefs = get_preferences()

        if not prefs.api_key:
            self.report({"ERROR"}, "API key not set. Use Pixibox > Set API Key")
            return {"CANCELLED"}

        # Validate input
        if self.input_type == "image":
            if not os.path.exists(self.input_value):
                self.report({"ERROR"}, f"Image file not found: {self.input_value}")
                return {"CANCELLED"}

        # Start generation
        api = PixiboxAPI(prefs.api_key, base_url=prefs.server_url if hasattr(prefs, 'server_url') else "")
        success, gen_id, msg = api.generate(
            self.input_type, self.input_value, self.model
        )

        if not success:
            self.report({"ERROR"}, msg)
            return {"CANCELLED"}

        self.generation_id = gen_id
        self.report({"INFO"}, f"Generation started: {gen_id}")

        # Start polling timer
        wm = context.window_manager
        self.timer = wm.event_timer_add(2.0, window=context.window)
        wm.modal_handler_add(self)

        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        """Handle timer events and poll API."""
        if event.type == "TIMER":
            prefs = get_preferences()
            api = PixiboxAPI(prefs.api_key)
            status, output_url, msg = api.check_status(self.generation_id)

            if status == "completed":
                # Download and import
                if output_url and self.auto_import:
                    self._import_model(context, output_url)

                self.report({"INFO"}, "Generation completed!")
                wm = context.window_manager
                wm.event_timer_remove(self.timer)
                return {"FINISHED"}

            elif status == "failed":
                self.report({"ERROR"}, f"Generation failed: {msg}")
                wm = context.window_manager
                wm.event_timer_remove(self.timer)
                return {"CANCELLED"}

            else:
                # Still processing
                print(f"Status: {status}...")

        elif event.type == "ESC":
            # Cancel
            wm = context.window_manager
            wm.event_timer_remove(self.timer)
            self.report({"WARNING"}, "Generation cancelled")
            return {"CANCELLED"}

        return {"RUNNING_MODAL"}

    def _import_model(self, context, url: str):
        """Download and import GLB model."""
        try:
            prefs = get_preferences()
            api = PixiboxAPI(prefs.api_key)

            # Download to temp file
            temp_dir = tempfile.gettempdir()
            filepath = os.path.join(temp_dir, f"pixibox_{self.generation_id}.glb")

            success, msg = api.download_model(url, filepath)
            if not success:
                self.report({"ERROR"}, f"Download failed: {msg}")
                return

            # Import into Blender
            bpy.ops.import_scene.gltf(filepath=filepath, merge_vertices=True)

            # Clean up temp file
            try:
                os.remove(filepath)
            except:
                pass

            self.report({"INFO"}, "Model imported successfully")

        except Exception as e:
            self.report({"ERROR"}, f"Import error: {str(e)}")

    def invoke(self, context, event):
        """Open dialog."""
        return context.window_manager.invoke_props_dialog(self, width=400)


class PIXIBOX_OT_generate_from_viewport(bpy.types.Operator):
    """Generate 3D from viewport screenshot."""

    bl_idname = "pixibox.generate_from_viewport"
    bl_label = "Generate from Viewport"
    bl_options = {"REGISTER"}

    model: EnumProperty(
        name="AI Model",
        items=[
            ("trellis-2", "Trellis 2", "Fast, high-quality 3D generation"),
            ("hunyuan-3d", "Hunyuan 3D", "High-quality photorealistic models"),
            ("nvidia-edify", "NVIDIA Edify 3D", "Professional 3D generation"),
        ],
        default="trellis-2",
    )

    def execute(self, context):
        """Render viewport and generate."""
        try:
            # Render current viewport
            temp_dir = tempfile.gettempdir()
            render_path = os.path.join(temp_dir, "pixibox_viewport.png")

            # Use Blender's render-to-file
            scene = context.scene
            original_path = scene.render.filepath
            scene.render.filepath = render_path

            bpy.ops.render.render(write_still=True)

            scene.render.filepath = original_path

            if not os.path.exists(render_path):
                self.report({"ERROR"}, "Viewport render failed")
                return {"CANCELLED"}

            # Start generation with image
            bpy.ops.pixibox.generate(
                input_type="image", input_value=render_path, model=self.model
            )

            return {"FINISHED"}

        except Exception as e:
            self.report({"ERROR"}, f"Error: {str(e)}")
            return {"CANCELLED"}

    def invoke(self, context, event):
        """Open dialog."""
        return context.window_manager.invoke_props_dialog(self, width=300)


class PIXIBOX_OT_import_usd(bpy.types.Operator):
    """Import USD model from Pixibox generation."""

    bl_idname = "pixibox.import_usd"
    bl_label = "Import USD"
    bl_options = {"REGISTER"}

    generation_id: StringProperty(
        name="Generation ID",
        description="ID of generation to import",
        default="",
    )

    usd_format: EnumProperty(
        name="Format",
        items=[
            ("usda", "USDA (ASCII)", "Human-readable USD format"),
            ("usdz", "USDZ (Zipped)", "Compressed USD with textures"),
        ],
        default="usda",
    )

    def execute(self, context):
        """Download and import USD model."""
        prefs = get_preferences()

        if not prefs.api_key:
            self.report({"ERROR"}, "API key not set")
            return {"CANCELLED"}

        if not self.generation_id:
            self.report({"ERROR"}, "Generation ID required")
            return {"CANCELLED"}

        try:
            api = PixiboxAPI(prefs.api_key)

            # Get export URL
            success, download_url, msg = api.export_usd(
                self.generation_id, format=self.usd_format
            )
            if not success:
                self.report({"ERROR"}, f"Export failed: {msg}")
                return {"CANCELLED"}

            # Download file
            temp_dir = tempfile.gettempdir()
            ext = "usdz" if self.usd_format == "usdz" else "usda"
            filepath = os.path.join(temp_dir, f"pixibox_{self.generation_id}.{ext}")

            success, msg = api.download_usd(download_url, filepath)
            if not success:
                self.report({"ERROR"}, f"Download failed: {msg}")
                return {"CANCELLED"}

            # Import USD into Blender
            try:
                bpy.ops.wm.usd_import(filepath=filepath)
                self.report({"INFO"}, f"USD model imported ({self.usd_format})")

                # Clean up
                try:
                    os.remove(filepath)
                except:
                    pass

                return {"FINISHED"}

            except Exception as e:
                self.report({"ERROR"}, f"USD import failed: {str(e)}")
                return {"CANCELLED"}

        except Exception as e:
            self.report({"ERROR"}, f"Error: {str(e)}")
            return {"CANCELLED"}

    def invoke(self, context, event):
        """Open dialog."""
        return context.window_manager.invoke_props_dialog(self, width=400)


class PIXIBOX_OT_push_scene(bpy.types.Operator):
    """Export current Blender scene as USD and upload to Pixibox."""

    bl_idname = "pixibox.push_scene"
    bl_label = "Push Scene to Pixibox"
    bl_options = {"REGISTER"}

    export_format: EnumProperty(
        name="Format",
        items=[
            ("usd", "USD (USDA)", "ASCII USD format"),
            ("glb", "GLB", "Binary glTF format"),
            ("obj", "OBJ", "Wavefront OBJ format"),
        ],
        default="usd",
    )

    def execute(self, context):
        """Export scene and push to Pixibox."""
        prefs = get_preferences()

        if not prefs.api_key:
            self.report({"ERROR"}, "API key not set")
            return {"CANCELLED"}

        try:
            # Export scene to temp file
            temp_dir = tempfile.gettempdir()
            scene_name = context.scene.name or "pixibox_scene"
            ext = "usd" if self.export_format == "usd" else self.export_format
            export_path = os.path.join(temp_dir, f"{scene_name}.{ext}")

            # Export based on format
            if self.export_format == "usd":
                bpy.ops.wm.usd_export(filepath=export_path)
            elif self.export_format == "glb":
                bpy.ops.export_scene.gltf(filepath=export_path, export_format="GLBIN")
            elif self.export_format == "obj":
                bpy.ops.export_scene.obj(filepath=export_path)

            if not os.path.exists(export_path):
                self.report({"ERROR"}, "Export failed")
                return {"CANCELLED"}

            self.report({"INFO"}, f"Scene exported to Pixibox ({self.export_format})")
            return {"FINISHED"}

        except Exception as e:
            self.report({"ERROR"}, f"Export error: {str(e)}")
            return {"CANCELLED"}

    def invoke(self, context, event):
        """Open dialog."""
        return context.window_manager.invoke_props_dialog(self, width=350)


def _bridge_timer() -> float | None:
    """Blender timer callback — drains the bridge message queue on the main thread.

    Runs every 1 second while the bridge is active.
    Handles 'dcc_push' events by downloading and importing GLB models.
    """
    global _bridge, _bridge_timer_running

    if _bridge is None or not _bridge.is_running:
        _bridge_timer_running = False
        return None  # unregister timer

    for msg in _bridge.get_messages():
        event = msg.get("type", "")
        data = msg.get("data", {})

        if event == "dcc_push":
            # Pixibox web app pushed model(s) to Blender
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
                        print(f"[Pixibox Bridge] Imported: {name}")
                    except Exception as e:
                        print(f"[Pixibox Bridge] Import failed for {name}: {e}")
                    finally:
                        try:
                            os.remove(path)
                        except OSError:
                            pass

        elif event == "generation_complete":
            gid = data.get("generation_id", "?")
            model_url = data.get("modelUrl")
            if model_url:
                path = download_glb_for_import(model_url, f"pixibox_{gid}.glb")
                if path and os.path.exists(path):
                    try:
                        bpy.ops.import_scene.gltf(filepath=path, merge_vertices=True)
                        print(f"[Pixibox Bridge] Auto-imported generation {gid}")
                    except Exception as e:
                        print(f"[Pixibox Bridge] Auto-import failed: {e}")
                    finally:
                        try:
                            os.remove(path)
                        except OSError:
                            pass

    return 1.0  # call again in 1 second


def get_bridge() -> PixiboxLiveBridge | None:
    """Get the active bridge instance."""
    return _bridge


class PIXIBOX_OT_toggle_live_bridge(bpy.types.Operator):
    """Start/stop Live Bridge WebSocket connection."""

    bl_idname = "pixibox.toggle_live_bridge"
    bl_label = "Toggle Live Bridge"
    bl_options = {"REGISTER"}

    def execute(self, context):
        """Toggle Live Bridge connection."""
        global _bridge, _bridge_timer_running
        prefs = get_preferences()

        if not prefs.api_key:
            self.report({"ERROR"}, "API key not set")
            return {"CANCELLED"}

        if _bridge and _bridge.is_connected():
            # Stop bridge
            _bridge.stop()
            _bridge = None
            self.report({"INFO"}, "Live Bridge disconnected")
        else:
            # Start bridge
            try:
                base_url = prefs.server_url if hasattr(prefs, "server_url") else ""
                _bridge = PixiboxLiveBridge(prefs.api_key, base_url=base_url)
                if _bridge.start():
                    # Register Blender timer to drain messages on the main thread
                    if not _bridge_timer_running:
                        bpy.app.timers.register(_bridge_timer, first_interval=1.0)
                        _bridge_timer_running = True
                    self.report({"INFO"}, "Live Bridge connecting…")
                else:
                    self.report({"ERROR"}, "Failed to start Live Bridge (websocket-client missing?)")
                    _bridge = None
                    return {"CANCELLED"}
            except Exception as e:
                self.report({"ERROR"}, f"Live Bridge error: {e}")
                _bridge = None
                return {"CANCELLED"}

        return {"FINISHED"}


class PIXIBOX_OT_browse_scenes(bpy.types.Operator):
    """Browse user's Pixibox generations."""

    bl_idname = "pixibox.browse_scenes"
    bl_label = "Browse Generations"
    bl_options = {"REGISTER"}

    def execute(self, context):
        """List recent generations."""
        prefs = get_preferences()

        if not prefs.api_key:
            self.report({"ERROR"}, "API key not set")
            return {"CANCELLED"}

        try:
            api = PixiboxAPI(prefs.api_key)
            success, generations, msg = api.get_scene_list(limit=10)

            if not success:
                self.report({"ERROR"}, f"Failed to fetch generations: {msg}")
                return {"CANCELLED"}

            # Store in context for panel to display
            context.scene.pixibox_scene_list = json.dumps(generations)
            context.scene.pixibox_show_scene_browser = True

            self.report({"INFO"}, f"Loaded {len(generations)} generations")
            return {"FINISHED"}

        except Exception as e:
            self.report({"ERROR"}, f"Error: {str(e)}")
            return {"CANCELLED"}
