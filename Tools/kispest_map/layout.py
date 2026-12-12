"""Produce a small set of deterministic start points and closed directed NPC routes."""
import math
from collections import defaultdict, deque

from .pipeline import read_json, write, encode


def distance(a, b):
    return math.dist(a[:2], b[:2])


def route_loop(edges, points, minimum, allow_out_and_back):
    linked = defaultdict(list)
    for a, b in edges:
        if a != b and distance(points[a], points[b]) >= minimum:
            linked[a].append(b)
    starts = sorted(linked, key=lambda a: (distance(points[a], (0, 0)), a))
    for start in starts[:150]:
        for first in sorted(linked[start]):
            parents = {first: None, start: None}
            queue = deque([first])
            while queue and len(parents) < 400:
                last = queue.popleft()
                for node in sorted(linked[last]):
                    if node == start:
                        if last == first and not allow_out_and_back:
                            continue
                        loop = [last]
                        while parents[loop[-1]] is not None:
                            loop.append(parents[loop[-1]])
                        return [start, *reversed(loop)]
                    if node not in parents:
                        parents[node] = last
                        queue.append(node)
    return []


def layout(graph, project_origin=(0, 0)):
    points = graph["nodes"]
    routes = []
    drive = []
    for mode in ("drive", "walk"):
        edges = [(a, b) for kind, a, b in graph["edges"] if kind == mode]
        chain = route_loop(edges, points, 7.0 if mode == "drive" else 0.9, mode == "walk")
        if chain:
            routes.append({"walk": mode == "walk", "points": [points[i] for i in chain]})
        if mode == "drive":
            drive = [(a, b) for a, b in edges if distance(points[a], points[b]) >= 7.0]
    if not drive:
        raise ValueError("A területen nincs megfelelő hosszúságú vezethető él a játékos kezdőpontjához")
    # Prefer a road near the local origin and clear of the route selected for traffic.
    loop_node_set = {tuple(p) for route in routes if not route["walk"] for p in route["points"]}
    drive.sort(key=lambda edge: (all(tuple(points[node]) in loop_node_set for node in edge),
                                 sum(distance(points[node], project_origin) for node in edge), edge))
    a, b = (points[i] for i in drive[0])
    length = distance(a, b)
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length

    def spot(along, side, height):
        return [a[0] + dx * along - dy * side, a[1] + dy * along + dx * side,
                a[2] + (b[2] - a[2]) * along / length + height]

    nearby = [
        points[node] for edge in drive for node in edge
        if 28 < distance(a, points[node]) < 235
    ]
    dropoff = min(nearby, key=lambda p: (p[0], distance(a, p))) if nearby else spot(length, 0, 0)
    return {"routes": routes, "car": spot(length / 2, 0, 0.53),
            "player": spot(length / 2 - 3.8, 0, 1.05),
            "pickup": spot(length / 2, 4.5, 1.0), "fuel": spot(length / 2, -5.0, 1.0),
            "dropoff": [dropoff[0], dropoff[1], dropoff[2] + 1.0],
            "yaw": -math.degrees(math.atan2(dy, dx))}


def from_path(manifest, out):
    manifest = manifest.resolve()
    data = read_json(manifest)
    write(out, encode(layout(read_json(manifest.parent / data["navigation"]))))
