bl_info = {
    "name": "Pixibox AI — 3D Asset Studio",
    "author": "Pixibox.ai",
    "version": (3, 0, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > Pixibox  |  View3D > Header > Pixibox Studio",
    "description": "AI-powered 3D generation with multi-image batch, model comparison, live bridge, and floating studio window",
    "category": "Import-Export",
    "doc_url": "https://pixibox.ai/docs/blender",
    "tracker_url": "https://github.com/aerovfx/blender-plugin/issues",
}

import bpy
from . import preferences, operators, panels, studio


classes = [
    # Preferences
    preferences.PixiboxPreferences,
    # Property Groups (must register before operators that use them)
    studio.PixiboxImageItem,
    studio.PixiboxResultItem,
    studio.PixiboxStudioProps,
    # Operators — Quick actions
    operators.PIXIBOX_OT_set_api_key,
    operators.PIXIBOX_OT_open_dashboard,
    operators.PIXIBOX_OT_generate,
    operators.PIXIBOX_OT_generate_from_viewport,
    operators.PIXIBOX_OT_toggle_live_bridge,
    operators.PIXIBOX_OT_push_to_dcc,
    # Operators — Studio window
    studio.PIXIBOX_OT_open_studio,
    studio.PIXIBOX_OT_add_images,
    studio.PIXIBOX_OT_remove_image,
    studio.PIXIBOX_OT_clear_images,
    studio.PIXIBOX_OT_batch_generate,
    studio.PIXIBOX_OT_import_result,
    studio.PIXIBOX_OT_import_all_results,
    studio.PIXIBOX_OT_compare_models,
    studio.PIXIBOX_OT_pick_comparison_winner,
    # UI Lists
    studio.PIXIBOX_UL_image_list,
    studio.PIXIBOX_UL_result_list,
    # Panels — N-panel sidebar
    panels.PIXIBOX_PT_quick_gen,
    panels.PIXIBOX_PT_bridge,
    panels.PIXIBOX_PT_results,
    # Floating window
    studio.PIXIBOX_PT_studio_images,
    studio.PIXIBOX_PT_studio_generate,
    studio.PIXIBOX_PT_studio_results,
    studio.PIXIBOX_PT_studio_compare,
]


def register():
    """Register all classes and properties."""
    for cls in classes:
        bpy.utils.register_class(cls)

    # Attach studio props to Scene
    bpy.types.Scene.pixibox = bpy.props.PointerProperty(type=studio.PixiboxStudioProps)

    # Register N-panel scene properties
    panels.register_scene_properties()


def unregister():
    """Unregister all classes and clean up."""
    # Disconnect Live Bridge
    bridge = operators.get_bridge()
    if bridge:
        bridge.stop()

    # Remove scene properties
    panels.unregister_scene_properties()
    if hasattr(bpy.types.Scene, "pixibox"):
        del bpy.types.Scene.pixibox

    for cls in reversed(classes):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass


if __name__ == "__main__":
    register()
