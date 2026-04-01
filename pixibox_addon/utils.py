"""
Utility functions for Pixibox addon
"""

import os
import tempfile
from pathlib import Path
from typing import Optional, Tuple

import bpy
import numpy as np
from PIL import Image


def get_addon_preferences() -> "bpy.types.AddonPreferences":
    """
    Get Pixibox addon preferences

    Returns:
        Addon preferences object
    """
    return bpy.context.preferences.addons[__package__].preferences


def get_api_config() -> Tuple[str, str]:
    """
    Get API token and URL from preferences

    Returns:
        Tuple of (api_token, api_url)

    Raises:
        RuntimeError: If API token not configured
    """
    prefs = get_addon_preferences()

    api_token = prefs.api_token.strip()
    if not api_token:
        raise RuntimeError("API token not configured. Please set it in addon preferences.")

    api_url = prefs.api_url.strip() or "https://api.pixibox.ai"
    return api_token, api_url


def import_glb(filepath: str) -> Optional[bpy.types.Object]:
    """
    Import GLB file into current scene

    Args:
        filepath: Path to GLB file

    Returns:
        Imported root object or None if import failed
    """
    try:
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")

        # Import GLB
        bpy.ops.import_scene.gltf(filepath=filepath, import_pack_images=True)

        # Get last imported object
        imported_objects = [obj for obj in bpy.context.selected_objects]
        if imported_objects:
            return imported_objects[0]
        return None
    except Exception as e:
        raise RuntimeError(f"Failed to import GLB: {str(e)}") from e


def import_usd(filepath: str) -> Optional[bpy.types.Object]:
    """
    Import USD/USDA file into current scene

    Args:
        filepath: Path to USD/USDA file

    Returns:
        Imported root object or None if import failed
    """
    try:
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")

        # Import USD
        bpy.ops.import_scene.usd(filepath=filepath)

        # Get last imported object
        imported_objects = [obj for obj in bpy.context.selected_objects]
        if imported_objects:
            return imported_objects[0]
        return None
    except Exception as e:
        raise RuntimeError(f"Failed to import USD: {str(e)}") from e


def export_usd(
    objects: list[bpy.types.Object],
    filepath: str,
    format: str = "usdz",
) -> None:
    """
    Export objects as USD/USDZ

    Args:
        objects: List of objects to export
        filepath: Output file path
        format: Export format "usda" or "usdz"

    Raises:
        RuntimeError: If export fails
    """
    try:
        # Select objects
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)

        if not objects:
            raise ValueError("No objects to export")

        bpy.context.view_layer.objects.active = objects[0]

        # Export USD
        if format == "usdz":
            bpy.ops.wm.usd_export(
                filepath=filepath,
                selection_only=True,
                use_instancing=True,
            )
        else:  # usda
            bpy.ops.wm.usd_export(
                filepath=filepath,
                selection_only=True,
                use_instancing=True,
                use_mesh_instancing=True,
            )
    except Exception as e:
        raise RuntimeError(f"Failed to export USD: {str(e)}") from e


def get_viewport_render() -> Optional[Image.Image]:
    """
    Render current viewport and return as PIL Image

    Returns:
        PIL Image of viewport or None if render failed
    """
    try:
        # Create image for rendering
        render_size = (1024, 1024)
        render_filepath = os.path.join(tempfile.gettempdir(), "pixibox_viewport.png")

        # Set up render
        scene = bpy.context.scene
        old_format = scene.render.image_settings.file_format
        old_path = scene.render.filepath

        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = render_filepath
        scene.render.resolution_x = render_size[0]
        scene.render.resolution_y = render_size[1]

        # Render
        bpy.ops.render.render(write_still=True)

        # Restore settings
        scene.render.image_settings.file_format = old_format
        scene.render.filepath = old_path

        # Load image
        if os.path.exists(render_filepath):
            image = Image.open(render_filepath)
            return image
        return None
    except Exception as e:
        raise RuntimeError(f"Failed to render viewport: {str(e)}") from e


def scale_object(obj: bpy.types.Object, scale: float) -> None:
    """
    Scale object uniformly

    Args:
        obj: Object to scale
        scale: Scale factor
    """
    obj.scale = (scale, scale, scale)


def center_object(obj: bpy.types.Object) -> None:
    """
    Center object at world origin

    Args:
        obj: Object to center
    """
    # Calculate bounds
    if obj.type == "MESH":
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.origin_set(type="GEOMETRY_ORIGIN")
        obj.location = (0, 0, 0)


def create_material_from_image(image_path: str) -> Optional[bpy.types.Material]:
    """
    Create material from image texture

    Args:
        image_path: Path to image file

    Returns:
        Created material or None
    """
    try:
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")

        # Load image
        image = bpy.data.images.load(image_path)

        # Create material
        material = bpy.data.materials.new(name=Path(image_path).stem)
        material.use_nodes = True

        # Set up material nodes
        nodes = material.node_tree.nodes
        nodes.clear()

        # Add image texture
        image_node = nodes.new(type="ShaderNodeTexImage")
        image_node.image = image

        # Add principled BSDF
        bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")

        # Add output
        output = nodes.new(type="ShaderNodeOutputMaterial")

        # Connect nodes
        material.node_tree.links.new(image_node.outputs["Color"], bsdf.inputs["Base Color"])
        material.node_tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

        return material
    except Exception as e:
        raise RuntimeError(f"Failed to create material: {str(e)}") from e


def log_message(message: str, level: str = "INFO") -> None:
    """
    Log message to console and system console

    Args:
        message: Message to log
        level: Log level (INFO, WARNING, ERROR)
    """
    prefix = f"[Pixibox] {level}: "
    print(prefix + message)


def show_notification(message: str, title: str = "Pixibox") -> None:
    """
    Show notification to user via popup

    Args:
        message: Message text
        title: Popup title
    """
    def draw(self, context):
        self.layout.label(text=message)

    bpy.context.window_manager.popup_menu(draw, title=title, icon="INFO")
