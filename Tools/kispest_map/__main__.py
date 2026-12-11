import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from .osm import QUERY, district_relation, project_elements
from .pipeline import build, read_json, write


def main():
    parser = argparse.ArgumentParser(description="Kispest térképfeldolgozás")
    commands = parser.add_subparsers(dest="command", required=True)
    download = commands.add_parser("download")
    download.add_argument("--out", type=Path, required=True)
    download.add_argument("--endpoint", default="https://overpass-api.de/api/interpreter")
    download.add_argument("--contact", required=True, help="Elérhetőség az Overpass User-Agent fejlécében")
    route_layout = commands.add_parser("layout")
    route_layout.add_argument("--manifest", type=Path, required=True)
    route_layout.add_argument("--out", type=Path, required=True)
    compile_map = commands.add_parser("build")
    compile_map.add_argument("--snapshot", type=Path, required=True)
    compile_map.add_argument("--out", type=Path, required=True)
    compile_map.add_argument("--official", type=Path)
    compile_map.add_argument("--official-source")
    compile_map.add_argument("--elevation", type=Path)
    compile_map.add_argument("--elevation-source")
    compile_map.add_argument("--scope", help="Wekerletelep mintaterület vagy helyi méter bbox: xmin,ymin,xmax,ymax")
    compile_map.add_argument("--tile-size", type=int, default=256)
    compile_map.add_argument("--fixture", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "download":
            request = urllib.request.Request(
                args.endpoint, data=urllib.parse.urlencode({"data": QUERY}).encode(),
                headers={"User-Agent": f"KispestPrototype/0.1 ({args.contact})"})
            with urllib.request.urlopen(request, timeout=180) as response:
                payload = response.read()
            snapshot = json.loads(payload)
            if snapshot.get("remark"):
                raise ValueError(snapshot["remark"])
            relation = district_relation(project_elements(snapshot))
            write(args.out, payload)
            print(f"OSM Kispest reláció: {relation['id']} | {args.out}")
            return
        if args.command == "layout":
            from .layout import from_path
            from_path(args.manifest, args.out)
            print(f"Pályakezdőpontok és útvonalak | {args.out}")
            return
        scope = None
        if args.scope:
            from math import isfinite
            from .pipeline import project
            if args.scope == "wekerle":
                a = project(19.1215, 47.4480)
                b = project(19.1325, 47.4550)
                scope = (*a, *b)
            else:
                scope = tuple(map(float, args.scope.split(",")))
            if (len(scope) != 4 or not all(map(isfinite, scope))
                    or not (scope[0] < scope[2] and scope[1] < scope[3])):
                raise ValueError("Érvénytelen mintaterület")
        manifest = build(args.snapshot, args.out, official=args.official,
                         official_source=args.official_source, scope=scope,
                         elevation=args.elevation, elevation_source=args.elevation_source,
                         tile_size=args.tile_size,
                         fixture=args.fixture or read_json(args.snapshot).get("kispest_fixture") is True)
        print(f"{len(manifest['tiles'])} csempe | {manifest['counts']} | {args.out / 'manifest.json'}")
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Térképhiba: {error}")


if __name__ == "__main__":
    main()
