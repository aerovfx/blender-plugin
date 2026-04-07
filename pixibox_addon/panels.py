"""N-panel sidebar — compact quick-actions for everyday use.

Layout:
  ┌─ Quick Generate ────────────────┐
  │  [Text / Image toggle]          │
  │  [prompt or file picker]        │
  │  AI Model: [dropdown]           │
  │  [▶ Generate]  [📷 Viewport]   │
  │  [★ Open Asset Studio]         │
  └─────────────────────────────────┘
  ┌─ Live Bridge ───────────────────┐
  │  ● Connected to pixibox.ai      │
  │  Auto-push: [on]                │
  │  [Connect / Disconnect]         │
  └─────────────────────────────────┘
  ┌─ Recent Results ────────────────┐
  │  ✔ trellis-2  01:23  [Import]   │
  │  ✔ hunyuan    01:45  [Import]   │
  │  … loading …                    │
  └─────────────────────────────────┘
"""

import bpy
from bpy.props import StringProperty, EnumProperty, BoolProperty
from .preferences import get_preferences
from .operators import get_bridge


# ─── Quick Generate Panel ─────────────────────────────────────────────────────

class PIXIBOX_PT_quick_gen(bpy.types.Panel):
    bl_label = "Pixibox AI"
    bl_idname = "PIXIBOX_PT_quick_gen"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"
    bl_order = 0

    def draw_header(self, context):
        self.layout.label(text="", icon="PLUGIN")

    def draw(self, context):
        layout = self.layout
        prefs = get_preferences()
        scn = context.scene

        # ── API Key gate ──────────────────────────────────────────────
        if not prefs or not prefs.api_key:
            col = layout.column(align=True)
            col.label(text="API Key required", icon="ERROR")
            col.operator("pixibox.set_api_key", icon="KEY_HLT")
            col.separator()
            col.label(text="pixibox.ai/account → API Tokens", icon="INFO")
            return

        # ── Input type toggle ─────────────────────────────────────────
        row = layout.row(align=True)
        row.prop(scn, "pixibox_input_type", expand=True)

        # ── Input field ───────────────────────────────────────────────
        if scn.pixibox_input_type == "text":
            layout.prop(scn, "pixibox_text_prompt", text="", icon="SMALL_TRI_RIGHT_VEC")
        else:
            layout.prop(scn, "pixibox_image_path", text="")

        # ── AI model ──────────────────────────────────────────────────
        layout.prop(scn, "pixibox_model", text="Model")

        # ── Action buttons ────────────────────────────────────────────
        row = layout.row(align=True)
        row.scale_y = 1.4

        gen_op = row.operator("pixibox.generate", text="Generate", icon="PLAY")
        row.operator("pixibox.generate_from_viewport", text="", icon="CAMERA_DATA")

        # ── Auto-import toggle ────────────────────────────────────────
        layout.prop(scn, "pixibox_auto_import", toggle=True, icon="IMPORT")

        layout.separator()

        # ── Open Studio button ────────────────────────────────────────
        row = layout.row(align=True)
        row.scale_y = 1.3
        row.operator(
            "pixibox.open_studio",
            text="Open Asset Studio",
            icon="WINDOW",
        )


# ─── Live Bridge Panel ────────────────────────────────────────────────────────

class PIXIBOX_PT_bridge(bpy.types.Panel):
    bl_label = "Live Bridge"
    bl_idname = "PIXIBOX_PT_bridge"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"
    bl_order = 1
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        bridge = get_bridge()
        connected = bridge is not None and bridge.is_connected()
        self.layout.label(text="", icon="CHECKMARK" if connected else "X")

    def draw(self, context):
        layout = self.layout
        scn = context.scene
        bridge = get_bridge()
        connected = bridge is not None and bridge.is_connected()

        # Status row
        row = layout.row(align=True)
        if connected:
            row.label(text="Connected to pixibox.ai", icon="LINKED")
        else:
            row.label(text="Disconnected", icon="UNLINKED")

        # Toggle button
        row = layout.row(align=True)
        if connected:
            row.operator("pixibox.toggle_live_bridge", text="Disconnect", icon="X", depress=True)
        else:
            row.operator("pixibox.toggle_live_bridge", text="Connect", icon="PLAY")

        # Auto-push option
        layout.prop(scn, "pixibox_bridge_auto_push", toggle=True, icon="EXPORT")

        # Push current selection
        if connected:
            row = layout.row(align=True)
            row.operator("pixibox.push_to_dcc", text="Push Selection → Web", icon="WORLD_DATA")


# ─── Recent Results Panel ─────────────────────────────────────────────────────

class PIXIBOX_PT_results(bpy.types.Panel):
    bl_label = "Recent Results"
    bl_idname = "PIXIBOX_PT_results"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"
    bl_order = 2
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        px = context.scene.pixibox

        if len(px.results) == 0:
            layout.label(text="No results yet", icon="INFO")
            layout.label(text="Generate models to see them here")
            return

        for i, r in enumerate(px.results):
            box = layout.box()
            row = box.row(align=True)

            # Status icon
            if r.status == "completed":
                row.label(text="", icon="CHECKMARK")
            elif r.status == "failed":
                row.label(text="", icon="ERROR")
            else:
                row.label(text="", icon="SORTTIME")

            # Model name + source image
            col = row.column()
            col.label(text=r.ai_model)
            if r.source_name:
                col.label(text=r.source_name, icon="IMAGE_DATA")

            # Import button
            if r.status == "completed" and r.glb_url:
                op = row.operator("pixibox.import_result", text="", icon="IMPORT")
                op.result_index = i


# ─── Scene property registration ──────────────────────────────────────────────

def register_scene_properties():
    S = bpy.types.Scene

    S.pixibox_input_type = EnumProperty(
        name="Input",
        items=[
            ("text", "Text", "Text prompt"),
            ("image", "Image", "Image file"),
        ],
        default="image",
    )

    S.pixibox_text_prompt = StringProperty(
        name="Prompt",
        description="Describe the 3D model to generate",
        default="",
    )

    S.pixibox_image_path = StringProperty(
        name="Image",
        description="Path to input image",
        subtype="FILE_PATH",
        default="",
    )

    S.pixibox_model = EnumProperty(
        name="AI Model",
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

    S.pixibox_auto_import = BoolProperty(
        name="Auto-Import Model",
        description="Import GLB into viewport when done",
        default=True,
    )

    S.pixibox_bridge_auto_push = BoolProperty(
        name="Auto-Receive from Web",
        description="Auto-import models pushed from pixibox.ai web app",
        default=True,
    )


def unregister_scene_properties():
    props = [
        "pixibox_input_type", "pixibox_text_prompt", "pixibox_image_path",
        "pixibox_model", "pixibox_auto_import", "pixibox_bridge_auto_push",
    ]
    for p in props:
        if hasattr(bpy.types.Scene, p):
            delattr(bpy.types.Scene, p)
