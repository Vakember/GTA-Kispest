import unittest

from kispest_map.layout import layout, route_loop


class LayoutTest(unittest.TestCase):
    def setUp(self):
        self.nodes = {"a": [0, 0, 0], "b": [80, 0, 0], "c": [80, 80, 2],
                      "d": [0, 80, 2], "e": [0, -40, 0]}
        self.drive = [("a", "b"), ("b", "c"), ("c", "d"), ("d", "a"), ("a", "e")]

    def test_only_legal_directed_edges_meet_at_loop_seam(self):
        drive = [("drive", a, b) for a, b in self.drive]
        walks = [("walk", "a", "e"), ("walk", "e", "a")]
        result = layout({"nodes": self.nodes, "edges": drive + walks})
        route = result["routes"][0]["points"]
        node_names = {tuple(value): key for key, value in self.nodes.items()}
        for a, b in zip(route, route[1:] + route[:1]):
            self.assertIn((node_names[tuple(a)], node_names[tuple(b)]), self.drive)
        self.assertTrue(result["routes"][1]["walk"])
        self.assertEqual(len(result["player"]), 3)

    def test_one_way_dead_end_does_not_invent_return_path(self):
        self.assertEqual(route_loop([("a", "b"), ("b", "c")], self.nodes, 7, False), [])
        with self.assertRaisesRegex(ValueError, "vezethető"):
            layout({"nodes": self.nodes, "edges": []})
