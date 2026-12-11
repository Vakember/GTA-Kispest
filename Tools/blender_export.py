"""Bake manifest OBJ tiles to FBX with stable, reusable names."""
import hashlib
import json
import sys
from pathlib import Path

import bpy

COLORS = {
    "terrain": (0.25, 0.25, 0.20),
    "road": (0.13, 0.14, 0.15),
    "path": (0.51, 0.46, 0.38),
    "sidewalk": (0.47, 0.47, 0.44),
    "building": (0.62, 0.50, 0.39),
    "green": (0.24, 0.42, 0.18),
    "parking": (0.24, 0.25, 0.26),
    "rail": (0.39, 0.31, 0.25),
    "tram": (0.46, 0.44, 0.39),
}


def export_tile(source, target):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.ops.wm.obj_import(filepath=str(source), forward_axis='NEGATIVE_Y', up_axis='Z',
                          use_split_objects=False, use_split_groups=True)
    objects = list(bpy.context.selected_objects)
    if not objects or any(obj.type != 'MESH' for obj in objects):
        raise RuntimeError(f"No meshes in {source}")
    for obj in objects:
        label = obj.name.split("_", 1)[0].split(".", 1)[0]
        color = COLORS.get(label, (0.5, 0.5, 0.5))
        material = bpy.data.materials.get(label) or bpy.data.materials.new(label)
        material.diffuse_color = (*color, 1)
        obj.data.materials.clear()
        obj.data.materials.append(material)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.stem + ".tmp.fbx")
    try:
        bpy.ops.export_scene.fbx(filepath=str(temporary), use_selection=True,
                                 axis_forward='-Y', axis_up='Z',
                                 apply_unit_scale=True, add_leaf_bones=False,
                                 bake_anim=False, mesh_smooth_type='FACE')
        if not temporary.is_file() or temporary.stat().st_size == 0:
            raise RuntimeError(f"FBX export failed: {target}")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    manifest, output = (Path(arg).resolve() for arg in sys.argv[sys.argv.index("--") + 1:])
    exporter = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]
    version = "_".join(map(str, bpy.app.version))
    data = json.loads(manifest.read_text(encoding="utf-8"))
    files = []
    for tile in data["tiles"]:
        source = manifest.parent / tile["mesh"]
        if hashlib.sha256(source.read_bytes()).hexdigest() != tile["sha256"]:
            raise RuntimeError(f"Tile checksum mismatch: {source}")
        basename = ("tile_" + source.stem.replace("-", "m")
                    + "_" + exporter + "_" + version + ".fbx")
        target = output / basename
        if not target.is_file() or target.stat().st_size == 0:
            export_tile(source, target)
        files.append({"file": basename, "origin_m": tile["origin_m"]})
    temporary = output / "fbx_manifest.json.tmp"
    temporary.write_text(json.dumps({"tiles": files, "fixture": data["fixture"]}), encoding="utf-8")
    temporary.replace(output / "fbx_manifest.json")
    print(f"Kispest: {len(files)} FBX csempe kész.")


if __name__ == "__main__":
    main()
