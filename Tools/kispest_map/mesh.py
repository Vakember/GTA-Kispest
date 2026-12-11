"""Produce tile-local OBJ meshes with upward surfaces and closed building prisms."""
import math
import re
from collections import defaultdict

from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

HEIGHT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(m|ft|')?", re.I)


def meters(value):
    match = HEIGHT.fullmatch(value.strip()) if isinstance(value, str) else None
    if not match:
        return None
    number, unit = match.groups()
    height = float(number.replace(",", ".")) * (0.3048 if unit in {"ft", "'"} else 1)
    return height if math.isfinite(height) and height > 0 else None


def building_height(tags):
    height = meters(tags.get("height"))
    if height is not None:
        return height, "osm_tag"
    levels = meters(tags.get("building:levels"))
    if levels and HEIGHT.fullmatch(tags["building:levels"].strip()).group(2) is None:
        return levels * 3.0, "estimate_from_levels"
    return {"garage": 3.0, "shed": 3.0, "house": 6.0, "apartments": 12.0,
            "industrial": 8.0}.get(tags["building"], 7.0), "estimate_from_type"


def road_width(kind, tags):
    width = meters(tags.get("width"))
    if width:
        return width, "osm_tag"
    if kind == "road":
        lanes = tags.get("lanes", "")
        if lanes.isascii() and lanes.isdecimal() and 1 <= int(lanes) <= 16:
            return 3.0 * int(lanes), "estimate_from_lanes"
        return {"primary": 9.0, "secondary": 7.0, "service": 3.5,
                "tertiary": 6.0}.get(tags.get("highway"), 5.5), "estimate_from_type"
    return {"path": 1.8, "sidewalk": 1.8, "rail": 2.8, "tram": 2.3}[kind], "estimate_from_type"


def polygons(geometry):
    if isinstance(geometry, Polygon):
        if not geometry.is_empty and geometry.area > 1e-8:
            yield geometry
    elif hasattr(geometry, "geoms"):
        for part in geometry.geoms:
            yield from polygons(part)


class Mesh:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vertices = {}
        self.faces = defaultdict(list)

    def face(self, group, vertices):
        ids = []
        for x, y, z in vertices:
            point = tuple(round(value, 4) + 0.0 for value in (x - self.x, y - self.y, z))
            ids.append(self.vertices.setdefault(point, len(self.vertices) + 1))
        if len(set(ids)) == len(ids):
            self.faces[group].append(ids)

    def surface(self, group, polygon, elevation, offset=0, thickness=0, walls=None):
        polygon = orient(polygon, sign=1.0)

        def at(x, y, delta):
            return x, y, elevation(x, y) + offset + delta

        for triangle in constrained_delaunay_triangles(polygon).geoms:
            coordinates = list(orient(triangle, sign=1.0).exterior.coords)[:-1]
            self.face(group, [at(x, y, thickness) for x, y in coordinates])
            if thickness:
                self.face(group, [at(x, y, 0) for x, y in reversed(coordinates)])
        if thickness:
            for ring in [polygon.exterior, *polygon.interiors]:
                for start, end in zip(ring.coords, list(ring.coords)[1:]):
                    from shapely.geometry import Point
                    midpoint = Point((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
                    if walls is not None and walls.distance(midpoint) > 0.00001:
                        continue
                    self.face(group, [at(*start, 0), at(*end, 0),
                                      at(*end, thickness), at(*start, thickness)])

    def obj(self):
        lines = ["# Kispest | metres | X east, Y north, Z up"]
        lines.extend("v %.4f %.4f %.4f" % point for point in self.vertices)
        for group, faces in sorted(self.faces.items()):
            lines.append(f"g {group}")
            lines.extend("f " + " ".join(map(str, face)) for face in faces)
        return "\n".join(lines) + "\n"
