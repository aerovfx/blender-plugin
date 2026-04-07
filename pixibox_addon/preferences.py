"""Pixibox addon preferences."""

import bpy
from bpy.props import StringProperty, EnumProperty, BoolProperty
from .api import PixiboxAPI


class PixiboxPreferences(bpy.types.AddonPreferences):
    """Addon preferences for Pixibox AI."""

    bl_idname = __package__

    api_key: StringProperty(
        name="API Key",
        description="Your Pixibox.ai API key (px_live_...)",
        subtype="PASSWORD",
        default="",
    )

    default_model: EnumProperty(
        name="Default Model",
        items=[
            ("trellis-2", "Trellis 2", "Fast, high-quality 3D generation"),
            ("hunyuan-3d", "Hunyuan 3D", "High-quality photorealistic models"),
            ("nvidia-edify", "NVIDIA Edify 3D", "Professional 3D generation"),
        ],
        default="trellis-2",
    )

    auto_import: BoolProperty(
        name="Auto-Import Models",
        description="Automatically import generated models into scene",
        default=True,
    )

    server_url: StringProperty(
        name="Server URL",
        description="Pixibox server URL (leave empty for production)",
        default="",
    )

    output_directory: StringProperty(
        name="Output Directory",
        description="Directory for downloaded models",
        subtype="DIR_PATH",
        default="",
    )

    def draw(self, context):
        """Draw preferences UI."""
        layout = self.layout

        # Header
        row = layout.row()
        row.label(text="Pixibox AI - 3D Generation", icon="PLUGIN")

        layout.separator()

        # API Key Section
        box = layout.box()
        col = box.column()
        col.label(text="Authentication", icon="LOCK")
        col.prop(self, "api_key", text="API Key")

        row = col.row()
        row.operator(
            "pixibox.set_api_key",
            text="Validate Key",
            icon="CHECKMARK",
        )

        # Get key link
        row = col.row()
        row.label(text="Get your API key at: https://pixibox.ai/dashboard")

        layout.separator()

        # Settings Section
        box = layout.box()
        col = box.column()
        col.label(text="Settings", icon="PREFERENCES")
        col.prop(self, "default_model", text="Default Model")
        col.prop(self, "auto_import", text="Auto-Import")
        col.prop(self, "output_directory")
        col.prop(self, "server_url", text="Server URL (advanced)")

        layout.separator()

        # Documentation
        box = layout.box()
        col = box.column()
        col.label(text="Documentation", icon="INFO")
        col.label(text="Docs: https://pixibox.ai/docs/blender")
        col.label(text="Issues: https://github.com/aerovfx/blender-plugin/issues")


def get_preferences():
    """Get addon preferences."""
    return bpy.context.preferences.addons[__package__].preferences
