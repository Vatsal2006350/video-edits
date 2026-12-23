#!/usr/bin/env python3
"""Turn an Overpass dump (coastline + roads + water + places, `out geom`) plus Natural Earth land into one compact
vector map file for bin/flight-map.py's zoom mode.

    uvx --with shapely python bin/osm-map-prep.py <overpass.json> <ne_land.geojson> <out.json>
        --detail S,W,N,E   bbox where OSM coastline replaces Natural Earth (city detail)
        --window W,S,E,N   whole map window (Natural Earth is clipped to it)

Land inside the detail box = faces of (box edge + OSM coastline) on the LAND side: OSM coastline ways keep land on
their left, so points just left/right of every coastline segment vote land/sea for the face they fall in. Closed
coastline rings (islands, the Palm) become land directly. Water polygons (creek, lakes) are carved out. Roads keep
their class; geometry is lightly simplified. Data: (c) OpenStreetMap contributors, ODbL; Natural Earth (public domain).
"""
import argparse, json, math
from shapely.geometry import LineString, Polygon, MultiPolygon, Point, box, shape, mapping
from shapely.ops import unary_union, polygonize, linemerge
from shapely.strtree import STRtree

ap = argparse.ArgumentParser()
ap.add_argument("overpass"); ap.add_argument("ne"); ap.add_argument("out")
ap.add_argument("--detail", required=True); ap.add_argument("--window", required=True)
a = ap.parse_args()
s, w, n, e = map(float, a.detail.split(","))
W0, S0, E0, N0 = map(float, a.window.split(","))
detail = box(w, s, e, n)
window = box(W0, S0, E0, N0)
els = json.load(open(a.overpass))["elements"]

coast, roads, water, places = [], [], [], []
for el in els:
    t = el.get("tags", {})
    if el["type"] == "way" and "geometry" in el:
        pts = [(p["lon"], p["lat"]) for p in el["geometry"]]
        if len(pts) < 2:
            continue
        if t.get("natural") == "coastline":
            coast.append(pts)
        elif t.get("natural") == "water" and len(pts) >= 4 and pts[0] == pts[-1]:
            water.append(Polygon(pts))
        elif t.get("highway"):
            roads.append({"c": t["highway"].replace("_link", ""), "link": t["highway"].endswith("_link"), "p": pts})
    elif el["type"] == "relation" and t.get("natural") == "water":
        outers = [[(p["lon"], p["lat"]) for p in m["geometry"]] for m in el.get("members", []) if m.get("role") == "outer" and "geometry" in m]
        merged = linemerge([LineString(o) for o in outers if len(o) >= 2])
        for poly in polygonize(merged):
            water.append(poly)
    elif el["type"] == "node" and t.get("place"):
        nm = t.get("name:en") or t.get("name")
        if nm and nm.isascii():
            places.append({"name": nm, "lonlat": [el["lon"], el["lat"]], "type": t["place"]})

# land in the detail box from OSM coastline
lines = [LineString(c) for c in coast]
votes_land, votes_sea = [], []
for c in coast:
    for (x0, y0), (x1, y1) in zip(c, c[1:]):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L < 2e-5:
            continue
        mx, my, ox, oy = (x0 + x1) / 2, (y0 + y1) / 2, -dy / L * 4e-5, dx / L * 4e-5
        votes_land.append(Point(mx + ox, my + oy)); votes_sea.append(Point(mx - ox, my - oy))
faces = list(polygonize(unary_union(lines + [detail.boundary]).intersection(detail.buffer(1e-9))))
tl, ts = STRtree(votes_land), STRtree(votes_sea)
ne = unary_union([shape(f["geometry"]) for f in json.load(open(a.ne))["features"]]).intersection(window)
osm_land = []
for f in faces:
    if not f.is_valid or f.area <= 0:
        continue
    nl = sum(1 for i in tl.query(f) if f.contains(votes_land[i]))
    ns = sum(1 for i in ts.query(f) if f.contains(votes_sea[i]))
    if nl > ns or (nl == ns == 0 and ne.contains(f.representative_point())):
        osm_land.append(f)
osm_land = unary_union(osm_land)
if water:
    osm_land = osm_land.difference(unary_union([p.buffer(0) for p in water if p.is_valid or p.buffer(0).is_valid]).intersection(detail))
land = unary_union([ne.difference(detail), osm_land.intersection(detail)]).simplify(1.5e-5)
polys = list(land.geoms) if isinstance(land, MultiPolygon) else [land]
out = {"land": [[list(p.exterior.coords)] + [list(r.coords) for r in p.interiors] for p in polys if p.area > 1e-8],
       "roads": [{"c": r["c"], "link": r["link"], "p": [list(q) for q in LineString(r["p"]).simplify(1e-5).coords]} for r in roads],
       "places": places, "detail": [w, s, e, n], "window": [W0, S0, E0, N0],
       "credit": "\u00a9 OpenStreetMap contributors \u00b7 Natural Earth \u00b7 Copernicus DEM"}
json.dump(out, open(a.out, "w"))
print(f"land polys {len(out['land'])}, roads {len(out['roads'])}, places {len(places)}, faces {len(faces)}")
