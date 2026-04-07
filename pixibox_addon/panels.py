"""Blender UI panel for Pixibox AI."""

import bpy
from bpy.props import StringProperty, EnumProperty, BoolProperty
from .preferences import get_preferences
from .api import PixiboxAPI
from .operators import get_bridge


class PIXIBOX_PT_main_panel(bpy.types.Panel):
    """Main Pixibox panel in 3D Viewport sidebar."""

    bl_label = "Pixibox AI"
    bl_idname = "PIXIBOX_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"

    # Cache API key validation to avoid HTTP call on every panel redraw
    _api_key_cache = {"key": "", "valid": False}

    def draw(self, context):
        """Draw the panel UI."""
        layout = self.layout
        prefs = get_preferences()

        # Check API key status (cached to avoid HTTP call every redraw)
        api_key_valid = False
        if prefs.api_key:
            cache = PIXIBOX_PT_main_panel._api_key_cache
            if cache["key"] == prefs.api_key:
                api_key_valid = cache["valid"]
            else:
                api = PixiboxAPI(prefs.api_key)
                api_key_valid, _ = api.validate_api_key()
                PIXIBOX_PT_main_panel._api_key_cache = {"key": prefs.api_key, "valid": api_key_valid}

        # Header with API status
        row = layout.row(align=True)
        if api_key_valid:
            row.label(text="API Key: Connected", icon="CHECKMARK")
        else:
            row.label(text="API Key: Not Set", icon="ERROR")

        # Set API Key button
        if not api_key_valid:
            layout.operator("pixibox.set_api_key", icon="KEY_HLT")
            layout.separator()
            layout.label(
                text="Get your API key at pixibox.ai/dashboard", icon="INFO"
            )
            return

        layout.separator()

        # Input Type Selection
        row = layout.row()
        row.label(text="Input Type:", icon="PREVIEW_RANGE")
        row.prop(context.scene, "pixibox_input_type", expand=True)

        # Input Field (dynamic based on type)
        if context.scene.pixibox_input_type == "text":
            layout.label(text="Text Prompt:", icon="WORDWRAP_ON")
            layout.prop(
                context.scene, "pixibox_text_prompt", text="", icon="OUTLINER_DATA_EMPTY"
            )
        else:
            layout.label(text="Image File:", icon="IMAGE_DATA")
            layout.prop(
                context.scene, "pixibox_image_path", text="", icon="FILE_IMAGE"
            )

        layout.separator()

        # Model Selection
        layout.label(text="AI Model:", icon="EXPERIMENTAL")
        layout.prop(context.scene, "pixibox_model", expand=False)

        layout.separator()

        # Generation Options
        box = layout.box()
        box.label(text="Options", icon="PREFERENCES")
        box.prop(context.scene, "pixibox_auto_import", toggle=True)

        layout.separator()

        # Generate Button
        row = layout.row(align=True)
        row.scale_y = 1.5
        if not hasattr(context.scene, "pixibox_generating"):
            row.operator("pixibox.generate", icon="PLAY")
        else:
            row.operator("pixibox.generate", icon="PLAY")

        # Viewport Screenshot Option
        row = layout.row(align=True)
        row.operator("pixibox.generate_from_viewport", text="From Viewport", icon="RENDER_RESULT")

        layout.separator()

        # Dashboard Link
        row = layout.row()
        row.operator("pixibox.open_dashboard", text="Open Dashboard", icon="WORLD")

        layout.separator()

        # Export Section
        box = layout.box()
        box.label(text="Export", icon="EXPORT")
        row = box.row()
        row.prop(context.scene, "pixibox_export_format", text="Format")
        row = box.row()
        row.operator("pixibox.push_scene", text="Push Scene", icon="EXTERNAL_DATA")

        layout.separator()

        # USD Import Section
        box = layout.box()
        box.label(text="Import USD", icon="IMPORT")
        row = box.row()
        row.prop(context.scene, "pixibox_usd_format", text="Format")
        row = box.row()
        row.prop(context.scene, "pixibox_import_gen_id", text="")
        row = box.row()
        row.operator("pixibox.import_usd", text="Import USD", icon="IMPORT")

        layout.separator()

        # Live Bridge Section
        box = layout.box()
        box.label(text="Live Bridge", icon="LINKED")

        # Connection status indicator (uses module-level bridge)
        bridge = get_bridge()
        bridge_connected = bridge is not None and bridge.is_connected()

        row = box.row(align=True)
        if bridge_connected:
            row.label(text="Status: Connected", icon="CHECKMARK")
            row.operator(
                "pixibox.toggle_live_bridge", text="Disconnect", icon="X", depress=True
            )
        else:
            row.label(text="Status: Disconnected", icon="X")
            row.operator(
                "pixibox.toggle_live_bridge", text="Connect", icon="PLAY"
            )

        # Auto-import toggle
        box.prop(context.scene, "pixibox_live_bridge_auto_import", toggle=True)

        layout.separator()

        # Scene Browser Section
        row = layout.row()
        row.operator("pixibox.browse_scenes", text="Browse Generations", icon="FILEBROWSER")

        if context.scene.pixibox_show_scene_browser:
            try:
                import json
                scenes = json.loads(context.scene.pixibox_scene_list)
                if scenes:
                    box = layout.box()
                    box.label(text="Recent Generations", icon="TIME")
                    for scene in scenes[:5]:
                        row = box.row()
                        gen_id = scene.get("id", "Unknown")[:12] + "..."
                        row.label(text=gen_id)
                        row.operator(
                            "pixibox.import_usd",
                            text="Import",
                            icon="IMPORT",
                        ).generation_id = scene.get("id", "")
            except:
                pass

        layout.separator()

        # History Section — uses the scene list loaded by browse_scenes
        # (pixibox_generations was never registered; use pixibox_scene_list instead)


def register_scene_properties():
    """Register scene properties for UI state."""
    bpy.types.Scene.pixibox_input_type = EnumProperty(
        name="Input Type",
        items=[
            ("text", "Text", "Generate from text prompt"),
            ("image", "Image", "Generate from image file"),
        ],
        default="text",
    )

    bpy.types.Scene.pixibox_text_prompt = StringProperty(
        name="Text Prompt",
        description="Describe the 3D model you want to generate",
        default="A red cube with metallic surface",
    )

    bpy.types.Scene.pixibox_image_path = StringProperty(
        name="Image Path",
        description="Path to input image file",
        subtype="FILE_PATH",
        default="",
    )

    bpy.types.Scene.pixibox_model = EnumProperty(
        name="AI Model",
        items=[
            ("trellis-2", "Trellis 2 (Fast)", "Fast, high-quality 3D generation"),
            ("hunyuan-3d", "Hunyuan 3D", "High-quality photorealistic models"),
            ("nvidia-edify", "NVIDIA Edify 3D", "Professional 3D generation"),
        ],
        default="trellis-2",
    )

    bpy.types.Scene.pixibox_auto_import = BoolProperty(
        name="Auto-Import Model",
        description="Automatically import generated model into scene",
        default=True,
    )

    bpy.types.Scene.pixibox_export_format = EnumProperty(
        name="Export Format",
        items=[
            ("usd", "USD (USDA)", "ASCII USD format"),
            ("glb", "GLB", "Binary glTF format"),
            ("obj", "OBJ", "Wavefront OBJ format"),
        ],
        default="usd",
    )

    bpy.types.Scene.pixibox_usd_format = EnumProperty(
        name="USD Format",
        items=[
            ("usda", "USDA (ASCII)", "Human-readable USD format"),
            ("usdz", "USDZ (Zipped)", "Compressed USD with textures"),
        ],
        default="usda",
    )

    bpy.types.Scene.pixibox_import_gen_id = StringProperty(
        name="Generation ID",
        description="ID of generation to import from Pixibox",
        default="",
    )

    bpy.types.Scene.pixibox_live_bridge_connected = BoolProperty(
        name="Live Bridge Connected",
        description="Live Bridge connection status",
        default=False,
    )

    bpy.types.Scene.pixibox_live_bridge_auto_import = BoolProperty(
        name="Auto-Import on Live Bridge",
        description="Automatically import new models generated on Pixibox web",
        default=True,
    )

    bpy.types.Scene.pixibox_scene_list = StringProperty(
        name="Scene List",
        description="JSON list of recent generations",
        default="[]",
    )

    bpy.types.Scene.pixibox_show_scene_browser = BoolProperty(
        name="Show Scene Browser",
        description="Show generation browser in panel",
        default=False,
    )
