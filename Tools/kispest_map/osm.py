"""Load an Overpass snapshot and resolve one Kispest administrative relation."""
import re

from shapely import line_merge
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import unary_union

QUERY = """[out:json][timeout:120];
rel["boundary"="administrative"]["wikidata"="Q1781"];map_to_area->.budapest;
rel(area.budapest)["boundary"="administrative"]["admin_level"]
  [~"^(name|name:hu|official_name|alt_name)$"~"Kispest|XIX[.] kerület",i]->.district;
.district out body;
.district map_to_area->.area;
(
  way(area.area)["highway"];
  way(area.area)["railway"];
  way(area.area)["building"];
  way(area.area)[~"^(leisure|landuse|natural|amenity|shop|tourism|public_transport)$"~"."];
  nwr(area.area)[~"^(amenity|shop|tourism|public_transport|railway|natural|historic)$"~"."];
  node(area.area)["highway"];
  rel(area.area)["type"="multipolygon"][~"^(building|leisure|landuse|natural|amenity|shop|tourism)$"~"."];
)->.objects;
.objects out body;
(.objects; .district;)->.all;
.all >>;
out skel qt;
"""

ROAD_EXCLUDE = {"proposed", "construction", "raceway", "abandoned", "razed"}
WALK = {"footway", "pedestrian", "steps", "path", "corridor", "cycleway", "bridleway"}
RAIL = {"rail", "light_rail", "tram", "subway", "narrow_gauge"}
GREEN = {"wood", "tree_row", "forest", "grass", "scrub", "meadow", "recreation_ground",
         "park", "garden", "village_green", "grassland", "orchard", "tree"}
POI_KEYS = ("amenity", "shop", "tourism", "public_transport", "historic", "office",
            "healthcare", "leisure")
DISTRICT_NAME = re.compile(r"Kispest|XIX\. kerület", re.I)


def project_elements(payload):
    indexed = {kind: {} for kind in ("node", "way", "relation")}
    for element in payload["elements"]:
        table = indexed.get(element.get("type"))
        if table is None:
            continue
        key = element["id"]
        # Overpass can emit the same object later in skeleton form.
        if key not in table or "tags" in element:
            table[key] = element
    return indexed


def district_relation(indexed):
    matches = [
        item for item in indexed["relation"].values()
        if item.get("tags", {}).get("boundary") == "administrative"
        and item["tags"].get("admin_level")
        and any(DISTRICT_NAME.search(item["tags"].get(key, "")) for key in
                ("name", "name:hu", "official_name", "alt_name"))
    ]
    if len(matches) != 1:
        raise ValueError(f"Pontosan egy Kispest-határ szükséges. Találatok: {[r['id'] for r in matches]}")
    return matches[0]


def rings(lines):
    if not lines:
        return []
    merged = line_merge(MultiLineString(lines))
    parts = [merged] if merged.geom_type == "LineString" else list(merged.geoms)
    if any(not part.is_ring for part in parts):
        raise ValueError("Nyitott vagy önmetsző multipolygon-gyűrű")
    return [Polygon(part) for part in parts]


def relation_geometry(element, ways):
    groups = {"outer": [], "inner": []}
    for member in element["members"]:
        role = member.get("role") or "outer"
        if role not in groups:
            continue
        if member["type"] != "way":
            if member["type"] == "relation":
                raise ValueError("Beágyazott határ- vagy multipolygon-gyűrű")
            continue
        line = ways.get(member["ref"])
        if line is None:
            raise ValueError("Hiányzó gyűrűszakasz")
        groups[role].append(line)
    shell, holes = rings(groups["outer"]), rings(groups["inner"])
    if not shell or any(not any(out.contains(hole) for out in shell) for hole in holes):
        raise ValueError("Hiányzó külső gyűrű vagy gazdátlan lyuk")
    assigned = {i: [] for i in range(len(shell))}
    for hole in holes:
        index = min((i for i, out in enumerate(shell) if out.contains(hole)),
                    key=lambda i: shell[i].area)
        assigned[index].append(hole.exterior.coords)
    polygons = [Polygon(out.exterior.coords, assigned[i]) for i, out in enumerate(shell)]
    if not all(polygon.is_valid for polygon in polygons):
        raise ValueError("Érvénytelen multipolygon")
    return unary_union(polygons)


def categories(tags):
    highway = tags.get("highway")
    if highway and highway not in ROAD_EXCLUDE:
        if highway in WALK:
            yield "sidewalk" if tags.get("footway") == "sidewalk" else "path"
        elif highway in {"traffic_signals", "crossing", "bus_stop", "stop", "give_way",
                         "turning_circle", "mini_roundabout", "street_lamp"}:
            yield "transport"
        else:
            yield "road"
    rail = tags.get("railway")
    if rail in RAIL:
        yield "tram" if rail == "tram" else "rail"
    elif rail:
        yield "transport"
    if tags.get("public_transport") or tags.get("barrier") or tags.get("amenity") == "bus_station":
        yield "transport"
    if tags.get("building") not in (None, "no"):
        yield "building"
    if any(tags.get(key) in GREEN for key in ("natural", "landuse", "leisure")):
        yield "green"
    if tags.get("amenity") in {"parking", "parking_entrance", "parking_space"}:
        yield "parking"
    if any(tags.get(key) for key in POI_KEYS) or tags.get("wikidata"):
        yield "poi"


def features(indexed, project, warnings):
    coordinates = {}
    for key, node in sorted(indexed["node"].items()):
        lon, lat = float(node["lon"]), float(node["lat"])
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(f"Érvénytelen WGS84 pont: {key}")
        coordinates[key] = project(lon, lat)
    lines = {}
    for key, way in sorted(indexed["way"].items()):
        points = way.get("nodes", [])
        if len(points) < 2 or any(node not in coordinates for node in points):
            warnings["missing_way_nodes"] += 1
            continue
        line = LineString([coordinates[node] for node in points])
        if line.length > 0:
            lines[key] = line
        else:
            warnings["zero_length_way"] += 1
    result = []
    relation_categories = {}
    for key, relation in sorted(indexed["relation"].items()):
        tags = relation.get("tags", {})
        kinds = set(categories(tags))
        if not kinds or tags.get("type") != "multipolygon":
            continue
        try:
            geometry = relation_geometry(relation, lines)
        except ValueError:
            warnings["invalid_feature_relation"] += 1
            continue
        for member in relation["members"]:
            if member["type"] == "way":
                relation_categories.setdefault(member["ref"], set()).update(kinds)
        for kind in sorted(kinds):
            result.append((f"r{key}", kind, geometry, tags))
    for key, way in sorted(indexed["way"].items()):
        if key not in lines:
            continue
        tags = way.get("tags", {})
        line = lines[key]
        for kind in sorted(set(categories(tags)) - relation_categories.get(key, set())):
            geometry = line
            if kind in {"building", "green", "parking", "poi"} and line.is_ring and tags.get("area") != "no":
                geometry = Polygon(line)
            if kind == "building" and geometry.geom_type != "Polygon":
                warnings["invalid_building_outline"] += 1
                continue
            result.append((f"w{key}", kind, geometry, tags))
    for key, node in sorted(indexed["node"].items()):
        tags = node.get("tags", {})
        for kind in sorted(set(categories(tags)) - {"road", "path", "sidewalk", "building", "rail", "tram"}):
            result.append((f"n{key}", kind, Point(coordinates[key]), tags))
    return coordinates, lines, result

