"""Integration smoke test to run inside Blender 4.2+.

Install/enable the add-on first, then run for example:

    blender --background --python tests/blender_smoke_test.py -- \
        --module albedolizer_blender \
        --cli path/to/albedolizer_cli.exe \
        --asset path/to/albedo.png \
        --workdir path/to/output
"""

import argparse
import os
import sys

import bpy
import addon_utils


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--module", default="albedolizer_blender")
    parser.add_argument("--cli", required=True)
    parser.add_argument("--asset", required=True)
    parser.add_argument("--workdir", required=True)
    return parser.parse_args(argv)


def norm(path):
    return os.path.normcase(os.path.abspath(path))


def linked_node(socket):
    assert socket.is_linked, f"{socket.name} is not linked"
    return socket.links[0].from_node


def texture_nodes(node_tree):
    return [node for node in node_tree.nodes if node.type == "TEX_IMAGE"]


def helpers(node_tree, role):
    return [node for node in node_tree.nodes if node.get("albedolizer_role") == role]


def main():
    args = parse_args()
    if args.module not in bpy.context.preferences.addons:
        addon_utils.enable(args.module, default_set=True, persistent=False)
    assert args.module in bpy.context.preferences.addons, "Enable the add-on before running"

    package = __import__(args.module, fromlist=["*"])
    from importlib import import_module
    cli_bridge = import_module(args.module + ".cli_bridge")
    node_builder = import_module(args.module + ".node_builder")

    prefs = bpy.context.preferences.addons[args.module].preferences
    prefs.cli_path = args.cli
    prefs.output_subfolder = "_pbr"
    prefs.language = "en"

    scene = bpy.context.scene
    props = scene.albedolizer
    props.pending_albedo = args.asset
    props.preset = "brick"
    props.correct_mode = "ai"
    props.ai_model = "autolevels"
    props.save_corrected_albedo = True
    props.wire_ao = True
    for key in ("height", "normal", "ao", "roughness", "metallic", "edge", "orm"):
        setattr(props, f"maps_{key}", True)
        setattr(props, f"bit_depth_{key}", "default")
    props.engine = "none"

    obj = bpy.context.view_layer.objects.active
    assert obj is not None and obj.type == "MESH", "Test needs an active mesh"
    obj.data.materials.clear()
    obj.active_material_index = 0

    out = os.path.join(args.workdir, "_pbr")
    options = props.get_generation_options()
    assert options == {"corrected_albedo": True}, options

    # Property-group options must reach the bridge with the expected names.
    props.metallic_override = "custom"
    props.custom_metallic_map = args.asset
    props.custom_roughness_map = args.asset
    props.use_advanced_tuning = True
    props.normal_strength = 2.25
    props.ao_radius = 7
    props.bit_depth_height = "8"
    props.bit_depth_ao = "16"
    options = props.get_generation_options()
    assert options["metallic_map"] == args.asset
    assert options["roughness_map"] == args.asset
    assert options["normal_strength"] == 2.25
    assert options["ao_radius"] == 7
    assert options["bit_8"] == "height"
    assert options["bit_16"] == "ao"
    props.metallic_override = "preset"
    props.custom_metallic_map = ""
    props.custom_roughness_map = ""
    props.use_advanced_tuning = False
    props.bit_depth_height = "default"
    props.bit_depth_ao = "default"
    assert props.get_generation_options() == {"corrected_albedo": True}

    oks = []
    ok, report = cli_bridge.run_generate(
        prefs.cli_path, args.asset, out, props.preset, props.correct_mode,
        props.ai_model, props.get_maps_string(), timeout=120,
        progress_callback=lambda pct, stage: oks.append((pct, stage)),
        options=options,
    )
    assert ok, f"CLI failed: {report}"
    assert oks, "No PROGRESS output was received"
    assert "albedo" in report["maps"], "Corrected Albedo was not saved"
    for key in ("height", "normal", "ao", "roughness", "metallic", "edge", "orm"):
        assert os.path.isfile(report["maps"][key]), f"Missing map: {key}"

    mat, created = node_builder.ensure_material(obj)
    assert created and obj.active_material == mat
    built = node_builder.build_pbr_nodes(
        mat, report, out, "brick_wall", wire_ao=True
    )
    assert len(built) == 8, len(built)
    tree = mat.node_tree
    assert len(texture_nodes(tree)) == 8
    principled = node_builder.get_principled(mat)
    assert principled is not None

    by_key = {node["albedolizer_map"]: node for node in built}
    assert norm(by_key["albedo"].image.filepath) == norm(report["maps"]["albedo"])
    assert by_key["albedo"].label == "Albedo"
    assert by_key["albedo"].image.colorspace_settings.name == "sRGB"
    for key in ("height", "normal", "ao", "roughness", "metallic", "edge", "orm"):
        assert by_key[key].image.colorspace_settings.name == "Non-Color", key
        assert by_key[key].image.get("albedolizer_file_stamp"), key

    # AO must be multiplied with the corrected Albedo in Base Color.
    ao_mix = linked_node(principled.inputs["Base Color"])
    assert ao_mix.get("albedolizer_role") == "ao_mix"
    assert ao_mix.data_type == "RGBA" and ao_mix.blend_type == "MULTIPLY"
    color_inputs = [socket for socket in ao_mix.inputs if socket.identifier in ("A_Color", "B_Color")]
    sources = {linked_node(socket) for socket in color_inputs}
    assert sources == {by_key["albedo"], by_key["ao"]}, sources
    assert linked_node(principled.inputs["Roughness"]) == by_key["roughness"]
    assert linked_node(principled.inputs["Metallic"]) == by_key["metallic"]
    normal_map = linked_node(principled.inputs["Normal"])
    assert normal_map.type == "NORMAL_MAP"
    assert linked_node(normal_map.inputs["Color"]) == by_key["normal"]
    assert not by_key["height"].outputs["Color"].is_linked

    # Regeneration is idempotent: texture nodes are reused, helpers are not duplicated.
    first_nodes = [node.as_pointer() for node in built]
    built_again = node_builder.build_pbr_nodes(
        mat, report, out, "brick_wall", wire_ao=True
    )
    assert [node.as_pointer() for node in built_again] == first_nodes
    assert len(texture_nodes(tree)) == 8
    assert len(helpers(tree, "normal_map")) == 1
    assert len(helpers(tree, "ao_mix")) == 1
    assert len(helpers(tree, "height_bump")) == 0

    # Turning AO off links Albedo straight to Base Color.
    node_builder.build_pbr_nodes(mat, report, out, "brick_wall", wire_ao=False)
    assert linked_node(principled.inputs["Base Color"]) == by_key["albedo"]
    assert len(helpers(tree, "ao_mix")) == 0

    # A bad report path must fail before helpers/links are stripped.
    node_count_before = len(tree.nodes)
    try:
        node_builder.build_pbr_nodes(
            mat,
            {"ok": True, "input": args.asset, "maps": {"roughness": os.path.join(out, "missing.png")}},
            out, "brick_wall",
        )
    except RuntimeError:
        pass
    else:
        raise AssertionError("Missing report map should fail validation")
    assert len(tree.nodes) == node_count_before
    assert linked_node(principled.inputs["Roughness"]) == by_key["roughness"]

    # ORM-only output must drive metallic/roughness channels and AO from R.
    orm_report = {"ok": True, "input": args.asset, "maps": {"orm": report["maps"]["orm"]}}
    built_orm = node_builder.build_pbr_nodes(
        mat, orm_report, out, "brick_wall", wire_ao=True
    )
    assert len(built_orm) == 2 and len(texture_nodes(tree)) == 2
    orm_texture = next(node for node in built_orm if node.get("albedolizer_map") == "orm")
    orm_sep = linked_node(principled.inputs["Roughness"])
    assert orm_sep.type == "SEPARATE_COLOR"
    assert linked_node(principled.inputs["Metallic"]).type == "SEPARATE_COLOR"
    ao_mix = linked_node(principled.inputs["Base Color"])
    assert ao_mix.get("albedolizer_role") == "ao_mix"
    ao_inputs = [socket for socket in ao_mix.inputs if socket.identifier == "B_Color"]
    assert linked_node(ao_inputs[0]) == orm_sep
    assert linked_node(orm_sep.inputs["Color"]) == orm_texture
    assert not helpers(tree, "normal_map")

    # Height-only output falls back to a Bump node instead of a Normal Map.
    height_report = {"ok": True, "input": args.asset, "maps": {"height": report["maps"]["height"]}}
    built_height = node_builder.build_pbr_nodes(
        mat, height_report, out, "brick_wall", wire_ao=True
    )
    assert len(built_height) == 2 and len(texture_nodes(tree)) == 2
    bump = linked_node(principled.inputs["Normal"])
    assert bump.type == "BUMP"
    assert linked_node(bump.inputs["Height"]) == built_height[1]
    assert not helpers(tree, "normal_map") and not helpers(tree, "ao_mix")

    # Untagged texture nodes left by add-on 1.0.0 are adopted, not duplicated.
    legacy = bpy.data.materials.new("LegacyAddonMaterial")
    legacy.use_nodes = True
    legacy_image = bpy.data.images.load(report["maps"]["roughness"], check_existing=True)
    legacy_node = legacy.node_tree.nodes.new("ShaderNodeTexImage")
    legacy_node.label = "Roughness"
    legacy_node.image = legacy_image
    legacy_principled = next(n for n in legacy.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    legacy.node_tree.links.new(legacy_node.outputs["Color"], legacy_principled.inputs["Roughness"])
    legacy_report = {
        "ok": True, "input": args.asset,
        "maps": {"roughness": report["maps"]["roughness"]},
    }
    built_legacy = node_builder.build_pbr_nodes(
        legacy, legacy_report, out, "brick_wall", wire_ao=True
    )
    adopted = next(node for node in built_legacy if node.get("albedolizer_map") == "roughness")
    assert adopted.as_pointer() == legacy_node.as_pointer(), "Legacy Roughness node was not adopted"
    assert len(texture_nodes(legacy.node_tree)) == 2  # adopted Roughness + source Albedo

    # Upgrade a typical 1.0.0 graph: source Albedo, Normal Map helper, Roughness.
    migrated = bpy.data.materials.new("LegacyUpgradeMaterial")
    migrated.use_nodes = True
    migrated_principled = next(n for n in migrated.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    migrated_nodes = migrated.node_tree.nodes
    migrated_links = migrated.node_tree.links
    old_source = migrated_nodes.new("ShaderNodeTexImage")
    old_source.label = "Albedo (source)"
    old_source.image = bpy.data.images.load(args.asset, check_existing=True)
    old_normal = migrated_nodes.new("ShaderNodeTexImage")
    old_normal.label = "Normal"
    old_normal.image = bpy.data.images.load(report["maps"]["normal"], check_existing=True)
    old_nmap = migrated_nodes.new("ShaderNodeNormalMap")
    migrated_links.new(old_normal.outputs["Color"], old_nmap.inputs["Color"])
    migrated_links.new(old_nmap.outputs["Normal"], migrated_principled.inputs["Normal"])
    old_roughness = migrated_nodes.new("ShaderNodeTexImage")
    old_roughness.label = "Roughness"
    old_roughness.image = bpy.data.images.load(report["maps"]["roughness"], check_existing=True)
    migrated_links.new(old_roughness.outputs["Color"], migrated_principled.inputs["Roughness"])
    migrated_links.new(old_source.outputs["Color"], migrated_principled.inputs["Base Color"])
    old_nmap_ptr = old_nmap.as_pointer()
    built_migrated = node_builder.build_pbr_nodes(
        migrated, report, out, "brick_wall", wire_ao=True
    )
    migrated_by_key = {node["albedolizer_map"]: node for node in built_migrated}
    assert len(built_migrated) == 8 and len(texture_nodes(migrated.node_tree)) == 8
    assert migrated_by_key["albedo"].as_pointer() == old_source.as_pointer()
    assert norm(migrated_by_key["albedo"].image.filepath) == norm(report["maps"]["albedo"])
    assert migrated_by_key["normal"].as_pointer() == old_normal.as_pointer()
    assert migrated_by_key["roughness"].as_pointer() == old_roughness.as_pointer()
    assert len(helpers(migrated.node_tree, "normal_map")) == 1
    assert helpers(migrated.node_tree, "normal_map")[0].as_pointer() != old_nmap_ptr

    # Legacy nodes for maps no longer generated must be removed with their links.
    stale = bpy.data.materials.new("LegacyStaleMaterial")
    stale.use_nodes = True
    stale_principled = next(n for n in stale.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    stale_roughness = stale.node_tree.nodes.new("ShaderNodeTexImage")
    stale_roughness.label = "Roughness"
    stale_roughness.image = bpy.data.images.load(report["maps"]["roughness"], check_existing=True)
    stale.node_tree.links.new(stale_roughness.outputs["Color"], stale_principled.inputs["Roughness"])
    built_stale = node_builder.build_pbr_nodes(
        stale, {"ok": True, "input": args.asset, "maps": {"normal": report["maps"]["normal"]}},
        out, "brick_wall", wire_ao=True,
    )
    assert len(texture_nodes(stale.node_tree)) == 2  # source Albedo + Normal
    assert len(built_stale) == 2
    assert not stale_principled.inputs["Roughness"].is_linked
    assert all(node.label != "Roughness" for node in texture_nodes(stale.node_tree))

    # Never silently replace a non-Principled shader that drives Material Output.
    custom_shader = bpy.data.materials.new("CustomEmissionMaterial")
    custom_shader.use_nodes = True
    custom_shader.node_tree.nodes.clear()
    custom_output = custom_shader.node_tree.nodes.new("ShaderNodeOutputMaterial")
    emission = custom_shader.node_tree.nodes.new("ShaderNodeEmission")
    custom_shader.node_tree.links.new(emission.outputs["Emission"], custom_output.inputs["Surface"])
    custom_count = len(custom_shader.node_tree.nodes)
    try:
        node_builder.build_pbr_nodes(
            custom_shader,
            {"ok": True, "input": args.asset, "maps": {"roughness": report["maps"]["roughness"]}},
            out, "brick_wall",
        )
    except RuntimeError as exc:
        assert "Principled" in str(exc)
    else:
        raise AssertionError("Existing non-Principled Surface link was overwritten")
    assert len(custom_shader.node_tree.nodes) == custom_count
    assert linked_node(custom_output.inputs["Surface"]) == emission

    # A material without a Principled BSDF gets one created and connected.
    bare = bpy.data.materials.new("BareMaterial")
    bare.use_nodes = True
    bare.node_tree.nodes.clear()
    built_bare = node_builder.build_pbr_nodes(
        bare, {"ok": True, "input": args.asset, "maps": {"roughness": report["maps"]["roughness"]}},
        out, "brick_wall",
    )
    bare_principled = node_builder.get_principled(bare)
    assert bare_principled is not None and len(built_bare) == 2
    bare_roughness = next(node for node in built_bare if node.get("albedolizer_map") == "roughness")
    assert linked_node(bare_principled.inputs["Roughness"]) == bare_roughness
    output = next(node for node in bare.node_tree.nodes if node.type == "OUTPUT_MATERIAL")
    assert linked_node(output.inputs["Surface"]) == bare_principled

    # The progress flag is not persisted after opening another file.
    scene.albedolizer.is_generating = True
    pkg_operators = import_module(args.module + ".operators")
    pkg_operators.reset_generation_state(force=False)
    assert not scene.albedolizer.is_generating

    print("SMOKE_PASS maps=8 idempotent=yes orm=yes bump=yes material=yes")


if __name__ == "__main__":
    main()
