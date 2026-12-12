"""One-off preprocessing: OSM GeoJSON (untrusted) -> compact data/assets.json + data/lines.json.

Run from the repo root with an isolated interpreter:
    .venv/bin/python -I build_data.py path/to/infra.geojson

Map data (c) OpenStreetMap contributors, ODbL.
The GeoJSON has no OSM ids; closed ways appear twice (LineString + MultiPolygon),
so area-type assets ignore LineString geometry and are then de-duplicated by proximity.
Dependencies are INFERRED (nearest provider within a radius), not real network wiring.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # our own code dir (needed under -I)
import numpy as np  # noqa: E402
import config as C  # noqa: E402

TYPE_CODES = {
    "sub_transmission": "TS", "sub_primary": "PS", "sub_distribution": "DS", "power_plant": "GN",
    "mobile_mast": "MM", "exchange": "EX", "data_centre": "DC", "water_pumping": "WP", "wastewater": "WW",
    "water_works": "WT", "water_storage": "WS", "hospital": "HO", "fire_station": "FS", "police": "PO",
    "rail_station": "RS", "payments": "PY",
}
DEDUPE_M = {"hospital": 200, "power_plant": 300, "rail_station": 150, "water_works": 150, "wastewater": 200}
SKIP_SUBSTATION = {"transition", "traction", "industrial", "generation", "converter"}


def parse_kv(v):
    if not v:
        return 0
    vals = []
    for part in str(v).split(";"):
        try:
            vals.append(int(float(part.strip())))
        except ValueError:
            pass
    return max(vals) if vals else 0


def parse_mw(v):
    if not v:
        return 0.0
    m = re.match(r"\s*([\d.]+)\s*([kKmMgG]?)[wW]", str(v))
    if not m:
        return 0.0
    x = float(m.group(1))
    unit = m.group(2).lower()
    return x / 1000 if unit == "k" else x * 1000 if unit == "g" else x if unit == "m" else x / 1e6


def centroid(geom):
    t = geom["type"]
    c = geom["coordinates"]
    if t == "Point":
        return c[1], c[0]
    if t == "MultiPolygon":
        ring = c[0][0]
    elif t == "Polygon":
        ring = c[0]
    else:
        ring = c
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return sum(ys) / len(ys), sum(xs) / len(xs)


def classify(p):
    power = p.get("power")
    mm = p.get("man_made")
    if power == "substation":
        sub = (p.get("substation") or "").lower()
        if sub in SKIP_SUBSTATION:
            return None, 0
        kv = parse_kv(p.get("voltage"))
        if kv >= 132000:
            return "sub_transmission", kv
        if sub == "transmission":
            return "sub_transmission", kv
        if kv >= 20000 or sub == "distribution":
            return "sub_primary", kv
        return "sub_distribution", kv
    if power == "plant":
        if parse_mw(p.get("plant:output:electricity")) >= 1:
            return "power_plant", 0
        return None, 0
    if power == "generator":
        if p.get("generator:source") != "solar" and parse_mw(p.get("generator:output:electricity")) >= 1:
            return "power_plant", 0
        return None, 0
    if power:  # poles, towers, switches, lines handled separately
        return None, 0
    if p.get("telecom") == "exchange":
        return "exchange", 0
    if p.get("telecom") == "data_center" or p.get("building") == "data_center":
        return "data_centre", 0
    if mm in ("mast", "tower"):
        comm = p.get("tower:type") == "communication" or any(k.startswith("communication") for k in p)
        return ("mobile_mast", 0) if comm else (None, 0)
    if mm == "pumping_station":
        return "water_pumping", 0
    if mm == "wastewater_plant":
        return "wastewater", 0
    if mm == "water_works":
        return "water_works", 0
    if mm in ("reservoir_covered", "water_tower"):
        return "water_storage", 0
    if p.get("amenity") == "hospital" or p.get("healthcare") == "hospital":
        return "hospital", 0
    if p.get("amenity") == "fire_station":
        return "fire_station", 0
    if p.get("amenity") == "police":
        return "police", 0
    if p.get("railway") == "station":
        net = p.get("network", "")
        if net and "National Rail" not in net:
            return None, 0  # heritage / miniature railways
        return "rail_station", 0
    return None, 0


def hav_km(lat1, lon1, lat2, lon2):
    """Vectorised haversine; lat2/lon2 may be arrays."""
    r = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dl = np.radians(lon2) - np.radians(lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def nearest_area(lat, lon):
    best, bd = None, 1e9
    for name, (alat, alon) in C.AREAS.items():
        d = (lat - alat) ** 2 + ((lon - alon) * math.cos(math.radians(lat))) ** 2
        if d < bd:
            best, bd = name, d
    return best


def build(src):
    with open(src, encoding="utf-8") as fh:
        feats = json.load(fh)["features"]

    raw = []
    lines = []
    for f in feats:
        p = f.get("properties") or {}
        g = f.get("geometry") or {}
        if p.get("power") in ("line", "minor_line") and g.get("type") == "LineString":
            kv = parse_kv(p.get("voltage"))
            path = [[round(x, 5), round(y, 5)] for x, y in g["coordinates"]]
            lines.append({"kv": kv, "path": path})
            continue
        if g.get("type") == "LineString":
            continue  # closed-way duplicate of a MultiPolygon
        t, kv = classify(p)
        if not t:
            continue
        lat, lon = centroid(g)
        raw.append({"t": t, "lat": round(lat, 6), "lon": round(lon, 6), "kv": kv})

    # proximity de-dupe per type
    assets = []
    by_type = {}
    for a in raw:
        by_type.setdefault(a["t"], []).append(a)
    for t, items in by_type.items():
        thr = DEDUPE_M.get(t, 40) / 1000
        kept = []
        for a in sorted(items, key=lambda x: -x["kv"]):
            if kept:
                d = hav_km(a["lat"], a["lon"], np.array([k["lat"] for k in kept]), np.array([k["lon"] for k in kept]))
                if d.min() < thr:
                    continue
            kept.append(a)
        assets.extend(kept)

    # synthetic payment clusters
    for town in C.PAYMENT_CLUSTER_TOWNS:
        lat, lon = C.AREAS[town]
        assets.append({"t": "payments", "lat": lat, "lon": lon, "kv": 0, "synthetic": True})

    # ids + areas
    order = list(C.ASSET_TYPES)
    assets.sort(key=lambda a: (order.index(a["t"]), a["lat"], a["lon"]))
    counters = {}
    for a in assets:
        counters[a["t"]] = counters.get(a["t"], 0) + 1
        a["id"] = f"{TYPE_CODES[a['t']]}{counters[a['t']]:04d}"
        a["area"] = nearest_area(a["lat"], a["lon"])

    # INFERRED dependencies: nearest (+ second nearest) provider per input kind
    lat_by_t = {t: np.array([a["lat"] for a in assets if a["t"] == t]) for t in order}
    lon_by_t = {t: np.array([a["lon"] for a in assets if a["t"] == t]) for t in order}
    id_by_t = {t: [a["id"] for a in assets if a["t"] == t] for t in order}
    for a in assets:
        a["deps"], a["alt"] = {}, {}
        for kind, (ptypes, radius) in C.DEPENDENCY_RULES[a["t"]].items():
            lats = np.concatenate([lat_by_t[t] for t in ptypes])
            lons = np.concatenate([lon_by_t[t] for t in ptypes])
            ids = sum((id_by_t[t] for t in ptypes), [])
            if not ids:
                continue
            d = hav_km(a["lat"], a["lon"], lats, lons)
            idx = np.argsort(d)
            idx = [i for i in idx if ids[i] != a["id"]]
            if not idx:
                continue
            a["deps"][kind] = [ids[idx[0]]]
            a.setdefault("dist", {})[kind] = round(float(d[idx[0]]), 2)
            if len(idx) > 1 and d[idx[1]] <= max(radius, d[idx[0]]) * 1.5:
                a["alt"][kind] = ids[idx[1]]

    meta = {
        "source": "OpenStreetMap extract, Greater Manchester (c) OpenStreetMap contributors, ODbL",
        "note": C.DISCLAIMER,
        "counts": {t: counters.get(t, 0) for t in order},
        "lines": len(lines),
    }
    return {"meta": meta, "assets": assets}, lines


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "downloads", "osm-gm", "infra.geojson")
    data, lines = build(src)
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    with open(os.path.join(HERE, "data", "assets.json"), "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    with open(os.path.join(HERE, "data", "lines.json"), "w") as fh:
        json.dump(lines, fh, separators=(",", ":"))
    print(json.dumps(data["meta"], indent=1))


if __name__ == "__main__":
    main()
