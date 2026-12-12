"""Clip, validate and compile a snapshot to projected, content-addressed tiles."""
import csv
import hashlib
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from pyproj import Transformer
from shapely import normalize
from shapely.geometry import LineString, Point, box, mapping, shape
from shapely.ops import transform, unary_union

from .mesh import Mesh, building_height, polygons, road_width
from .osm import WALK, district_relation, features, project_elements, relation_geometry

ORIGIN = (19.145, 47.451)
ATTRIBUTION = "© OpenStreetMap contributors | https://www.openstreetmap.org/copyright"
PROJECTOR = Transformer.from_crs(4326, 32634, always_xy=True)
ORIGIN_E, ORIGIN_N = PROJECTOR.transform(*ORIGIN)
LINE_WIDTH = {"road", "path", "sidewalk", "rail", "tram"}
OFFSETS = {"green": 0.02, "parking": 0.035, "road": 0.05, "path": 0.07,
           "sidewalk": 0.07, "rail": 0.085, "tram": 0.09, "building": 0.0}


def project(lon, lat):
    east, north = PROJECTOR.transform(lon, lat)
    if not math.isfinite(east) or not math.isfinite(north):
        raise ValueError("Érvénytelen vetületi koordináta")
    return east - ORIGIN_E, north - ORIGIN_N


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode()


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def write(path, payload):
    if path.exists() and path.read_bytes() == payload:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = handle.name
        try:
            handle.write(payload)
            handle.close()
            os.replace(temp, path)
        finally:
            Path(temp).unlink(missing_ok=True)


class Terrain:
    def __init__(self, path=None):
        self.samples = {}
        if path is None:
            return
        with Path(path).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                x, y, z = (float(row[key]) for key in ("x_m", "y_m", "z_m"))
                if not all(map(math.isfinite, (x, y, z))) or (x, y) in self.samples:
                    raise ValueError("Duplikált vagy nem véges DEM minta")
                self.samples[x, y] = z
        self.x = sorted({x for x, _ in self.samples})
        self.y = sorted({y for _, y in self.samples})
        if min(len(self.x), len(self.y)) < 2 or len(self.samples) != len(self.x) * len(self.y):
            raise ValueError("A DEM CSV-hez teljes derékszögű rács szükséges")

    def triangles(self, area):
        if not self.samples:
            yield area
            return
        from shapely.geometry import Polygon
        if not box(self.x[0], self.y[0], self.x[-1], self.y[-1]).covers(area):
            raise ValueError("A DEM CSV nem fedi le a kiválasztott területet")
        for a, b in zip(self.x, self.x[1:]):
            for c, d in zip(self.y, self.y[1:]):
                for points in [[(a, c), (b, c), (b, d)], [(a, c), (b, d), (a, d)]]:
                    triangle = Polygon(points).intersection(area)
                    if not triangle.is_empty:
                        yield triangle

    def elevation(self, x, y):
        if not self.samples:
            return 0.0
        from bisect import bisect_right
        i = min(max(bisect_right(self.x, x) - 1, 0), len(self.x) - 2)
        j = min(max(bisect_right(self.y, y) - 1, 0), len(self.y) - 2)
        a, b = self.x[i:i + 2]
        c, d = self.y[j:j + 2]
        u, v = (x - a) / (b - a), (y - c) / (d - c)
        za, zb = self.samples[a, c], self.samples[b, d]
        if v <= u:
            return (1 - u) * za + (u - v) * self.samples[b, c] + v * zb
        return (1 - v) * za + (v - u) * self.samples[a, d] + u * zb


def parts(geometry, kind):
    if geometry.is_empty:
        return
    if geometry.geom_type == kind:
        yield geometry
    elif hasattr(geometry, "geoms"):
        for component in geometry.geoms:
            yield from parts(component, kind)


def navigation(indexed, coordinates, area, terrain):
    nodes, edges = {}, set()
    for key, way in sorted(indexed["way"].items()):
        tags = way.get("tags", {})
        highway = tags.get("highway")
        if highway in {"proposed", "construction", "raceway", "abandoned", "razed"}:
            continue
        if highway is None or tags.get("area") == "yes" or tags.get("access") in {"no", "private"}:
            continue
        if highway in {"traffic_signals", "crossing", "bus_stop", "stop", "give_way",
                       "turning_circle", "mini_roundabout", "street_lamp"}:
            continue
        mode = "walk" if highway in WALK else "drive"
        if tags.get("foot" if mode == "walk" else "motor_vehicle") in {"no", "private"}:
            continue
        oneway = tags.get("oneway:foot") if mode == "walk" else tags.get("oneway")
        if oneway is None and mode == "drive" and (tags.get("junction") == "roundabout"
                                                   or highway in {"motorway", "motorway_link"}):
            oneway = "yes"
        for index, (first, last) in enumerate(zip(way["nodes"], way["nodes"][1:])):
            if first not in coordinates or last not in coordinates or coordinates[first] == coordinates[last]:
                continue
            segment = LineString([coordinates[first], coordinates[last]])
            for part in parts(segment.intersection(area), "LineString"):
                ends = sorted((part.coords[0], part.coords[-1]), key=lambda p: segment.project(Point(p)))
                ids = []
                for xy, node in zip(ends, (first, last)):
                    if Point(xy).distance(Point(coordinates[node])) < 1e-6:
                        identifier = f"n{node}"
                    else:
                        identifier = f"clip:{key}:{index}:{segment.project(Point(xy)):.6f}"
                    nodes[identifier] = [round(xy[0], 4), round(xy[1], 4),
                                         round(terrain.elevation(*xy), 4)]
                    ids.append(identifier)
                if ids[0] == ids[1] or nodes[ids[0]] == nodes[ids[1]]:
                    continue
                if oneway != "-1":
                    edges.add((mode, ids[0], ids[1]))
                if oneway not in {"yes", "1", "true"}:
                    edges.add((mode, ids[1], ids[0]))
    neighbours = defaultdict(set)
    for mode, a, b in edges:
        if mode == "drive":
            neighbours[a].add(b)
            neighbours[b].add(a)
    return {"nodes": dict(sorted(nodes.items())), "edges": sorted(edges),
            "junctions": sorted(node for node, linked in neighbours.items() if len(linked) >= 3)}


def grid(geometry, size):
    left, bottom, right, top = geometry.bounds
    for i in range(math.floor(left / size), math.ceil(right / size) + (left == right)):
        for j in range(math.floor(bottom / size), math.ceil(top / size) + (bottom == top)):
            yield i, j


def feature_info(identifier, kind, tags, geometry):
    info = {"id": identifier, "kind": kind, "tags": tags, "geometry": mapping(normalize(geometry))}
    if kind == "building":
        info["height_m"], info["height_source"] = building_height(tags)
    if kind in LINE_WIDTH:
        info["width_m"], info["width_source"] = road_width(kind, tags)
    return info


def build(snapshot, output, *, official=None, official_source=None, scope=None,
          elevation=None, elevation_source=None, tile_size=256, fixture=False):
    if tile_size < 32 or tile_size > 1024:
        raise ValueError("A csempeméret 32 és 1024 méter közé essen")
    if bool(official) != bool(official_source) or bool(elevation) != bool(elevation_source):
        raise ValueError("A hivatalos határhoz és DEM-hez forrásmegjelölés szükséges")
    document = read_json(snapshot)
    if document.get("remark"):
        raise ValueError(f"Hiányos Overpass válasz: {document['remark']}")
    indexed = project_elements(document)
    relation = district_relation(indexed)
    warnings = Counter()
    coordinates, lines, objects = features(indexed, project, warnings)
    if official:
        imported = read_json(official)
        if imported["type"] == "Feature":
            imported = imported["geometry"]
        boundary = transform(project, shape(imported))
    else:
        boundary = relation_geometry(relation, lines)
    if boundary.is_empty or not boundary.is_valid or boundary.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("Érvénytelen közigazgatási határ")
    area = boundary if scope is None else boundary.intersection(box(*scope))
    if area.is_empty or not area.area:
        raise ValueError("A minta határa nem metszi a kerületet")
    terrain = Terrain(elevation)
    output = Path(output)
    terrain_by_tile = defaultdict(list)
    for piece in terrain.triangles(area):
        for tile in grid(piece, tile_size):
            terrain_by_tile[tile].append(piece)

    tile_features = defaultdict(list)
    vector = []
    for identifier, kind, geometry, tags in objects:
        clipped = geometry.intersection(area)
        if clipped.is_empty:
            continue
        info = feature_info(identifier, kind, tags, clipped)
        vector.append(info)
        if kind == "building":
            footprint = geometry
        elif kind in LINE_WIDTH and geometry.geom_type != "Polygon":
            footprint = geometry.buffer(info["width_m"] / 2, cap_style="flat", join_style="bevel")
        else:
            footprint = geometry
        if kind not in OFFSETS or not footprint.area:
            continue
        footprint = footprint.intersection(area)
        if footprint.is_empty or not footprint.area:
            continue
        height = info.get("height_m", 0)
        if kind == "building":
            warnings[info["height_source"]] += 1
        surface = tags.get("surface", "unknown")
        if kind == "road" and surface == "unknown":
            warnings["missing_road_surface"] += 1
        if kind == "road" and tags.get("sidewalk") is None:
            warnings["missing_road_sidewalk_tag"] += 1
        group = kind if kind not in {"road", "path", "sidewalk"} else f"{kind}_{surface}"
        # OBJ group names contain no whitespace or path separators.
        group = "".join(c if c.isascii() and (c.isalnum() or c == "_") else "_" for c in group)
        for tile in grid(footprint, tile_size):
            tile_features[tile].append((group, footprint, OFFSETS[kind], height))

    tiles = []
    for (i, j), ground in sorted(terrain_by_tile.items()):
        x, y = i * tile_size, j * tile_size
        bounds = box(x, y, x + tile_size, y + tile_size)
        ground = [piece.intersection(bounds) for piece in ground]
        ground = [piece for piece in ground if piece.area > 1e-8]
        if not ground:
            continue
        mesh = Mesh(x, y)
        for piece in ground:
            for polygon in polygons(piece):
                mesh.surface("terrain", polygon, terrain.elevation)
        layers = defaultdict(list)
        for group, footprint, offset, height in tile_features[i, j]:
            local = footprint.intersection(bounds)
            if height:
                for polygon in polygons(local):
                    mesh.surface(group, polygon, terrain.elevation, offset, height, footprint.boundary)
            else:
                layers[group, offset].append(local)
        for (group, offset), layer in sorted(layers.items()):
            # Split draped surfaces on terrain triangle edges, and merge intersecting strips.
            combined = unary_union(layer)
            for piece in ground:
                for polygon in polygons(combined.intersection(piece)):
                    mesh.surface(group, polygon, terrain.elevation, offset)
        payload = mesh.obj().encode()
        key = digest(payload)
        obj = f"tiles/{i}_{j}-{key}.obj"
        write(output / obj, payload)
        tiles.append({"index": [i, j], "origin_m": [x, y, 0], "mesh": obj, "sha256": key})

    def artifact(name, value):
        payload = encode(value)
        filename = f"{name}-{digest(payload)}.json"
        write(output / filename, payload)
        return filename

    graph = navigation(indexed, coordinates, area, terrain)
    manifest = {
        "schema": 1, "fixture": fixture, "attribution": None if fixture else ATTRIBUTION,
        "projection": "EPSG:32634", "origin_wgs84": ORIGIN, "axis": "east,north,up",
        "source_sha256": digest(Path(snapshot).read_bytes()),
        "boundary": {"kind": "synthetic" if fixture else ("official_input" if official else "osm"),
                     "osm_relation": relation["id"], "source": official_source,
                     "sha256": digest(Path(official).read_bytes()) if official else None,
                     "district_geometry": mapping(normalize(boundary)), "area_m2": round(boundary.area)},
        "terrain": {"kind": "provided_grid" if elevation else "flat_placeholder",
                    "source": elevation_source,
                    "sha256": digest(Path(elevation).read_bytes()) if elevation else None},
        "scope": scope, "tile_size_m": tile_size, "tiles": tiles,
        "features": artifact("features", sorted(vector, key=lambda row: (row["kind"], row["id"]))),
        "navigation": artifact("navigation", graph),
        "counts": dict(sorted(Counter(row["kind"] for row in vector).items())),
        "warnings": dict(sorted(warnings.items())),
    }
    write(output / "manifest.json", encode(manifest))
    return manifest
