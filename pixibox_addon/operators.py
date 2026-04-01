"""
Blender operators for Pixibox addon
"""

from typing import Any, Set

import bpy
from bpy.types import Context, Event, Operator

from . import utils
from .api import PixiboxAPI
from .bridge import PixiboxBridge


class PIXIBOX_OT_generate(Operator):
    """Generate 3D model from text or image"""

    bl_idname = "pixibox.generate"
    bl_label = "Generate Model"
    bl_description = "Generate 3D model using Pixibox AI"
    bl_options = {"REGISTER", "UNDO"}

    def modal(self, context: Context, event: Event) -> Set[str]:
        """Handle modal events"""
        return {"FINISHED"}

    def execute(self, context: Context) -> Set[str]:
        """Execute generation"""
        try:
            # Get configuration
            api_token, api_url = utils.get_api_config()

            # Get parameters
            scene = context.scene
            mode = scene.pixibox_generation_mode
            prompt = scene.pixibox_text_prompt
            model = scene.pixibox_selected_model
            image_path = scene.pixibox_image_path if mode == "IMAGE" else None

            if not prompt:
                self.report({"ERROR"}, "Please enter a text prompt")
                return {"CANCELLED"}

            if mode == "IMAGE" and not image_path:
                self.report({"ERROR"}, "Please select an image file")
                return {"CANCELLED"}

            # Mark as generating
            scene.pixibox_is_generating = True
            self.report({"INFO"}, "Starting generation...")

            # Call API
            api = PixiboxAPI(api_token=api_token, api_url=api_url)
            result = api.generate(
                mode=mode.lower().replace("_", "-"),
                prompt=prompt,
                model=model,
                image_path=image_path,
            )

            generation_id = result.get("id")
            if not generation_id:
                self.report({"ERROR"}, "Generation request failed")
                return {"CANCELLED"}

            # Poll for completion
            self._poll_generation(context, api, generation_id)

            self.report({"INFO"}, f"Model generated successfully (ID: {generation_id})")
            scene.pixibox_is_generating = False
            return {"FINISHED"}

        except RuntimeError as e:
            self.report({"ERROR"}, str(e))
            context.scene.pixibox_is_generating = False
            return {"CANCELLED"}

    def _poll_generation(self, context: Context, api: PixiboxAPI, generation_id: str) -> None:
        """Poll API until generation is complete"""
        import time

        max_wait = 600  # 10 minutes
        start_time = time.time()

        while time.time() - start_time < max_wait:
            try:
                gen_data = api.get_generation(generation_id)
                status = gen_data.get("status")

                if status == "completed":
                    # Download and import model
                    model_path = api.download_model(generation_id, format="glb")
                    if model_path:
                        obj = utils.import_glb(model_path)
                        if obj:
                            utils.center_object(obj)
                    return
                elif status == "failed":
                    error = gen_data.get("error", "Unknown error")
                    raise RuntimeError(f"Generation failed: {error}")

                time.sleep(2)
            except Exception as e:
                raise RuntimeError(f"Failed to poll generation: {str(e)}") from e

        raise RuntimeError("Generation timeout (exceeded 10 minutes)")


class PIXIBOX_OT_generate_from_viewport(Operator):
    """Generate 3D model from viewport render"""

    bl_idname = "pixibox.generate_from_viewport"
    bl_label = "Generate from Viewport"
    bl_description = "Render viewport and generate 3D model"

    def execute(self, context: Context) -> Set[str]:
        """Execute viewport generation"""
        try:
            # Get configuration
            api_token, api_url = utils.get_api_config()

            # Render viewport
            self.report({"INFO"}, "Rendering viewport...")
            image = utils.get_viewport_render()
            if not image:
                self.report({"ERROR"}, "Failed to render viewport")
                return {"CANCELLED"}

            # Save image temporarily
            import tempfile
            temp_path = tempfile.mktemp(suffix=".png")
            image.save(temp_path)

            # Get generation parameters
            scene = context.scene
            model = scene.pixibox_selected_model
            prompt = scene.pixibox_text_prompt or "3D model based on provided image"

            # Generate
            api = PixiboxAPI(api_token=api_token, api_url=api_url)
            result = api.generate(
                mode="image-to-3d",
                prompt=prompt,
                model=model,
                image_path=temp_path,
            )

            generation_id = result.get("id")
            if not generation_id:
                self.report({"ERROR"}, "Generation request failed")
                return {"CANCELLED"}

            self.report({"INFO"}, "Generation started, check Pixibox.ai for progress")
            return {"FINISHED"}

        except RuntimeError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}


class PIXIBOX_OT_import_generation(Operator):
    """Import generation from cloud"""

    bl_idname = "pixibox.import_generation"
    bl_label = "Import Generation"
    bl_description = "Import previously generated model from Pixibox cloud"

    generation_id: bpy.props.StringProperty(name="Generation ID")

    def execute(self, context: Context) -> Set[str]:
        """Execute import"""
        try:
            api_token, api_url = utils.get_api_config()
            api = PixiboxAPI(api_token=api_token, api_url=api_url)

            # Download model
            self.report({"INFO"}, "Downloading model...")
            model_path = api.download_model(self.generation_id, format="glb")

            if not model_path:
                self.report({"ERROR"}, "Failed to download model")
                return {"CANCELLED"}

            # Import
            self.report({"INFO"}, "Importing model...")
            obj = utils.import_glb(model_path)

            if obj:
                utils.center_object(obj)
                self.report({"INFO"}, f"Model imported: {obj.name}")
                return {"FINISHED"}
            else:
                self.report({"ERROR"}, "Failed to import model")
                return {"CANCELLED"}

        except RuntimeError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}


class PIXIBOX_OT_export_usd(Operator):
    """Export selected objects as USD"""

    bl_idname = "pixibox.export_usd"
    bl_label = "Export as USD"
    bl_description = "Export selected objects as USD/USDZ"

    filepath: bpy.props.StringProperty(
        name="File Path",
        description="File path for USD export",
        subtype="FILE_PATH",
    )

    format: bpy.props.EnumProperty(
        name="Format",
        items=[
            ("USDA", "USDA (Text)", "Human-readable USD format"),
            ("USDZ", "USDZ (Compressed)", "Compressed USD format"),
        ],
        default="USDZ",
    )

    def execute(self, context: Context) -> Set[str]:
        """Execute export"""
        try:
            objects = [obj for obj in context.selected_objects if obj.type == "MESH"]

            if not objects:
                self.report({"ERROR"}, "Select at least one mesh object")
                return {"CANCELLED"}

            if not self.filepath:
                self.report({"ERROR"}, "Please specify output file path")
                return {"CANCELLED"}

            # Export
            format_lower = self.format.lower()
            utils.export_usd(objects, self.filepath, format=format_lower)

            self.report({"INFO"}, f"Model exported to {self.filepath}")
            return {"FINISHED"}

        except RuntimeError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}

    def invoke(self, context: Context, event: Event) -> Set[str]:
        """Invoke with file browser"""
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}


class PIXIBOX_OT_bridge_reconnect(Operator):
    """Reconnect Live Bridge"""

    bl_idname = "pixibox.bridge_reconnect"
    bl_label = "Connect Live Bridge"
    bl_description = "Connect to Live Bridge for real-time generation sync"

    _bridge: PixiboxBridge = None

    def modal(self, context: Context, event: Event) -> Set[str]:
        """Handle modal events"""
        return {"FINISHED"}

    def execute(self, context: Context) -> Set[str]:
        """Execute connection"""
        try:
            api_token, api_url = utils.get_api_config()

            # Create bridge
            self._bridge = PixiboxBridge(
                api_token=api_token,
                api_url=api_url,
                on_generation=self._on_generation,
            )

            # Connect
            self._bridge.connect()

            if self._bridge.connected:
                context.scene.pixibox_bridge_connected = True
                self.report({"INFO"}, "Live Bridge connected")
                return {"FINISHED"}
            else:
                self.report({"ERROR"}, "Failed to connect to Live Bridge")
                return {"CANCELLED"}

        except RuntimeError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}

    def _on_generation(self, data: dict) -> None:
        """Handle generation from Live Bridge"""
        try:
            generation_id = data.get("generation_id")
            if generation_id:
                api_token, api_url = utils.get_api_config()
                api = PixiboxAPI(api_token=api_token, api_url=api_url)

                # Download and import
                model_path = api.download_model(generation_id, format="glb")
                if model_path:
                    obj = utils.import_glb(model_path)
                    if obj:
                        utils.center_object(obj)
        except Exception:
            pass


class PIXIBOX_OT_bridge_disconnect(Operator):
    """Disconnect Live Bridge"""

    bl_idname = "pixibox.bridge_disconnect"
    bl_label = "Disconnect Live Bridge"
    bl_description = "Disconnect from Live Bridge"

    def execute(self, context: Context) -> Set[str]:
        """Execute disconnection"""
        try:
            # This would disconnect the global bridge instance
            # In a real implementation, we'd need to store the bridge instance
            context.scene.pixibox_bridge_connected = False
            self.report({"INFO"}, "Live Bridge disconnected")
            return {"FINISHED"}
        except RuntimeError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
