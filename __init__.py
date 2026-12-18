bl_info = {
    "name": "Albedolizer-Blender",
    "author": "INV.LVL",
    "version": (1, 1, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > Albedolizer",
    "description": "Generate PBR maps from Albedo textures via Albedolizer CLI",
    "category": "Material",
}

import os
import bpy
from . import preferences
from . import properties
from . import operators
from . import panels

classes = (
    preferences.AlbedolizerPreferences,
    properties.AlbedolizerProperties,
    operators.ALBEDOLIZER_OT_check_path,
    operators.ALBEDOLIZER_OT_copy_cli_path,
    operators.ALBEDOLIZER_OT_open_cli_folder,
    operators.ALBEDOLIZER_OT_pick_albedo,
    operators.ALBEDOLIZER_OT_clear_albedo,
    operators.ALBEDOLIZER_OT_maps_all,
    operators.ALBEDOLIZER_OT_maps_none,
    operators.ALBEDOLIZER_OT_generate_pbr,
    operators.ALBEDOLIZER_OT_batch_generate,
    operators.ALBEDOLIZER_OT_cancel_generation,
    operators.ALBEDOLIZER_OT_open_output_folder,
    operators.ALBEDOLIZER_OT_show_donate,
    operators.ALBEDOLIZER_OT_copy_wallet,
    operators.ALBEDOLIZER_OT_open_github,
    operators.ALBEDOLIZER_OT_open_itch,
    panels.ALBEDOLIZER_PT_main_panel,
    panels.ALBEDOLIZER_PT_settings,
)


def _find_bundled_cli():
    addon_dir = os.path.dirname(os.path.abspath(__file__))
    candidate = os.path.join(addon_dir, "cli", "albedolizer_cli.exe")
    if os.path.isfile(candidate):
        return candidate
    return ""


def register():
    for cls in classes:
        bpy.utils.register_class(cls)

    bpy.types.Scene.albedolizer = bpy.props.PointerProperty(
        type=properties.AlbedolizerProperties
    )

    if operators.on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(operators.on_load_post)

    addon = bpy.context.preferences.addons.get(__package__)
    prefs = addon.preferences if addon is not None else None
    if prefs is not None:
        bundled = _find_bundled_cli()
        if bundled:
            if not prefs.cli_path or not os.path.isfile(prefs.cli_path):
                prefs.cli_path = bundled
                print(f"Albedolizer-Blender: bundled CLI found -> {bundled}")
            else:
                print(f"Albedolizer-Blender: using user CLI -> {prefs.cli_path}")
        else:
            print("Albedolizer-Blender: bundled CLI not found, set path manually")

    print("Albedolizer-Blender: registered")


def unregister():
    if operators.on_load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(operators.on_load_post)
    operators.reset_generation_state(force=True)

    del bpy.types.Scene.albedolizer

    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)

    print("Albedolizer-Blender: unregistered")
