"""Pixibox Asset Studio — floating window for batch generation & model comparison.

Opens via View3D > Sidebar > Pixibox > Open Asset Studio.
Uses a Blender SpaceProperties window with custom panels.

Features:
  1. Multi-image batch: add many images → gen all at once
  2. AI Model comparison: same image × multiple models → pick winner
  3. Results gallery with one-click import
  4. In-viewport preview via temp import
"""

import bpy
import os
import tempfile
import threading
from bpy.props import (
    StringProperty, EnumProperty, BoolProperty,
    IntProperty, CollectionProperty, FloatProperty,
    PointerProperty,
)
from .api import PixiboxAPI
from .preferences import get_preferences


# ─── Property Groups ──────────────────────────────────────────────────────────

class PixiboxImageItem(bpy.types.PropertyGroup):
    """One image in the batch queue."""
    filepath: StringProperty(name="File", subtype="FILE_PATH")
    filename: StringProperty(name="Name")
    status: StringProperty(name="Status", default="queued")  # queued | uploading | generating | done | error
    progress: FloatProperty(name="Progress", default=0.0, min=0.0, max=1.0)
    generation_id: StringProperty(default="")
    error_msg: StringProperty(default="")


class PixiboxResultItem(bpy.types.PropertyGroup):
    """One generated 3D result."""
    generation_id: StringProperty(name="ID")
    ai_model: StringProperty(name="Model")
    status: StringProperty(name="Status", default="processing")  # processing | completed | failed
    glb_url: StringProperty(name="GLB URL")
    source_name: StringProperty(name="Source")
    source_path: StringProperty(name="Source Path")
    imported: BoolProperty(name="Imported", default=False)
    # For comparison mode
    comparison_group: IntProperty(name="Group", default=0)
    is_winner: BoolProperty(name="Winner", default=False)


class PixiboxStudioProps(bpy.types.PropertyGroup):
    """All studio state, attached to bpy.types.Scene.pixibox."""

    # Image queue
    images: CollectionProperty(type=PixiboxImageItem)
    active_image_index: IntProperty(default=0)

    # Results
    results: CollectionProperty(type=PixiboxResultItem)
    active_result_index: IntProperty(default=0)

    # Generation settings
    batch_model: EnumProperty(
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

    # Compare mode — pick multiple models for the same image
    compare_mode: BoolProperty(
        name="Compare Models",
        description="Generate with multiple AI models and compare side-by-side",
        default=False,
    )
    compare_model_a: EnumProperty(
        name="Model A",
        items=[
            ("trellis-2", "Trellis 2", ""),
            ("hunyuan-3d", "Hunyuan 3D", ""),
            ("nvidia-edify", "NVIDIA Edify", ""),
            ("meshy-v4", "Meshy v4", ""),
            ("triposr-v2", "TripoSR v2", ""),
            ("rodin-gen2", "Rodin Gen-2", ""),
        ],
        default="trellis-2",
    )
    compare_model_b: EnumProperty(
        name="Model B",
        items=[
            ("trellis-2", "Trellis 2", ""),
            ("hunyuan-3d", "Hunyuan 3D", ""),
            ("nvidia-edify", "NVIDIA Edify", ""),
            ("meshy-v4", "Meshy v4", ""),
            ("triposr-v2", "TripoSR v2", ""),
            ("rodin-gen2", "Rodin Gen-2", ""),
        ],
        default="hunyuan-3d",
    )

    # State
    is_generating: BoolProperty(default=False)
    batch_progress: FloatProperty(default=0.0, min=0.0, max=1.0)
    batch_total: IntProperty(default=0)
    batch_done: IntProperty(default=0)
    comparison_group_counter: IntProperty(default=0)


# ─── UI Lists ─────────────────────────────────────────────────────────────────

class PIXIBOX_UL_image_list(bpy.types.UIList):
    bl_idname = "PIXIBOX_UL_image_list"

    def draw_item(self, context, layout, data, item, icon, active_data, active_property, index):
        row = layout.row(align=True)

        # Status icon
        if item.status == "queued":
            row.label(text="", icon="TIME")
        elif item.status == "uploading":
            row.label(text="", icon="EXPORT")
        elif item.status == "generating":
            row.label(text="", icon="SORTTIME")
        elif item.status == "done":
            row.label(text="", icon="CHECKMARK")
        elif item.status == "error":
            row.label(text="", icon="ERROR")

        # Filename
        row.label(text=item.filename or os.path.basename(item.filepath))

        # Progress for active items
        if item.status == "generating":
            row.label(text=f"{int(item.progress * 100)}%")

        # Remove button
        op = row.operator("pixibox.remove_image", text="", icon="X", emboss=False)
        op.index = index


class PIXIBOX_UL_result_list(bpy.types.UIList):
    bl_idname = "PIXIBOX_UL_result_list"

    def draw_item(self, context, layout, data, item, icon, active_data, active_property, index):
        row = layout.row(align=True)

        # Status
        if item.status == "completed":
            row.label(text="", icon="CHECKMARK")
        elif item.status == "failed":
            row.label(text="", icon="ERROR")
        else:
            row.label(text="", icon="SORTTIME")

        # Model + source
        col = row.column()
        col.label(text=item.ai_model)
        if item.source_name:
            sub = col.row()
            sub.scale_y = 0.7
            sub.label(text=item.source_name, icon="IMAGE_DATA")

        # Winner badge
        if item.is_winner:
            row.label(text="", icon="SOLO_ON")

        # Import button
        if item.status == "completed" and item.glb_url:
            if item.imported:
                row.label(text="", icon="FILE_TICK")
            else:
                op = row.operator("pixibox.import_result", text="", icon="IMPORT")
                op.result_index = index


# ─── Operators ────────────────────────────────────────────────────────────────

class PIXIBOX_OT_open_studio(bpy.types.Operator):
    """Open Pixibox Asset Studio floating window."""

    bl_idname = "pixibox.open_studio"
    bl_label = "Open Asset Studio"
    bl_options = {"REGISTER"}

    def execute(self, context):
        # Open a new floating Properties window
        bpy.ops.screen.area_dupli("INVOKE_DEFAULT")
        # The new area is the active one — switch to Properties space
        # (Blender will render our panels there because they use bl_space_type = PROPERTIES)
        self.report({"INFO"}, "Asset Studio opened — check the floating window")
        return {"FINISHED"}


class PIXIBOX_OT_add_images(bpy.types.Operator):
    """Add images to the batch queue (multi-select file browser)."""

    bl_idname = "pixibox.add_images"
    bl_label = "Add Images"
    bl_options = {"REGISTER"}

    # Built-in file selector
    directory: StringProperty(subtype="DIR_PATH")
    files: CollectionProperty(
        type=bpy.types.OperatorFileListElement,
    )
    filter_glob: StringProperty(default="*.png;*.jpg;*.jpeg;*.webp;*.tiff;*.bmp", options={"HIDDEN"})

    def execute(self, context):
        px = context.scene.pixibox
        added = 0
        for f in self.files:
            fp = os.path.join(self.directory, f.name)
            if os.path.isfile(fp):
                item = px.images.add()
                item.filepath = fp
                item.filename = f.name
                item.status = "queued"
                added += 1

        self.report({"INFO"}, f"Added {added} image(s) to queue")
        return {"FINISHED"}

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}


class PIXIBOX_OT_remove_image(bpy.types.Operator):
    """Remove an image from the batch queue."""

    bl_idname = "pixibox.remove_image"
    bl_label = "Remove Image"
    bl_options = {"REGISTER", "UNDO"}

    index: IntProperty()

    def execute(self, context):
        px = context.scene.pixibox
        if 0 <= self.index < len(px.images):
            px.images.remove(self.index)
        return {"FINISHED"}


class PIXIBOX_OT_clear_images(bpy.types.Operator):
    """Clear all images from the batch queue."""

    bl_idname = "pixibox.clear_images"
    bl_label = "Clear Queue"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        context.scene.pixibox.images.clear()
        return {"FINISHED"}


class PIXIBOX_OT_batch_generate(bpy.types.Operator):
    """Generate 3D models for all queued images (batch)."""

    bl_idname = "pixibox.batch_generate"
    bl_label = "Generate All"
    bl_options = {"REGISTER"}

    _timer = None
    _pending: list = []  # list of (image_index, gen_id, model_name)

    def execute(self, context):
        prefs = get_preferences()
        px = context.scene.pixibox

        if not prefs or not prefs.api_key:
            self.report({"ERROR"}, "API key not set")
            return {"CANCELLED"}

        if len(px.images) == 0:
            self.report({"ERROR"}, "Add images first")
            return {"CANCELLED"}

        api = PixiboxAPI(prefs.api_key, base_url=prefs.server_url)
        self._pending = []

        px.is_generating = True
        px.batch_total = len(px.images)
        px.batch_done = 0

        for i, img in enumerate(px.images):
            if img.status in ("done", "generating"):
                continue

            filepath = bpy.path.abspath(img.filepath)
            if not os.path.isfile(filepath):
                img.status = "error"
                img.error_msg = "File not found"
                continue

            img.status = "generating"
            model = px.batch_model

            ok, gen_id, msg = api.generate("image", filepath, model)
            if ok:
                img.generation_id = gen_id
                # Add result
                r = px.results.add()
                r.generation_id = gen_id
                r.ai_model = model
                r.status = "processing"
                r.source_name = img.filename
                r.source_path = filepath

                self._pending.append((i, gen_id, model))
            else:
                img.status = "error"
                img.error_msg = msg

        if not self._pending:
            px.is_generating = False
            self.report({"ERROR"}, "No images could be submitted")
            return {"CANCELLED"}

        self.report({"INFO"}, f"Batch: {len(self._pending)} generation(s) started")

        # Start polling
        wm = context.window_manager
        self._timer = wm.event_timer_add(2.0, window=context.window)
        wm.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type != "TIMER":
            if event.type == "ESC":
                self._cleanup(context)
                return {"CANCELLED"}
            return {"PASS_THROUGH"}

        prefs = get_preferences()
        px = context.scene.pixibox
        api = PixiboxAPI(prefs.api_key, base_url=prefs.server_url)

        still_pending = []
        for img_idx, gen_id, model in self._pending:
            status, url, msg = api.check_status(gen_id)

            # Update image item
            if 0 <= img_idx < len(px.images):
                img = px.images[img_idx]
                if status == "completed":
                    img.status = "done"
                    px.batch_done += 1
                elif status == "failed":
                    img.status = "error"
                    img.error_msg = msg
                    px.batch_done += 1

            # Update result item
            for r in px.results:
                if r.generation_id == gen_id:
                    r.status = status
                    if url:
                        r.glb_url = url
                    break

            if status in ("pending", "processing"):
                still_pending.append((img_idx, gen_id, model))

        self._pending = still_pending
        px.batch_progress = px.batch_done / max(px.batch_total, 1)

        if not self._pending:
            self._cleanup(context)
            self.report({"INFO"}, f"Batch complete: {px.batch_done}/{px.batch_total}")

            # Auto-import if preference is on
            if prefs.auto_import:
                bpy.ops.pixibox.import_all_results()

            return {"FINISHED"}

        return {"RUNNING_MODAL"}

    def _cleanup(self, context):
        px = context.scene.pixibox
        px.is_generating = False
        if self._timer:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None


class PIXIBOX_OT_import_result(bpy.types.Operator):
    """Download and import a single result GLB into the viewport."""

    bl_idname = "pixibox.import_result"
    bl_label = "Import Result"
    bl_options = {"REGISTER", "UNDO"}

    result_index: IntProperty()

    def execute(self, context):
        px = context.scene.pixibox
        if self.result_index < 0 or self.result_index >= len(px.results):
            self.report({"ERROR"}, "Invalid result index")
            return {"CANCELLED"}

        r = px.results[self.result_index]
        if not r.glb_url:
            self.report({"ERROR"}, "No GLB URL")
            return {"CANCELLED"}

        prefs = get_preferences()
        api = PixiboxAPI(prefs.api_key, base_url=prefs.server_url)
        tmp = os.path.join(tempfile.gettempdir(), f"pixibox_{r.generation_id}.glb")

        ok, msg = api.download_model(r.glb_url, tmp)
        if not ok:
            self.report({"ERROR"}, f"Download failed: {msg}")
            return {"CANCELLED"}

        try:
            bpy.ops.import_scene.gltf(filepath=tmp, merge_vertices=True)
            r.imported = True
            self.report({"INFO"}, f"Imported: {r.ai_model} — {r.source_name}")
        except Exception as e:
            self.report({"ERROR"}, f"Import failed: {e}")
            return {"CANCELLED"}
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass

        return {"FINISHED"}


class PIXIBOX_OT_import_all_results(bpy.types.Operator):
    """Import all completed results into the viewport."""

    bl_idname = "pixibox.import_all_results"
    bl_label = "Import All"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        px = context.scene.pixibox
        count = 0
        for i, r in enumerate(px.results):
            if r.status == "completed" and r.glb_url and not r.imported:
                bpy.ops.pixibox.import_result(result_index=i)
                count += 1

        self.report({"INFO"}, f"Imported {count} model(s)")
        return {"FINISHED"}


class PIXIBOX_OT_compare_models(bpy.types.Operator):
    """Generate the same image with two AI models for side-by-side comparison."""

    bl_idname = "pixibox.compare_models"
    bl_label = "Compare Models"
    bl_options = {"REGISTER"}

    _timer = None
    _gens: list = []  # [(gen_id, model)]

    def execute(self, context):
        prefs = get_preferences()
        px = context.scene.pixibox

        if not prefs or not prefs.api_key:
            self.report({"ERROR"}, "API key not set")
            return {"CANCELLED"}

        if len(px.images) == 0:
            self.report({"ERROR"}, "Add at least one image")
            return {"CANCELLED"}

        # Use the active image (or first)
        idx = min(px.active_image_index, len(px.images) - 1)
        img = px.images[idx]
        filepath = bpy.path.abspath(img.filepath)
        if not os.path.isfile(filepath):
            self.report({"ERROR"}, f"File not found: {filepath}")
            return {"CANCELLED"}

        models = [px.compare_model_a, px.compare_model_b]
        api = PixiboxAPI(prefs.api_key, base_url=prefs.server_url)

        px.comparison_group_counter += 1
        group = px.comparison_group_counter

        self._gens = []
        for m in models:
            ok, gen_id, msg = api.generate("image", filepath, m)
            if ok:
                r = px.results.add()
                r.generation_id = gen_id
                r.ai_model = m
                r.status = "processing"
                r.source_name = img.filename
                r.source_path = filepath
                r.comparison_group = group
                self._gens.append((gen_id, m))
            else:
                self.report({"WARNING"}, f"{m}: {msg}")

        if not self._gens:
            self.report({"ERROR"}, "Both models failed to start")
            return {"CANCELLED"}

        img.status = "generating"
        px.is_generating = True

        self.report({"INFO"}, f"Comparing {models[0]} vs {models[1]}")

        wm = context.window_manager
        self._timer = wm.event_timer_add(2.0, window=context.window)
        wm.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type != "TIMER":
            if event.type == "ESC":
                self._cleanup(context)
                return {"CANCELLED"}
            return {"PASS_THROUGH"}

        prefs = get_preferences()
        px = context.scene.pixibox
        api = PixiboxAPI(prefs.api_key, base_url=prefs.server_url)

        still = []
        for gen_id, model in self._gens:
            status, url, msg = api.check_status(gen_id)
            for r in px.results:
                if r.generation_id == gen_id:
                    r.status = status
                    if url:
                        r.glb_url = url
                    break
            if status in ("pending", "processing"):
                still.append((gen_id, model))

        self._gens = still

        if not self._gens:
            self._cleanup(context)
            self.report({"INFO"}, "Comparison ready — import both to compare!")
            return {"FINISHED"}

        return {"RUNNING_MODAL"}

    def _cleanup(self, context):
        context.scene.pixibox.is_generating = False
        if self._timer:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None


class PIXIBOX_OT_pick_comparison_winner(bpy.types.Operator):
    """Mark a comparison result as the winner."""

    bl_idname = "pixibox.pick_winner"
    bl_label = "Pick Winner"
    bl_options = {"REGISTER", "UNDO"}

    result_index: IntProperty()

    def execute(self, context):
        px = context.scene.pixibox
        if self.result_index < 0 or self.result_index >= len(px.results):
            return {"CANCELLED"}

        winner = px.results[self.result_index]
        group = winner.comparison_group

        # Clear other winners in same group
        for r in px.results:
            if r.comparison_group == group:
                r.is_winner = (r.generation_id == winner.generation_id)

        self.report({"INFO"}, f"Winner: {winner.ai_model}")
        return {"FINISHED"}


# ─── Studio Panels (displayed in a floating window) ──────────────────────────
# Using VIEW_3D + UI so they appear in the Pixibox sidebar tab.
# When user opens Asset Studio, a duplicate area is created.

class PIXIBOX_PT_studio_images(bpy.types.Panel):
    """Image queue panel."""
    bl_label = "Image Queue"
    bl_idname = "PIXIBOX_PT_studio_images"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"
    bl_parent_id = "PIXIBOX_PT_quick_gen"
    bl_options = {"DEFAULT_CLOSED"}
    bl_order = 10

    def draw(self, context):
        layout = self.layout
        px = context.scene.pixibox

        # Add images button
        row = layout.row(align=True)
        row.operator("pixibox.add_images", text="Add Images", icon="FILE_IMAGE")
        row.operator("pixibox.clear_images", text="", icon="TRASH")

        # Image list
        if len(px.images) > 0:
            layout.template_list(
                "PIXIBOX_UL_image_list", "",
                px, "images",
                px, "active_image_index",
                rows=min(len(px.images), 6),
            )

            layout.label(text=f"{len(px.images)} image(s) in queue", icon="INFO")
        else:
            layout.label(text="Drag images or click Add Images", icon="INFO")


class PIXIBOX_PT_studio_generate(bpy.types.Panel):
    """Batch generation controls."""
    bl_label = "Batch Generate"
    bl_idname = "PIXIBOX_PT_studio_generate"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"
    bl_parent_id = "PIXIBOX_PT_quick_gen"
    bl_options = {"DEFAULT_CLOSED"}
    bl_order = 11

    def draw(self, context):
        layout = self.layout
        px = context.scene.pixibox

        # AI model selector
        layout.prop(px, "batch_model", text="Model")

        # Progress bar during generation
        if px.is_generating:
            layout.progress(
                factor=px.batch_progress,
                text=f"{px.batch_done}/{px.batch_total}",
                type="BAR",
            )
            layout.label(text="Generating… press ESC to cancel", icon="SORTTIME")
        else:
            # Generate all button
            row = layout.row(align=True)
            row.scale_y = 1.5
            row.operator(
                "pixibox.batch_generate",
                text=f"Generate All ({len(px.images)} images)",
                icon="PLAY",
            )
            row.enabled = len(px.images) > 0


class PIXIBOX_PT_studio_results(bpy.types.Panel):
    """Results gallery."""
    bl_label = "Results"
    bl_idname = "PIXIBOX_PT_studio_results"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"
    bl_parent_id = "PIXIBOX_PT_quick_gen"
    bl_options = {"DEFAULT_CLOSED"}
    bl_order = 12

    def draw(self, context):
        layout = self.layout
        px = context.scene.pixibox

        if len(px.results) == 0:
            layout.label(text="No results yet", icon="INFO")
            return

        layout.template_list(
            "PIXIBOX_UL_result_list", "",
            px, "results",
            px, "active_result_index",
            rows=min(len(px.results), 8),
        )

        # Bulk import
        completed = sum(1 for r in px.results if r.status == "completed" and not r.imported)
        if completed > 0:
            row = layout.row(align=True)
            row.scale_y = 1.3
            row.operator(
                "pixibox.import_all_results",
                text=f"Import All ({completed})",
                icon="IMPORT",
            )


class PIXIBOX_PT_studio_compare(bpy.types.Panel):
    """Model comparison panel."""
    bl_label = "Compare Models"
    bl_idname = "PIXIBOX_PT_studio_compare"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"
    bl_parent_id = "PIXIBOX_PT_quick_gen"
    bl_options = {"DEFAULT_CLOSED"}
    bl_order = 13

    def draw(self, context):
        layout = self.layout
        px = context.scene.pixibox

        layout.label(text="Same image, two AI models — pick the best", icon="MOD_MIRROR")

        # Model selectors
        row = layout.row(align=True)
        row.prop(px, "compare_model_a", text="A")
        row.prop(px, "compare_model_b", text="B")

        # Compare button
        row = layout.row(align=True)
        row.scale_y = 1.4
        row.operator("pixibox.compare_models", text="Compare", icon="MOD_MIRROR")
        row.enabled = len(px.images) > 0 and not px.is_generating

        # Show comparison results grouped
        groups = {}
        for i, r in enumerate(px.results):
            if r.comparison_group > 0:
                groups.setdefault(r.comparison_group, []).append((i, r))

        for grp, items in sorted(groups.items(), reverse=True):
            box = layout.box()
            box.label(text=f"Comparison #{grp}", icon="MOD_MIRROR")

            for idx, r in items:
                row = box.row(align=True)

                # Status
                if r.status == "completed":
                    row.label(text="", icon="CHECKMARK")
                elif r.status == "failed":
                    row.label(text="", icon="ERROR")
                else:
                    row.label(text="", icon="SORTTIME")

                row.label(text=r.ai_model)

                if r.is_winner:
                    row.label(text="WINNER", icon="SOLO_ON")

                if r.status == "completed" and r.glb_url:
                    if not r.imported:
                        op = row.operator("pixibox.import_result", text="", icon="IMPORT")
                        op.result_index = idx
                    else:
                        row.label(text="", icon="FILE_TICK")

                    op = row.operator("pixibox.pick_winner", text="", icon="SOLO_ON")
                    op.result_index = idx
