"""
Blender UI panels for Pixibox addon
"""

from typing import Any, Optional

import bpy
from bpy.types import AddonPreferences, Context, Panel, UILayout

from . import utils


class PixiboxAddonPreferences(AddonPreferences):
    """Addon preferences panel"""

    bl_idname = __package__

    api_token: bpy.props.StringProperty(
        name="API Token",
        description="Your Pixibox.ai API token (get from https://pixibox.ai/account)",
        default="",
        subtype="PASSWORD",
    )

    api_url: bpy.props.StringProperty(
        name="API URL",
        description="Pixibox API endpoint (leave empty for default)",
        default="https://api.pixibox.ai",
    )

    auto_import: bpy.props.BoolProperty(
        name="Auto Import Models",
        description="Automatically import generated models into scene",
        default=True,
    )

    live_bridge_auto_connect: bpy.props.BoolProperty(
        name="Auto-Connect Live Bridge",
        description="Automatically reconnect Live Bridge on startup",
        default=True,
    )

    def draw(self, context: Context) -> None:
        """Draw preferences panel"""
        layout = self.layout

        # Header
        layout.label(text="Pixibox 3D Settings", icon="PREFERENCES")

        # API Configuration
        box = layout.box()
        box.label(text="API Configuration", icon="SETTINGS")
        box.prop(self, "api_token", text="API Token")
        box.prop(self, "api_url", text="API URL")

        # Test connection button
        row = box.row()
        row.operator("pixibox.test_connection", text="Test Connection")

        # Options
        box = layout.box()
        box.label(text="Options", icon="PREFERENCES")
        box.prop(self, "auto_import", text="Auto Import Generated Models")
        box.prop(self, "live_bridge_auto_connect", text="Auto-Connect Live Bridge")


class PIXIBOX_PT_main_panel(Panel):
    """Main Pixibox panel in 3D View sidebar"""

    bl_label = "Pixibox 3D"
    bl_idname = "PIXIBOX_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"

    # Tabs
    tab: bpy.props.EnumProperty(
        name="Tab",
        items=[
            ("GENERATE", "Generate", "Generate new models"),
            ("BROWSE", "Browse", "Import from cloud library"),
            ("BRIDGE", "Live Bridge", "Real-time sync"),
        ],
        default="GENERATE",
    )

    def draw(self, context: Context) -> None:
        """Draw main panel"""
        layout = self.layout
        scene = context.scene

        # Tabs
        row = layout.row()
        row.prop(self, "tab", expand=True)

        # Content based on tab
        if self.tab == "GENERATE":
            self._draw_generate_tab(context, layout)
        elif self.tab == "BROWSE":
            self._draw_browse_tab(context, layout)
        elif self.tab == "BRIDGE":
            self._draw_bridge_tab(context, layout)

    def _draw_generate_tab(self, context: Context, layout: UILayout) -> None:
        """Draw generation tab"""
        scene = context.scene

        # Mode selection
        layout.label(text="Generation Mode")
        layout.prop(scene, "pixibox_generation_mode", expand=True)

        # Prompt input
        if scene.pixibox_generation_mode == "TEXT":
            layout.label(text="Text Prompt")
            layout.prop(scene, "pixibox_text_prompt", text="")
        else:
            layout.label(text="Image")
            layout.prop(scene, "pixibox_image_path", text="")

        # Model selection
        layout.label(text="AI Model")
        layout.prop(scene, "pixibox_selected_model", text="")

        # Model options (hardcoded for now)
        col = layout.column()
        col.scale_y = 0.8
        col.enabled = True

        models = [
            ("nvidia-edify", "NVIDIA Edify 3D"),
            ("hunyuan-3d", "Tencent Hunyuan 3D"),
            ("fal-ai", "Fal.ai"),
            ("replicate", "Replicate"),
        ]

        for model_id, model_label in models:
            row = col.row()
            row.operator_enum("pixibox.set_model")

        # Generate button
        col = layout.column()
        col.scale_y = 1.5
        col.enabled = not scene.pixibox_is_generating

        if scene.pixibox_is_generating:
            col.label(text="Generating...", icon="SPINNER")
        else:
            col.operator("pixibox.generate", text="Generate Model", icon="MOD_REMESH")

        # Viewport generation
        layout.separator()
        layout.label(text="Alternative")
        layout.operator("pixibox.generate_from_viewport", text="Generate from Viewport", icon="RENDER_STILL")

    def _draw_browse_tab(self, context: Context, layout: UILayout) -> None:
        """Draw cloud library browse tab"""
        try:
            api_token, api_url = utils.get_api_config()
            from .api import PixiboxAPI

            api = PixiboxAPI(api_token=api_token, api_url=api_url)

            # List generations
            layout.label(text="Your Generations")
            generations = api.list_generations(limit=10)

            if not generations:
                layout.label(text="No generations yet", icon="INFO")
            else:
                for gen in generations:
                    row = layout.row()
                    row.label(text=gen.get("prompt", "Untitled")[:40])
                    row.operator(
                        "pixibox.import_generation",
                        text="Import",
                        icon="IMPORT",
                    ).generation_id = gen.get("id")

        except Exception as e:
            layout.label(text=f"Error: {str(e)[:50]}", icon="ERROR")

    def _draw_bridge_tab(self, context: Context, layout: UILayout) -> None:
        """Draw Live Bridge tab"""
        scene = context.scene

        # Status
        layout.label(text="Live Bridge Status")
        status_text = "Connected" if scene.pixibox_bridge_connected else "Disconnected"
        status_icon = "PLAY" if scene.pixibox_bridge_connected else "PAUSE"
        layout.label(text=status_text, icon=status_icon)

        # Controls
        layout.separator()
        if scene.pixibox_bridge_connected:
            layout.operator("pixibox.bridge_disconnect", text="Disconnect", icon="PAUSE")
        else:
            layout.operator("pixibox.bridge_reconnect", text="Connect", icon="PLAY")

        # Info
        layout.separator()
        layout.label(text="Info")
        box = layout.box()
        box.label(text="Live Bridge syncs models")
        box.label(text="generated on pixibox.ai")
        box.label(text="directly to your scene")


class PIXIBOX_PT_settings(Panel):
    """Settings panel"""

    bl_label = "Settings"
    bl_idname = "PIXIBOX_PT_settings"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"
    bl_parent_id = "PIXIBOX_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context: Context) -> None:
        """Draw settings"""
        layout = self.layout

        layout.label(text="Addon Settings", icon="PREFERENCES")
        layout.operator("preferences.addon_show", text="Open Preferences")

        layout.separator()

        layout.label(text="Export Options")
        layout.prop(context.scene, "pixibox_export_format", text="Format")


# Additional operator for testing connection
class PIXIBOX_OT_test_connection(bpy.types.Operator):
    """Test API connection"""

    bl_idname = "pixibox.test_connection"
    bl_label = "Test Connection"

    def execute(self, context: Context):
        try:
            api_token, api_url = utils.get_api_config()
            from .api import PixiboxAPI

            api = PixiboxAPI(api_token=api_token, api_url=api_url)

            if api.health_check():
                self.report({"INFO"}, "Connected successfully to Pixibox API")
                return {"FINISHED"}
            else:
                self.report({"ERROR"}, "Failed to connect to Pixibox API")
                return {"CANCELLED"}

        except RuntimeError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}


# Helper operator to set model
class PIXIBOX_OT_set_model(bpy.types.Operator):
    """Set selected AI model"""

    bl_idname = "pixibox.set_model"
    bl_label = "Set Model"

    model: bpy.props.StringProperty(name="Model ID")

    def execute(self, context: Context):
        context.scene.pixibox_selected_model = self.model
        return {"FINISHED"}
