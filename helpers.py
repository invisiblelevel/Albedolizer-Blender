"""Pure helpers shared by the Blender UI and the CLI bridge."""

import os
import re


MAP_KEYS = ("height", "normal", "ao", "roughness", "metallic", "edge", "orm")

MAP_LABELS = {
    "height": "Height",
    "normal": "Normal",
    "ao": "AO",
    "roughness": "Roughness",
    "metallic": "Metallic",
    "edge": "Edge",
    "orm": "ORM",
}

# Keep this list in sync with the presets supported by Albedolizer CLI.
PRESET_ITEMS = [
    ("metal", "Metal", ""),
    ("rust", "Rust", ""),
    ("oxidized_metal", "Oxidized Metal", ""),
    ("patina", "Patina", ""),
    ("brass", "Brass", ""),
    ("aluminum", "Aluminum", ""),
    ("copper", "Copper", ""),
    ("wood", "Wood", ""),
    ("leaves", "Leaves", ""),
    ("moss", "Moss", ""),
    ("organic", "Organic", ""),
    ("grass", "Grass", ""),
    ("bark", "Bark", ""),
    ("stone", "Stone", ""),
    ("concrete", "Concrete", ""),
    ("brick", "Brick", ""),
    ("ground", "Ground", ""),
    ("asphalt", "Asphalt", ""),
    ("marble", "Marble", ""),
    ("sand", "Sand", ""),
    ("clay", "Clay", ""),
    ("granite", "Granite", ""),
    ("stucco", "Stucco", ""),
    ("gemstone", "Gemstone", ""),
    ("tile", "Tile", ""),
    ("gravel", "Gravel", ""),
    ("coal", "Coal", ""),
    ("roof_tiles", "Roof Tiles", ""),
    ("plastic", "Plastic", ""),
    ("rubber", "Rubber", ""),
    ("glass", "Glass", ""),
    ("ceramic", "Ceramic", ""),
    ("painted_metal", "Painted Metal", ""),
    ("carbon", "Carbon", ""),
    ("cardboard", "Cardboard", ""),
    ("cotton", "Cotton", ""),
    ("wool", "Wool", ""),
    ("silk", "Silk", ""),
    ("denim", "Denim", ""),
    ("carpet", "Carpet", ""),
    ("velvet", "Velvet", ""),
    ("water", "Water", ""),
    ("mud", "Mud", ""),
    ("snow", "Snow", ""),
    ("ice", "Ice", ""),
    ("leather", "Leather", ""),
    ("fur", "Fur", ""),
    ("skin", "Skin", ""),
    ("scales", "Scales", ""),
    ("bone", "Bone", ""),
]

_PRESETS_BY_SPECIFICITY = sorted(
    (key for key, _label, _description in PRESET_ITEMS),
    key=lambda key: (-len(key), key),
)


def detect_preset_from_filename(filename, current):
    """Return the most specific preset mentioned in a filename.

    Matching is token based, so ``oxidized_metal`` wins over ``metal`` and
    ``roof_tiles`` wins over ``tile``. Short false positives such as
    ``furniture`` -> ``fur`` are avoided as well.
    """
    if not filename:
        return current

    stem = os.path.splitext(os.path.basename(filename))[0].lower()
    tokens = [token for token in re.split(r"[^a-z0-9]+", stem) if token]
    if not tokens:
        return current

    token_set = set(tokens)
    joined = "_" + "_".join(tokens) + "_"

    # Check multi-word presets first: oxidized_metal and painted_metal must
    # win over their "metal" token, and roof_tiles over "tile".
    for key in _PRESETS_BY_SPECIFICITY:
        if "_" in key and ("_" + key + "_") in joined:
            return key

    for key in _PRESETS_BY_SPECIFICITY:
        if key in token_set:
            return key

    return current


def resolve_output_dir(albedo_path, subfolder):
    """Resolve the output folder and reject absolute or parent-relative paths."""
    folder = (subfolder or "").strip()
    if not folder:
        folder = "_pbr"

    # Accept both slash styles regardless of the host OS.
    folder = folder.replace("\\", os.sep).replace("/", os.sep)
    drive, _tail = os.path.splitdrive(folder)
    parts = [part for part in folder.split(os.sep) if part not in ("", ".")]
    rooted = folder.startswith(os.sep) or (os.altsep is not None and folder.startswith(os.altsep))
    if drive or rooted or os.path.isabs(folder) or not parts or any(part == ".." for part in parts):
        raise ValueError("Output subfolder must be relative and must not contain '..'")

    return os.path.normpath(os.path.join(os.path.abspath(os.path.dirname(albedo_path)), *parts))


def get_maps_string(props):
    """Compatibility helper for callers that only have a property group."""
    return ",".join(key for key in MAP_KEYS if getattr(props, f"maps_{key}", False))
