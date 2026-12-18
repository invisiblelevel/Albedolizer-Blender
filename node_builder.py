import os
import bpy


DATA_COLORSPACE = "Non-Color"
COLOR_COLORSPACE = "sRGB"

_MAP_ORDER = [
    "albedo", "roughness", "metallic", "normal",
    "ao", "height", "edge", "orm",
]
_MAP_Y_OFFSETS = {
    "albedo": 0,
    "roughness": -320,
    "metallic": -640,
    "normal": -960,
    "ao": -1280,
    "height": -1600,
    "edge": -1920,
    "orm": -2240,
}
_LEGACY_LABELS = {
    "albedo": "Albedo",
    "roughness": "Roughness",
    "metallic": "Metallic",
    "normal": "Normal",
}


def _norm_path(path):
    if not path:
        return ""
    try:
        path = bpy.path.abspath(path)
    except Exception:
        pass
    return os.path.normcase(os.path.normpath(os.path.abspath(path)))


def _set_colorspace(img, colorspace):
    if not colorspace or not getattr(img, "colorspace_settings", None):
        return
    try:
        if img.colorspace_settings.name != colorspace:
            img.colorspace_settings.name = colorspace
    except Exception:
        pass


def get_principled(mat):
    if mat is None or not getattr(mat, "node_tree", None):
        return None
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return node
    return None


def supports_materials(obj):
    data = getattr(obj, "data", None)
    return data is not None and getattr(data, "materials", None) is not None


def ensure_image(path, name, colorspace=None):
    if not path:
        return None
    try:
        path = bpy.path.abspath(path)
    except Exception:
        pass
    if not os.path.isfile(path):
        return None

    target = _norm_path(path)
    img = None
    created_now = False
    for candidate in bpy.data.images:
        if _norm_path(candidate.filepath) == target:
            img = candidate
            break

    if img is None:
        try:
            img = bpy.data.images.load(path, check_existing=True)
        except Exception:
            return None
        created_now = True
        if name:
            try:
                img.name = name
            except Exception:
                pass

    # The CLI overwrites maps in place. Refresh cached pixels when the file
    # changed since our last load/build (also covers nodes from add-on 1.0.0).
    try:
        stat = os.stat(path)
        stamp = f"{stat.st_mtime_ns}:{stat.st_size}"
    except OSError:
        stamp = ""
    if stamp:
        if not created_now and img.get("albedolizer_file_stamp") != stamp:
            try:
                img.reload()
            except Exception:
                pass
        try:
            img["albedolizer_file_stamp"] = stamp
        except Exception:
            pass

    _set_colorspace(img, colorspace)
    return img


def ensure_material(obj, preferred=None):
    """Return an existing target material or create one on the object."""
    data = getattr(obj, "data", None)
    materials = getattr(data, "materials", None) if data is not None else None
    if materials is None:
        raise ValueError(f"Object '{getattr(obj, 'name', '?')}' cannot hold materials")

    mat = None
    if preferred is not None:
        try:
            # Only reuse the material if it is still assigned to this object.
            if materials.get(preferred.name) is not None:
                mat = preferred
        except Exception:
            mat = None
    if mat is None:
        mat = obj.active_material
    if mat is not None:
        return mat, False

    mat = bpy.data.materials.new(name=f"{obj.name}_Albedolizer")
    mat.use_nodes = True
    materials.append(mat)
    try:
        obj.active_material_index = len(materials) - 1
    except Exception:
        pass
    return mat, True


def _ensure_principled(mat):
    if not mat.use_nodes:
        mat.use_nodes = True
    node_tree = mat.node_tree
    if node_tree is None:
        raise RuntimeError(f"Material '{mat.name}' has no node tree")

    nodes = node_tree.nodes
    links = node_tree.links
    principled = next((node for node in nodes if node.type == "BSDF_PRINCIPLED"), None)
    if principled is not None:
        return node_tree, principled

    output = next((node for node in nodes if node.type == "OUTPUT_MATERIAL"), None)
    if output is not None:
        surface = output.inputs.get("Surface")
        if surface is not None and surface.is_linked:
            raise RuntimeError(
                f"Material '{mat.name}' has no Principled BSDF and its Surface is "
                "already connected; refusing to replace the existing shader"
            )
    if output is None:
        output = nodes.new("ShaderNodeOutputMaterial")
        output.location = (520, 0)

    principled = nodes.new("ShaderNodeBsdfPrincipled")
    principled.location = (160, 0)
    surface = output.inputs.get("Surface")
    if surface is not None:
        links.new(principled.outputs["BSDF"], surface)
    return node_tree, principled


def _resolve_report_path(value, output_dir):
    if not value:
        return ""
    try:
        value = bpy.path.abspath(value)
    except Exception:
        pass
    if os.path.isabs(value):
        return os.path.normpath(value)
    candidate = os.path.abspath(value)
    if os.path.isfile(candidate):
        return candidate
    return os.path.normpath(os.path.join(output_dir or "", value))


def _tag(node, role, map_key=None):
    node["albedolizer_role"] = role
    if map_key is not None:
        node["albedolizer_map"] = map_key


def _remove_node(node_tree, node):
    try:
        node_tree.nodes.remove(node)
    except Exception:
        pass


def _clear_managed_helpers(node_tree):
    for node in list(node_tree.nodes):
        role = node.get("albedolizer_role")
        if role and role != "map":
            _remove_node(node_tree, node)


def _tag_legacy_nodes(node_tree):
    """Tag image/helper nodes created by add-on 1.0.0 before rebuilding.

    Old releases did not set custom properties. Recognising their labels and
    generated ``*_<map>.png`` filenames lets us adopt or prune them, instead of
    leaving stale links or duplicate normal-map nodes after an upgrade.
    """
    nodes = node_tree.nodes
    for node in list(nodes):
        if (
            node.type != "TEX_IMAGE"
            or node.get("albedolizer_role")
            or node.image is None
        ):
            continue

        label = node.label
        filename = os.path.basename(_norm_path(node.image.filepath)).casefold()
        key = None
        if label == "Albedo (source)":
            key = "albedo"
        elif label == "Albedo" and filename.endswith("_albedo.png"):
            key = "albedo"
        else:
            for candidate in ("roughness", "metallic", "normal"):
                if label == _LEGACY_LABELS[candidate] and filename.endswith(
                    f"_{candidate}.png"
                ):
                    key = candidate
                    break

        if key is not None:
            _tag(node, "map", key)

    # The 1.0.0 Normal Map helper has no tag. Tag it when it belongs to the
    # legacy Normal image chain so _clear_managed_helpers removes it.
    for node in list(nodes):
        if node.type != "NORMAL_MAP" or node.get("albedolizer_role"):
            continue
        color_input = node.inputs.get("Color")
        if color_input is None or not color_input.is_linked:
            continue
        source = color_input.links[0].from_node
        if (
            source.get("albedolizer_role") == "map"
            and source.get("albedolizer_map") == "normal"
        ):
            _tag(node, "normal_map")


def _new_helper(node_tree, node_type, role, location, label):
    node = node_tree.nodes.new(node_type)
    node.label = label
    node.location = location
    _tag(node, role)
    return node


def _find_map_node(node_tree, key, image, label):
    for node in node_tree.nodes:
        if (
            node.type == "TEX_IMAGE"
            and node.get("albedolizer_role") == "map"
            and node.get("albedolizer_map") == key
        ):
            node.image = image
            node.label = label
            return node
    return None


def _mix_socket(sockets, identifier, fallback_index):
    for socket in sockets:
        if socket.identifier == identifier:
            return socket
    if len(sockets) > fallback_index:
        return sockets[fallback_index]
    return None


def _make_ao_multiply(node_tree, location):
    """Create a color multiply node across Blender's Mix socket layouts."""
    node = _new_helper(node_tree, "ShaderNodeMix", "ao_mix", location, "AO × Albedo")
    try:
        node.data_type = "RGBA"
        node.blend_type = "MULTIPLY"
        node.clamp_result = False
        factor = _mix_socket(node.inputs, "Factor_Float", 0)
        color_a = _mix_socket(node.inputs, "A_Color", 6)
        color_b = _mix_socket(node.inputs, "B_Color", 7)
        result = _mix_socket(node.outputs, "Result_Color", 2)
        if factor is not None:
            factor.default_value = 1.0
        return color_a, color_b, result
    except Exception:
        _remove_node(node_tree, node)
        raise


def _link(links, output_socket, input_socket):
    if output_socket is not None and input_socket is not None:
        links.new(output_socket, input_socket)


def build_pbr_nodes(mat, report, output_dir, base_name, wire_ao=True):
    """(Re)build generated PBR nodes and return the texture nodes in use.

    Tagged texture nodes are reused on subsequent runs and helpers are rebuilt,
    so regenerating does not accumulate duplicate Normal Map / AO nodes.
    """
    report_maps = report.get("maps") or {}
    paths = {}
    missing = []
    for key in _MAP_ORDER:
        raw_path = report_maps.get(key)
        if not raw_path:
            continue
        path = _resolve_report_path(raw_path, output_dir)
        if path and os.path.isfile(path):
            paths[key] = path
        else:
            missing.append(key)

    if missing:
        raise RuntimeError(
            "Generated map file(s) not found: " + ", ".join(missing)
        )

    albedo_source_path = ""
    if "albedo" not in paths:
        albedo_source_path = _resolve_report_path(report.get("input"), output_dir)
        if albedo_source_path and os.path.isfile(albedo_source_path):
            paths["albedo"] = albedo_source_path

    if not paths:
        raise RuntimeError("CLI report contains no readable texture files")

    # Validate and load every image BEFORE touching the existing node tree.
    # A moved/deleted map file must not strip helpers from a working material.
    loaded = {}
    for key in _MAP_ORDER:
        path = paths.get(key)
        if not path:
            continue
        is_albedo = key == "albedo"
        is_source = (
            is_albedo
            and bool(albedo_source_path)
            and _norm_path(path) == _norm_path(albedo_source_path)
        )
        if is_albedo and is_source:
            label = "Albedo (source)"
            name = f"{base_name}_albedo_src"
        else:
            label = key.capitalize() if key != "ao" and key != "orm" else key.upper()
            if key == "albedo":
                label = "Albedo"
            name = f"{base_name}_{key}"

        image = ensure_image(
            path, name,
            colorspace=COLOR_COLORSPACE if is_albedo else DATA_COLORSPACE,
        )
        if image is None:
            continue
        loaded[key] = (image, label)

    if not loaded:
        raise RuntimeError("CLI report lists texture files, but none could be loaded")

    node_tree, principled = _ensure_principled(mat)
    nodes = node_tree.nodes
    links = node_tree.links
    _tag_legacy_nodes(node_tree)
    _clear_managed_helpers(node_tree)

    px = principled.location.x + 350
    py = principled.location.y
    map_nodes = {}

    for key in _MAP_ORDER:
        if key not in loaded:
            continue
        image, label = loaded[key]
        node = _find_map_node(
            node_tree, key, image, label,
        )
        if node is None:
            node = nodes.new("ShaderNodeTexImage")
            _tag(node, "map", key)
        node.image = image
        node.label = label
        node.location = (px, py + _MAP_Y_OFFSETS[key])
        node.width = 200
        map_nodes[key] = node

    # Prune maps that are no longer generated and collapse duplicates left by
    # repeated 1.0.0 runs. Only our tagged nodes are ever removed.
    keep_pointers = {key: node.as_pointer() for key, node in map_nodes.items()}
    for node in list(nodes):
        if node.get("albedolizer_role") != "map":
            continue
        key = node.get("albedolizer_map")
        if key not in keep_pointers or node.as_pointer() != keep_pointers[key]:
            _remove_node(node_tree, node)

    albedo_node = map_nodes.get("albedo")
    normal_node = map_nodes.get("normal")
    height_node = map_nodes.get("height")
    ao_node = map_nodes.get("ao")
    rough_node = map_nodes.get("roughness")
    metal_node = map_nodes.get("metallic")
    orm_node = map_nodes.get("orm")

    orm_sep = None
    need_orm = orm_node is not None and (
        rough_node is None
        or metal_node is None
        or (wire_ao and ao_node is None)
    )
    if need_orm:
        orm_sep = _new_helper(
            node_tree, "ShaderNodeSeparateColor", "orm_separate",
            (px + 320, py + _MAP_Y_OFFSETS["orm"]), "ORM: R=AO G=Rough B=Metal",
        )
        _link(links, orm_node.outputs.get("Color"), orm_sep.inputs.get("Color"))

    ao_output = ao_node.outputs.get("Color") if ao_node is not None else None
    if ao_output is None and orm_sep is not None and wire_ao:
        ao_output = orm_sep.outputs.get("Red")

    base_color_input = principled.inputs.get("Base Color")
    if albedo_node is not None:
        if wire_ao and ao_output is not None:
            color_a, color_b, result = _make_ao_multiply(
                node_tree, (px + 300, py + _MAP_Y_OFFSETS["ao"])
            )
            _link(links, albedo_node.outputs.get("Color"), color_a)
            _link(links, ao_output, color_b)
            _link(links, result, base_color_input)
        else:
            _link(links, albedo_node.outputs.get("Color"), base_color_input)

    rough_input = principled.inputs.get("Roughness")
    if rough_node is not None:
        _link(links, rough_node.outputs.get("Color"), rough_input)
    elif orm_sep is not None:
        _link(links, orm_sep.outputs.get("Green"), rough_input)

    metal_input = principled.inputs.get("Metallic")
    if metal_node is not None:
        _link(links, metal_node.outputs.get("Color"), metal_input)
    elif orm_sep is not None:
        _link(links, orm_sep.outputs.get("Blue"), metal_input)

    normal_input = principled.inputs.get("Normal")
    if normal_node is not None:
        nmap = _new_helper(
            node_tree, "ShaderNodeNormalMap", "normal_map",
            (px + 320, py + _MAP_Y_OFFSETS["normal"]), "Normal Map",
        )
        nmap.space = "TANGENT"
        strength = nmap.inputs.get("Strength")
        if strength is not None:
            strength.default_value = 1.0
        _link(links, normal_node.outputs.get("Color"), nmap.inputs.get("Color"))
        _link(links, nmap.outputs.get("Normal"), normal_input)
    elif height_node is not None:
        bump = _new_helper(
            node_tree, "ShaderNodeBump", "height_bump",
            (px + 320, py + _MAP_Y_OFFSETS["height"]), "Height (Bump fallback)",
        )
        strength = bump.inputs.get("Strength")
        distance = bump.inputs.get("Distance")
        if strength is not None:
            strength.default_value = 1.0
        if distance is not None:
            distance.default_value = 0.1
        _link(links, height_node.outputs.get("Color"), bump.inputs.get("Height"))
        _link(links, bump.outputs.get("Normal"), normal_input)

    return [map_nodes[key] for key in _MAP_ORDER if key in map_nodes]
