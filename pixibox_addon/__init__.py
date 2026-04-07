bl_info = {
    "name": "Pixibox AI - 3D Generation",
    "author": "Pixibox.ai",
    "version": (2, 1, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > Pixibox",
    "description": "Generate 3D models from images or text using AI, with USD support and Live Bridge sync",
    "category": "Import-Export",
    "doc_url": "https://pixibox.ai/docs/blender",
    "tracker_url": "https://github.com/aerovfx/blender-plugin/issues",
}

import bpy
from . import operators, panels, preferences

classes = [
    preferences.PixiboxPreferences,
    operators.PIXIBOX_OT_set_api_key,
    operators.PIXIBOX_OT_open_dashboard,
    operators.PIXIBOX_OT_generate,
    operators.PIXIBOX_OT_generate_from_viewport,
    operators.PIXIBOX_OT_import_usd,
    operators.PIXIBOX_OT_push_scene,
    operators.PIXIBOX_OT_toggle_live_bridge,
    operators.PIXIBOX_OT_browse_scenes,
    panels.PIXIBOX_PT_main_panel,
]


def register():
    """Register all classes and scene properties."""
    for cls in classes:
        bpy.utils.register_class(cls)

    # Register panel UI properties
    panels.register_scene_properties()


def unregister():
    """Unregister all classes and clean up."""
    # Stop Live Bridge if running
    bridge = operators.get_bridge()
    if bridge:
        bridge.stop()

    for cls in reversed(classes):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass

    # Clean up scene properties
    props = [
        "pixibox_input_type", "pixibox_text_prompt", "pixibox_image_path",
        "pixibox_model", "pixibox_auto_import", "pixibox_export_format",
        "pixibox_usd_format", "pixibox_import_gen_id",
        "pixibox_live_bridge_connected", "pixibox_live_bridge_auto_import",
        "pixibox_scene_list", "pixibox_show_scene_browser",
    ]
    for prop in props:
        if hasattr(bpy.types.Scene, prop):
            delattr(bpy.types.Scene, prop)


if __name__ == "__main__":
    register()
