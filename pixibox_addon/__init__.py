"""
Pixibox 3D Blender Add-on
Generate 3D models using AI directly in Blender
"""

from typing import Set

import bpy

from . import operators, panels

# Addon metadata
bl_info = {
    "name": "Pixibox 3D",
    "description": "Generate 3D models using AI (Text-to-3D, Image-to-3D, USD Import/Export, Live Bridge)",
    "author": "Pixibox.ai",
    "version": (2, 0, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar (N-Panel)",
    "category": "3D View",
    "support": "COMMUNITY",
    "wiki_url": "https://docs.pixibox.ai/blender",
    "tracker_url": "https://github.com/pixibox/pixibox-3d-blender/issues",
}

# Classes to register
_classes: Set[type] = set()


def _register_class(cls: type) -> None:
    """Register a class and track it"""
    bpy.utils.register_class(cls)
    _classes.add(cls)


def register() -> None:
    """Register addon classes and properties"""
    # Register operators
    _register_class(operators.PIXIBOX_OT_generate)
    _register_class(operators.PIXIBOX_OT_generate_from_viewport)
    _register_class(operators.PIXIBOX_OT_import_generation)
    _register_class(operators.PIXIBOX_OT_export_usd)
    _register_class(operators.PIXIBOX_OT_bridge_reconnect)
    _register_class(operators.PIXIBOX_OT_bridge_disconnect)

    # Register panels
    _register_class(panels.PIXIBOX_PT_main_panel)
    _register_class(panels.PIXIBOX_PT_settings)

    # Register addon preferences
    _register_class(panels.PixiboxAddonPreferences)

    # Add scene properties for state management
    bpy.types.Scene.pixibox_generation_mode = bpy.props.EnumProperty(
        name="Generation Mode",
        description="Text-to-3D or Image-to-3D mode",
        items=[
            ("TEXT", "Text-to-3D", "Generate from text prompt"),
            ("IMAGE", "Image-to-3D", "Generate from image"),
        ],
        default="TEXT",
    )

    bpy.types.Scene.pixibox_text_prompt = bpy.props.StringProperty(
        name="Text Prompt",
        description="Text description for 3D model generation",
        default="",
    )

    bpy.types.Scene.pixibox_image_path = bpy.props.StringProperty(
        name="Image Path",
        description="Path to image for 3D model generation",
        default="",
        subtype="FILE_PATH",
    )

    bpy.types.Scene.pixibox_selected_model = bpy.props.StringProperty(
        name="AI Model",
        description="Selected AI model provider",
        default="nvidia-edify",
    )

    bpy.types.Scene.pixibox_is_generating = bpy.props.BoolProperty(
        name="Is Generating",
        description="Whether a generation is in progress",
        default=False,
    )

    bpy.types.Scene.pixibox_bridge_connected = bpy.props.BoolProperty(
        name="Bridge Connected",
        description="Whether Live Bridge is connected",
        default=False,
    )


def unregister() -> None:
    """Unregister addon classes and cleanup"""
    # Unregister in reverse order
    for cls in reversed(list(_classes)):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass

    _classes.clear()

    # Clean up scene properties
    if hasattr(bpy.types.Scene, "pixibox_generation_mode"):
        del bpy.types.Scene.pixibox_generation_mode
    if hasattr(bpy.types.Scene, "pixibox_text_prompt"):
        del bpy.types.Scene.pixibox_text_prompt
    if hasattr(bpy.types.Scene, "pixibox_image_path"):
        del bpy.types.Scene.pixibox_image_path
    if hasattr(bpy.types.Scene, "pixibox_selected_model"):
        del bpy.types.Scene.pixibox_selected_model
    if hasattr(bpy.types.Scene, "pixibox_is_generating"):
        del bpy.types.Scene.pixibox_is_generating
    if hasattr(bpy.types.Scene, "pixibox_bridge_connected"):
        del bpy.types.Scene.pixibox_bridge_connected


if __name__ == "__main__":
    register()
