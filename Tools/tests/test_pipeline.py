import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from shapely.geometry import Polygon, shape

from fixture import snapshot
from kispest_map.mesh import Mesh, building_height
from kispest_map.pipeline import Terrain, build, digest, project, read_json


class PipelineTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source.json"
        self.output = self.root / "tiles"
        self.payload = snapshot()
        self.save()

    def save(self):
        self.source.write_text(json.dumps(self.payload), encoding="utf-8")

    def build(self, **kwargs):
        return build(self.source, self.output, fixture=True, **kwargs)

    def test_deterministic_tiles_and_incremental_update(self):
        first = self.build()
        times = {item["mesh"]: (self.output / item["mesh"]).stat().st_mtime_ns for item in first["tiles"]}
        self.assertEqual(self.build(), first)
        self.assertEqual(first["boundary"]["kind"], "synthetic")
        self.assertEqual(first["terrain"]["kind"], "flat_placeholder")
        self.assertGreaterEqual(len(first["tiles"]), 4)
        for item in first["tiles"]:
            payload = (self.output / item["mesh"]).read_bytes()
            self.assertEqual(digest(payload), item["sha256"])
            self.assertIn(b"g terrain", payload)
        way = next(item for item in self.payload["elements"] if item["type"] == "relation" and item["id"] == 1001)
        way["tags"]["height"] = "14"
        self.save()
        names = {item["mesh"] for item in self.build()["tiles"]}
        self.assertTrue(names.difference(times))
        self.assertTrue(names.intersection(times))
        for mesh in names.intersection(times):
            self.assertEqual(times[mesh], (self.output / mesh).stat().st_mtime_ns)

    def test_vectors_preserve_provenance_and_courtyard(self):
        result = self.build()
        features = read_json(self.output / result["features"])
        building, = [item for item in features if item["kind"] == "building"]
        self.assertEqual(building["id"], "r1001")
        self.assertEqual(len(shape(building["geometry"]).interiors), 1)
        self.assertEqual((building["height_m"], building["height_source"]), (12, "estimate_from_levels"))
        self.assertEqual(result["counts"]["tram"], 1)
        self.assertEqual(result["counts"]["rail"], 1)
        self.assertEqual(result["counts"]["sidewalk"], 1)
        self.assertEqual(result["warnings"]["missing_road_surface"], 1)
        self.assertEqual(building_height({"building": "house", "height": "20 ft"}), (6.096, "osm_tag"))

    def test_graph_direction_topology_and_clipping(self):
        result = self.build(scope=(-70, -75, 70, 75))
        graph = read_json(self.output / result["navigation"])
        nodes = graph["nodes"]
        self.assertEqual(len(graph["junctions"]), 1)
        edges = graph["edges"]
        horizontal = [(a, b) for mode, a, b in edges if mode == "drive"
                      and abs(nodes[a][1] - nodes[b][1]) < 3]
        self.assertEqual(len(horizontal), 2)
        self.assertTrue(all(nodes[a][0] < nodes[b][0] for a, b in horizontal))
        self.assertTrue(all(-70.001 <= point[0] <= 70.001 and -75.001 <= point[1] <= 75.001
                            for point in nodes.values()))

    def test_missing_district_members_fail_before_publication(self):
        self.payload["elements"] = [item for item in self.payload["elements"] if item["id"] != 100]
        self.save()
        with self.assertRaisesRegex(ValueError, "gyűrűszakasz"):
            self.build()
        self.assertFalse((self.output / "manifest.json").exists())

    def test_partial_overpass_fails_before_publication(self):
        self.payload["remark"] = "runtime error: timeout"
        self.save()
        with self.assertRaisesRegex(ValueError, "timeout"):
            self.build()

    def test_projection_and_elevation(self):
        self.assertEqual(project(19.145, 47.451), (0, 0))
        file = self.root / "dem.csv"
        file.write_text("x_m,y_m,z_m\n-200,-200,0\n200,-200,20\n-200,200,30\n200,200,60\n")
        terrain = Terrain(file)
        self.assertAlmostEqual(terrain.elevation(0, 0), 30)
        result = self.build(elevation=file, elevation_source="Szintetikus tesztrács")
        self.assertEqual(result["terrain"]["kind"], "provided_grid")
        graph = read_json(self.output / result["navigation"])
        self.assertTrue(all(node[2] > 0 for node in graph["nodes"].values()))

    def test_polygon_mesh_respects_courtyard(self):
        outer = [(0, 0), (5, 0), (5, 5), (0, 5)]
        hole = [(1, 1), (2, 1), (2, 2), (1, 2)]
        mesh = Mesh(0, 0)
        mesh.surface("building", Polygon(outer, [hole]), lambda x, y: 0, thickness=3)
        coords = list(mesh.vertices)
        roof = [Polygon([coords[i - 1][:2] for i in face]) for face in mesh.faces["building"]
                if all(coords[i - 1][2] == 3 for i in face)]
        self.assertAlmostEqual(sum(triangle.area for triangle in roof), 24)
        self.assertEqual(sum(len(face) == 4 for face in mesh.faces["building"]), 8)

    def test_official_geometry_requires_source(self):
        official = self.root / "boundary.json"
        official.write_text(json.dumps({"type": "Polygon", "coordinates": [[
            [19.144, 47.450], [19.146, 47.450], [19.146, 47.452],
            [19.144, 47.452], [19.144, 47.450]]]}))
        with self.assertRaisesRegex(ValueError, "forrásmegjelölés"):
            build(self.source, self.output, official=official)
        result = build(self.source, self.output, official=official, official_source="teszt")
        self.assertEqual(result["boundary"]["kind"], "official_input")
        self.assertEqual(result["boundary"]["source"], "teszt")
