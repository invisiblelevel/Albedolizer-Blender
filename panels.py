import os
import bpy
from bpy.types import Panel

from .helpers import MAP_KEYS
from .translations import tr


class ALBEDOLIZER_PT_main_panel(Panel):
    bl_label = "Albedolizer PBR"
    bl_idname = "ALBEDOLIZER_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Albedolizer"

    def draw(self, context):
        layout = self.layout
        props = context.scene.albedolizer
        prefs = context.preferences.addons[__package__].preferences

        # ═══ PROGRESS ═══
        if props.is_generating:
            progress_box = layout.box()
            progress_box.label(text=props.progress_label or "Working...", icon="TIME")
            progress_box.prop(props, "progress", text="", slider=True)
            row = progress_box.row()
            row.scale_y = 1.1
            row.operator(
                "albedolizer.cancel_generation",
                text=tr(prefs, "cancel_btn"),
                icon="X",
            )

        # ═══ CLI ═══
        box = layout.box()
        box.label(text=tr(prefs, "cli_section"), icon="CONSOLE")

        status_row = box.row()
        if prefs.cli_path and os.path.isfile(prefs.cli_path):
            status_row.label(text=tr(prefs, "cli_status_ok"), icon="CHECKMARK")
        elif prefs.cli_path:
            status_row.label(text=tr(prefs, "cli_status_missing"), icon="ERROR")
        else:
            status_row.label(text=tr(prefs, "cli_status_unknown"), icon="INFO")

        row = box.row(align=True)
        row.prop(prefs, "cli_path", text="")
        row.operator("albedolizer.check_path", text="", icon="FILE_REFRESH")

        row = box.row(align=True)
        row.operator("albedolizer.copy_cli_path", text=tr(prefs, "cli_copy"), icon="COPYDOWN")
        row.operator(
            "albedolizer.open_cli_folder",
            text=tr(prefs, "cli_open_folder"),
            icon="FILE_FOLDER",
        )

        # ═══ Albedo ═══
        layout.separator()
        layout.label(text=tr(prefs, "albedo_section"), icon="IMAGE_DATA")
        row = layout.row(align=True)
        row.label(
            text=os.path.basename(props.pending_albedo)
            if props.pending_albedo
            else tr(prefs, "no_file")
        )
        row.operator("albedolizer.pick_albedo", text="", icon="FILEBROWSER")
        row.operator("albedolizer.clear_albedo", text="", icon="X")

        # ═══ Preset ═══
        layout.separator()
        layout.label(text=tr(prefs, "preset_section"), icon="MATERIAL")
        layout.prop(props, "preset", text="")
        layout.prop(prefs, "auto_detect_preset", text=tr(prefs, "autodetect_preset"))

        # ═══ Metallic Override ═══
        layout.separator()
        layout.label(text=tr(prefs, "metallic_section"), icon="SHADERFX")
        layout.prop(props, "metallic_override", text="")
        if props.metallic_override == "custom":
            layout.prop(
                props, "custom_metallic_map",
                text=tr(prefs, "custom_metallic_map"),
            )

        # ═══ Correction ═══
        layout.separator()
        layout.label(text=tr(prefs, "correction_section"), icon="SHADERFX")
        layout.prop(props, "correct_mode", text="")
        if props.correct_mode == "ai":
            layout.prop(props, "ai_model", text=tr(prefs, "ai_model"))
        if props.correct_mode != "none":
            layout.prop(
                props, "save_corrected_albedo",
                text=tr(prefs, "save_corrected_albedo"),
            )

        # ═══ Seamless ═══
        layout.separator()
        layout.label(text=tr(prefs, "seamless_section"), icon="MESH_GRID")
        layout.prop(props, "seamless", text=tr(prefs, "seamless_enable"))
        if props.seamless:
            layout.prop(props, "seamless_hipass", text=tr(prefs, "seamless_hipass"))

        # ═══ Maps ═══
        layout.separator()
        row = layout.row()
        row.label(text=tr(prefs, "maps_section"), icon="TEXTURE")
        row.operator("albedolizer.maps_all", text=tr(prefs, "maps_all"))
        row.operator("albedolizer.maps_none", text=tr(prefs, "maps_none"))

        col = layout.column(align=True)
        row = col.row(align=True)
        row.prop(props, "maps_height", toggle=True)
        row.prop(props, "maps_normal", toggle=True)
        row = col.row(align=True)
        row.prop(props, "maps_ao", toggle=True)
        row.prop(props, "maps_roughness", toggle=True)
        row = col.row(align=True)
        row.prop(props, "maps_metallic", toggle=True)
        row.prop(props, "maps_edge", toggle=True)
        col.prop(props, "maps_orm", toggle=True)

        # ═══ Engine ═══
        layout.separator()
        layout.label(text=tr(prefs, "engine_section"), icon="EXPORT")
        layout.prop(props, "engine", text="")

        # ═══ Action buttons ═══
        layout.separator()
        row = layout.row()
        row.scale_y = 1.6
        row.enabled = not props.is_generating
        row.operator("albedolizer.generate_pbr", icon="PLAY", text=tr(prefs, "generate_btn"))

        row = layout.row()
        row.scale_y = 1.2
        row.enabled = not props.is_generating
        row.operator(
            "albedolizer.batch_generate",
            icon="DUPLICATE",
            text=tr(prefs, "generate_batch_btn"),
        )

        row = layout.row()
        row.scale_y = 1.1
        row.operator(
            "albedolizer.open_output_folder",
            icon="FILE_FOLDER",
            text=tr(prefs, "open_folder_btn"),
        )

        # ═══ Support ═══
        layout.separator()
        row = layout.row(align=True)
        row.operator("albedolizer.open_github", text=tr(prefs, "github_btn"), icon="URL")
        row.operator("albedolizer.open_itch", text=tr(prefs, "itch_btn"), icon="URL")

        row = layout.row()
        row.scale_y = 1.1
        row.operator("albedolizer.show_donate", text=tr(prefs, "support_btn"), icon="FUND")


class ALBEDOLIZER_PT_settings(Panel):
    bl_label = "PBR Settings"
    bl_idname = "ALBEDOLIZER_PT_settings"
    bl_parent_id = "ALBEDOLIZER_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Albedolizer"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        props = context.scene.albedolizer
        prefs = context.preferences.addons[__package__].preferences

        row = layout.row()
        row.enabled = props.maps_ao or props.maps_orm
        row.prop(props, "wire_ao", text=tr(prefs, "wire_ao"))

        layout.prop(
            props, "custom_roughness_map",
            text=tr(prefs, "custom_roughness_map"),
        )
        layout.prop(
            props, "use_advanced_tuning",
            text=tr(prefs, "tuning_enable"),
        )
        if props.use_advanced_tuning:
            box = layout.box()
            box.label(text=tr(prefs, "tuning_section"), icon="PREFERENCES")
            box.prop(props, "height_blur", text=tr(prefs, "tune_height_blur"))
            box.prop(props, "normal_strength", text=tr(prefs, "tune_normal_strength"))
            box.prop(props, "normal_smooth", text=tr(prefs, "tune_normal_smooth"))
            box.prop(props, "normal_high_pass", text=tr(prefs, "tune_normal_high_pass"))
            box.prop(props, "normal_threshold", text=tr(prefs, "tune_normal_threshold"))
            box.prop(props, "ao_radius", text=tr(prefs, "tune_ao_radius"))
            box.prop(props, "ao_intensity", text=tr(prefs, "tune_ao_intensity"))
            box.prop(props, "rough_base", text=tr(prefs, "tune_rough_base"))
            box.prop(props, "rough_var", text=tr(prefs, "tune_rough_var"))
            box.prop(props, "rough_detail", text=tr(prefs, "tune_rough_detail"))

        layout.separator()
        box = layout.box()
        box.label(text=tr(prefs, "bit_depth_section"), icon="IMAGE_ZDEPTH")
        for key in MAP_KEYS:
            box.prop(
                props, f"bit_depth_{key}",
                text=tr(prefs, f"maps_{key}"),
            )
