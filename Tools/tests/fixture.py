"""Small hand-authored synthetic dataset near the projection origin."""
import json
from pathlib import Path


def snapshot():
    elements = []
    points = {}
    next_id = 1

    def node(x, y):
        nonlocal next_id
        if (x, y) not in points:
            points[x, y] = next_id
            elements.append(dict(type="node", id=next_id, lon=19.145 + x / 75000,
                                 lat=47.451 + y / 111000))
            next_id += 1
        return points[x, y]

    def way(identifier, coords, **tags):
        elements.append(dict(type="way", id=identifier, nodes=[node(*point) for point in coords],
                             tags=tags))

    way(100, [(-140, -140), (140, -140), (140, 140)])
    way(101, [(-140, -140), (-140, 140), (140, 140)])
    way(110, [(-110, 0), (0, 0), (110, 0)], highway="residential", surface="asphalt", oneway="yes")
    way(111, [(0, -110), (0, 0), (0, 110)], highway="residential", lanes="2")
    way(112, [(-90, -15), (90, -15)], highway="footway", footway="sidewalk")
    way(113, [(-120, 95), (120, 95)], railway="tram")
    way(114, [(30, 30), (80, 30), (80, 75), (30, 75), (30, 30)], building="apartments",
        **{"building:levels": "4"})
    way(115, [(50, 45), (65, 45), (65, 60), (50, 60), (50, 45)])
    way(116, [(-85, 30), (-40, 30), (-40, 76), (-85, 30)], leisure="park")
    way(117, [(-125, -125), (-35, -125), (-35, -85), (-125, -125)], amenity="parking")
    way(118, [(-130, -110), (-130, 110)], railway="rail")
    way(119, [(-110, 0), (-110, 110), (0, 110), (110, 110), (110, 0),
              (110, -110), (0, -110), (-110, -110), (-110, 0)],
        highway="residential", surface="asphalt", oneway="yes")
    poi = {"type": "node", "id": 900, "lon": 19.1456, "lat": 47.4514,
           "tags": {"shop": "bakery", "name": "Mintapékség"}}
    elements.append(poi)
    elements.append(dict(type="relation", id=1000,
                         tags={"boundary": "administrative", "admin_level": "9", "name": "Kispest"},
                         members=[dict(type="way", ref=i, role="outer") for i in (100, 101)]))
    elements.append(dict(type="relation", id=1001, tags={"type": "multipolygon",
                         "building": "apartments", "building:levels": "4"},
                         members=[dict(type="way", ref=114, role="outer"),
                                  dict(type="way", ref=115, role="inner")]))
    return {"kispest_fixture": True, "elements": elements}


if __name__ == "__main__":
    import sys
    path = Path(sys.argv[1])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot()), encoding="utf-8")
