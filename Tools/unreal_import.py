"""Run via UnrealEditor-Cmd -run=pythonscript; paths arrive via environment variables."""
import json
import os
from pathlib import Path

import unreal

TAG = "KispestGenerated"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def position(xyz):
    east, north, up = xyz
    return unreal.Vector(east * 100, -north * 100, up * 100)


def label(actor, name, extra=(), spatial=True):
    actor.set_actor_label(name)
    actor.set_editor_property("tags", [TAG, *extra])
    if not spatial:
        actor.set_editor_property("is_spatially_loaded", False)
    return actor


def import_meshes(directory, entries):
    assets = unreal.EditorAssetLibrary
    result = []
    tasks = []
    for tile in entries:
        source = directory / tile["file"]
        if not source.is_file():
            raise RuntimeError(f"Hiányzó FBX: {source}")
        asset_name = "SM_" + source.stem
        path = "/Game/Generated/Tiles/" + asset_name
        result.append((path, tile))
        if assets.does_asset_exist(path):
            continue
        options = unreal.FbxImportUI()
        options.set_editor_property("automated_import_should_detect_type", False)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        options.set_editor_property("import_textures", False)
        options.set_editor_property("import_materials", True)
        options.static_mesh_import_data.set_editor_property("combine_meshes", True)
        options.static_mesh_import_data.set_editor_property("auto_generate_collision", False)
        options.static_mesh_import_data.set_editor_property("convert_scene", False)
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", str(source))
        task.set_editor_property("destination_path", "/Game/Generated/Tiles")
        task.set_editor_property("destination_name", asset_name)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        task.set_editor_property("options", options)
        tasks.append(task)
    if tasks:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    loaded = []
    for path, tile in result:
        mesh = assets.load_asset(path)
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Sikertelen FBX import: {path}")
        loaded.append((mesh, tile))
    return loaded


def main():
    directory = Path(os.environ["KISPEST_FBX_DIRECTORY"])
    bundle = read(directory / "fbx_manifest.json")
    layout = read(os.environ["KISPEST_LAYOUT"])
    map_name = os.environ.get("KISPEST_MAP", "/Game/Maps/KispestSample")
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    assets = unreal.EditorAssetLibrary
    meshes = import_meshes(directory, bundle["tiles"])
    if assets.does_asset_exist(map_name):
        if not levels.load_level(map_name):
            raise RuntimeError(f"A pálya nem nyitható meg: {map_name}")
    elif not levels.new_level(map_name):
        raise RuntimeError(f"A pálya nem hozható létre: {map_name}")
    old = [actor for actor in actors.get_all_level_actors()
           if actor.actor_has_tag(TAG)]
    created = []

    def spawn(cls, xyz, heading=0):
        actor = actors.spawn_actor_from_class(cls, position(xyz), unreal.Rotator(yaw=heading))
        if not actor:
            raise RuntimeError(f"Nem jött létre a pályaszereplő: {cls}")
        created.append(actor)
        return actor

    try:
        tags = ["KispestMap"] if bundle["fixture"] else ["KispestMap", "KispestOSM"]
        label(spawn(unreal.TargetPoint, [0, 0, 0]), "Kispest térkép", tags, spatial=False)
        label(spawn(unreal.PlayerStart, layout["player"], layout["yaw"]), "Kispest játékos kezdőpont",
              spatial=False)
        for key, tag in [("car", "KispestCarStart"), ("pickup", "KispestPickup"),
                         ("dropoff", "KispestDropoff"), ("fuel", "KispestFuel")]:
            label(spawn(unreal.TargetPoint, layout[key], layout["yaw"]), tag, [tag], spatial=False)
        for mesh, tile in meshes:
            actor = label(spawn(unreal.KispestTile, tile["origin_m"]), mesh.get_name())
            if not actor.configure_mesh(mesh) or not assets.save_loaded_asset(mesh):
                raise RuntimeError(f"A csempe ütközése nem menthető: {mesh.get_name()}")
        for index, route in enumerate(layout["routes"]):
            actor = label(spawn(unreal.KispestRoute, route["points"][0]), f"Kispest útvonal {index}",
                          spatial=False)
            actor.set_editor_property("waypoints", [position(point) for point in route["points"]])
            actor.set_editor_property("b_pedestrian", route["walk"])
    except Exception:
        if created:
            actors.destroy_actors(created)
        raise
    if old and not actors.destroy_actors(old):
        raise RuntimeError("A korábbi generált szereplők törlése sikertelen")
    if not levels.save_current_level():
        raise RuntimeError(f"Nem sikerült menteni: {map_name}")
    unreal.log(f"Kispest: {len(meshes)} csempe importálva. {map_name}")


main()
