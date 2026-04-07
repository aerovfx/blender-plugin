"""Addon preferences — stored persistently in Blender user prefs."""

import bpy
from bpy.props import StringProperty, BoolProperty, EnumProperty, IntProperty


class PixiboxPreferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    api_key: StringProperty(
        name="API Key",
        description="Your Pixibox DCC Plugin key (px_live_…). Get one at pixibox.ai/account → API Tokens",
        subtype="PASSWORD",
        default="",
    )

    server_url: StringProperty(
        name="Server URL",
        description="Pixibox server (default: https://pixibox.ai)",
        default="https://pixibox.ai",
    )

    default_model: EnumProperty(
        name="Default AI Model",
        items=[
            ("trellis-2", "Trellis 2 (Fast)", ""),
            ("hunyuan-3d", "Hunyuan 3D", ""),
            ("nvidia-edify", "NVIDIA Edify 3D", ""),
            ("meshy-v4", "Meshy v4", ""),
            ("triposr-v2", "TripoSR v2", ""),
            ("rodin-gen2", "Rodin Gen-2", ""),
        ],
        default="trellis-2",
    )

    auto_import: BoolProperty(
        name="Auto-Import after Generation",
        description="Automatically import the GLB into the viewport when generation completes",
        default=True,
    )

    auto_connect_bridge: BoolProperty(
        name="Auto-Connect Live Bridge",
        description="Automatically start the Live Bridge when Blender launches",
        default=False,
    )

    output_dir: StringProperty(
        name="Download Folder",
        description="Where downloaded GLB files are saved",
        subtype="DIR_PATH",
        default="//pixibox_assets/",
    )

    max_batch_size: IntProperty(
        name="Max Batch Size",
        description="Maximum images in one batch generation",
        default=10,
        min=1,
        max=50,
    )

    def draw(self, context):
        layout = self.layout

        # API Key
        box = layout.box()
        box.label(text="Authentication", icon="LOCKED")
        row = box.row(align=True)
        row.prop(self, "api_key")
        row.operator("pixibox.set_api_key", text="", icon="KEY_HLT")
        box.label(text="pixibox.ai/account → API Tokens → Create DCC Plugin Key", icon="INFO")

        # Defaults
        box = layout.box()
        box.label(text="Defaults", icon="PREFERENCES")
        box.prop(self, "default_model")
        box.prop(self, "auto_import")
        box.prop(self, "auto_connect_bridge")
        box.prop(self, "max_batch_size")

        # Advanced
        box = layout.box()
        box.label(text="Advanced", icon="MODIFIER")
        box.prop(self, "server_url")
        box.prop(self, "output_dir")


def get_preferences():
    """Return the PixiboxPreferences instance."""
    addon = bpy.context.preferences.addons.get(__package__)
    return addon.preferences if addon else None
