import bpy
from bpy.types import AddonPreferences
from bpy.props import StringProperty, EnumProperty, BoolProperty

from .translations import tr


class AlbedolizerPreferences(AddonPreferences):
    bl_idname = __package__

    language: EnumProperty(
        name="Language / Язык",
        items=[
            ("en", "English", ""),
            ("ru", "Русский", ""),
        ],
        default="en",
    )

    cli_path: StringProperty(
        name="Albedolizer CLI Path",
        description="Full path to albedolizer_cli.exe",
        subtype="FILE_PATH",
        default="",
    )

    output_subfolder: StringProperty(
        name="Output Subfolder",
        description="Subfolder next to Albedo texture where PBR maps are saved",
        default="_pbr",
    )

    auto_detect_preset: BoolProperty(
        name="Auto-detect preset from filename",
        description="If filename contains a known preset name (brick, metal, wood...), use it",
        default=True,
    )

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "language")
        layout.separator()
        layout.prop(self, "cli_path", text=tr(self, "prefs_cli_path"))
        layout.prop(self, "output_subfolder", text=tr(self, "prefs_output_subfolder"))
        layout.label(text=tr(self, "prefs_output_hint"), icon="INFO")
        layout.prop(
            self, "auto_detect_preset",
            text=tr(self, "autodetect_preset"),
        )
