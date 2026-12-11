"""Check that the FBX export preserves tile dimensions and local axis orientation."""
import json
import sys
from pathlib import Path

import bpy


def bounds(points):
    return [(min(axis), max(axis)) for axis in zip(*points)]


def main():
    directory = Path(sys.argv[sys.argv.index("--") + 1])
    source = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    exported = json.loads((directory / "fbx/fbx_manifest.json").read_text(encoding="utf-8"))
    for original, tile in zip(source["tiles"], exported["tiles"], strict=True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        file = directory / "fbx" / tile["file"]
        bpy.ops.import_scene.fbx(filepath=str(file.resolve()))
        mesh, = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
        text = (directory / original["mesh"]).read_text(encoding="utf-8")
        expected = [tuple(map(float, line.split()[1:])) for line in text.splitlines()
                    if line.startswith("v ")]
        actual = [mesh.matrix_world @ vertex.co for vertex in mesh.data.vertices]
        error = max(abs(a - b) for actual_axis, expected_axis in zip(bounds(actual), bounds(expected))
                    for a, b in zip(actual_axis, expected_axis))
        if error > 0.001 or not mesh.data.polygons or not mesh.data.materials:
            raise ValueError(f"FBX ellenőrzési hiba: {file} (eltérés: {error:.6f} m)")
    print(f"{len(exported['tiles'])} FBX körutazás sikeres")


if __name__ == "__main__":
    main()
