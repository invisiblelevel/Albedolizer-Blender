from bpy.types import PropertyGroup
from bpy.props import (
    BoolProperty,
    EnumProperty,
    FloatProperty,
    IntProperty,
    StringProperty,
)

from .helpers import MAP_KEYS, PRESET_ITEMS


_BIT_DEPTH_ITEMS = [
    ("default", "Default", "Use the CLI default for this map"),
    ("8", "8-bit", "Save this map as 8-bit"),
    ("16", "16-bit", "Save this map as 16-bit"),
]


class AlbedolizerProperties(PropertyGroup):

    pending_albedo: StringProperty(
        name="Pending Albedo",
        subtype="FILE_PATH",
        default="",
    )

    last_output_dir: StringProperty(
        name="Last Output Dir",
        subtype="DIR_PATH",
        default="",
    )

    preset: EnumProperty(
        name="Material Preset",
        items=PRESET_ITEMS,
        default="metal",
    )

    # ═══ Metallic Override ═══
    metallic_override: EnumProperty(
        name="Metallic Override",
        items=[
            ("preset", "Use preset", "Take the metallic mode from the material preset"),
            ("black", "Force black", "Always black (non-metallic)"),
            ("white", "Force white", "Always white (fully metallic)"),
            ("custom", "Custom map", "Use a custom grayscale metallic map"),
        ],
        default="preset",
    )

    custom_metallic_map: StringProperty(
        name="Custom Metallic Map",
        description="Grayscale image with white for metallic areas",
        subtype="FILE_PATH",
        default="",
    )

    custom_roughness_map: StringProperty(
        name="Custom Roughness Map",
        description="Optional grayscale roughness map; leave empty for procedural generation",
        subtype="FILE_PATH",
        default="",
    )

    correct_mode: EnumProperty(
        name="Correction",
        items=[
            ("none", "None", "No correction, just PBR"),
            ("ai", "AI", "AI correction"),
            ("math", "Math", "CLAHE fallback"),
        ],
        default="ai",
    )

    save_corrected_albedo: BoolProperty(
        name="Save corrected Albedo",
        description="Save the corrected Albedo as *_albedo.png and wire it into the material",
        default=True,
    )

    ai_model: EnumProperty(
        name="AI Model",
        items=[
            ("autolevels", "Autolevels", ""),
            ("lutwithbgrid", "LUTwithBGrid", ""),
        ],
        default="autolevels",
    )

    seamless: BoolProperty(name="Seamless", default=False)
    seamless_hipass: BoolProperty(name="Hi-pass", default=True)

    maps_height: BoolProperty(name="Height", default=True)
    maps_normal: BoolProperty(name="Normal", default=True)
    maps_ao: BoolProperty(name="AO", default=True)
    maps_roughness: BoolProperty(name="Roughness", default=True)
    maps_metallic: BoolProperty(name="Metallic", default=True)
    maps_edge: BoolProperty(name="Edge", default=True)
    maps_orm: BoolProperty(name="ORM", default=True)

    wire_ao: BoolProperty(
        name="Apply AO to Base Color",
        description="Multiply Albedo by AO when building the material",
        default=True,
    )

    # ═══ Advanced tuning (disabled by default: preset values are used) ═══
    use_advanced_tuning: BoolProperty(
        name="Override generation parameters",
        description="Override the selected preset with the values below",
        default=False,
    )

    height_blur: FloatProperty(
        name="Height blur", description="Blur radius for the height map",
        default=2.0, min=0.0, max=64.0,
    )
    normal_strength: FloatProperty(
        name="Normal strength", description="Strength of the generated normal map",
        default=1.5, min=0.0, max=20.0,
    )
    normal_smooth: FloatProperty(
        name="Normal smoothing", description="Smoothing before normal generation",
        default=1.5, min=0.0, max=64.0,
    )
    normal_high_pass: FloatProperty(
        name="Normal high-pass", description="High-pass radius for normal details",
        default=40.0, min=0.0, max=512.0,
    )
    normal_threshold: FloatProperty(
        name="Normal threshold", description="Noise threshold for normal generation",
        default=0.05, min=0.0, max=1.0, precision=3,
    )
    ao_radius: IntProperty(
        name="AO radius", description="Ambient occlusion radius in pixels",
        default=8, min=1, max=256,
    )
    ao_intensity: FloatProperty(
        name="AO intensity", description="Strength of ambient occlusion",
        default=1.5, min=0.0, max=20.0,
    )
    rough_base: FloatProperty(
        name="Roughness base", description="Base procedural roughness",
        default=0.7, min=0.0, max=1.0, subtype="FACTOR",
    )
    rough_var: FloatProperty(
        name="Roughness variation", description="Procedural roughness variation",
        default=0.3, min=0.0, max=1.0, subtype="FACTOR",
    )
    rough_detail: FloatProperty(
        name="Roughness detail", description="Amount of fine roughness detail",
        default=1.0, min=0.0, max=10.0,
    )

    # ═══ Per-map bit depth ═══
    bit_depth_height: EnumProperty(name="Height", items=_BIT_DEPTH_ITEMS, default="default")
    bit_depth_normal: EnumProperty(name="Normal", items=_BIT_DEPTH_ITEMS, default="default")
    bit_depth_ao: EnumProperty(name="AO", items=_BIT_DEPTH_ITEMS, default="default")
    bit_depth_roughness: EnumProperty(name="Roughness", items=_BIT_DEPTH_ITEMS, default="default")
    bit_depth_metallic: EnumProperty(name="Metallic", items=_BIT_DEPTH_ITEMS, default="default")
    bit_depth_edge: EnumProperty(name="Edge", items=_BIT_DEPTH_ITEMS, default="default")
    bit_depth_orm: EnumProperty(name="ORM", items=_BIT_DEPTH_ITEMS, default="default")

    engine: EnumProperty(
        name="Engine",
        items=[
            ("none", "None", "No engine packing"),
            ("unity_hdrp", "Unity HDRP", ""),
            ("unity_urp", "Unity URP", ""),
            ("unreal", "Unreal", ""),
            ("godot", "Godot", ""),
        ],
        default="none",
    )

    progress: FloatProperty(
        name="Progress",
        default=0.0,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
    )

    progress_label: StringProperty(
        name="Progress Label",
        default="",
    )

    is_generating: BoolProperty(
        name="Is Generating",
        default=False,
    )

    def get_maps_string(self):
        return ",".join(key for key in MAP_KEYS if getattr(self, f"maps_{key}", False))

    def get_generation_options(self):
        """Collect optional CLI flags without changing the default command."""
        options = {}

        if self.save_corrected_albedo:
            options["corrected_albedo"] = True

        if self.metallic_override == "custom":
            options["metallic_map"] = self.custom_metallic_map.strip()
        if self.custom_roughness_map.strip():
            options["roughness_map"] = self.custom_roughness_map.strip()

        if self.use_advanced_tuning:
            for key in (
                "height_blur", "normal_strength", "normal_smooth",
                "normal_high_pass", "normal_threshold", "ao_radius",
                "ao_intensity", "rough_base", "rough_var", "rough_detail",
            ):
                options[key] = getattr(self, key)

        bit_8 = []
        bit_16 = []
        for key in MAP_KEYS:
            if not getattr(self, f"maps_{key}", False):
                continue
            depth = getattr(self, f"bit_depth_{key}", "default")
            if depth == "8":
                bit_8.append(key)
            elif depth == "16":
                bit_16.append(key)
        if bit_8:
            options["bit_8"] = ",".join(bit_8)
        if bit_16:
            options["bit_16"] = ",".join(bit_16)

        return options
