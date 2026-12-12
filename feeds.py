"""Live hazard + context feeds with cache and offline fallback.

Order of preference for every feed: live (short timeout) -> last cached response in data/cache/
-> bundled sample in data/samples/. Set KNOCKON_OFFLINE=1 to skip the network entirely (CASCADE_OFFLINE=1 also works).
No API keys. Sources: Environment Agency flood-monitoring (OGL), Open-Meteo, Elexon BMRS, postcodes.io.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os

import requests

import config as C

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(HERE, "data", "cache")
SAMPLE_DIR = os.path.join(HERE, "data", "samples")
TIMEOUT = 6
UA = {"User-Agent": "knock-on-prototype/0.1"}

EA_FLOODS = "https://environment.data.gov.uk/flood-monitoring/id/floods"
OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
ELEXON_FREQ = "https://data.elexon.co.uk/bmrs/api/v1/datasets/FREQ"
POSTCODES = "https://api.postcodes.io/postcodes/"


def offline():
    return "1" in (os.environ.get("KNOCKON_OFFLINE"), os.environ.get("CASCADE_OFFLINE"))


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _write_cache(name, payload):
    os.makedirs(CACHE_DIR, exist_ok=True)
    tmp = os.path.join(CACHE_DIR, name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)
    os.replace(tmp, os.path.join(CACHE_DIR, name))


def cached_fetch(name, live_fn, cache_dir=None, sample_dir=None):
    """Return (data, source, fetched_at). source in {'live','cache','sample','none'}."""
    cache_dir = cache_dir or CACHE_DIR
    sample_dir = sample_dir or SAMPLE_DIR
    if not offline():
        try:
            data = live_fn()
            payload = {"fetched": _now(), "data": data}
            if cache_dir == CACHE_DIR:
                _write_cache(name, payload)
            else:
                os.makedirs(cache_dir, exist_ok=True)
                with open(os.path.join(cache_dir, name), "w", encoding="utf-8") as fh:
                    json.dump(payload, fh)
            return data, "live", payload["fetched"]
        except Exception:  # network down, timeout, bad JSON: fall through
            pass
    for src, d in (("cache", cache_dir), ("sample", sample_dir)):
        p = os.path.join(d, name)
        if os.path.exists(p):
            try:
                payload = _read(p)
                return payload["data"], src, payload.get("fetched", "bundled sample")
            except Exception:
                continue
    return None, "none", None


# ---------------------------------------------------------------------------
# Environment Agency flood warnings
# ---------------------------------------------------------------------------
def _live_floods():
    lat, lon = C.GM_CENTRE
    r = requests.get(EA_FLOODS, params={"lat": lat, "long": lon, "dist": C.GM_RADIUS_KM}, timeout=TIMEOUT, headers=UA)
    r.raise_for_status()
    items = r.json().get("items", [])
    out = []
    for it in items[:25]:
        if int(it.get("severityLevel", 4)) > 3:
            continue  # "no longer in force"
        area = it.get("floodArea") or {}
        poly_url = area.get("polygon")
        geom = None
        if poly_url and str(poly_url).startswith(("http://environment.data.gov.uk/", "https://environment.data.gov.uk/")):
            pr = requests.get(poly_url.replace("http://", "https://", 1), timeout=TIMEOUT, headers=UA)
            if pr.ok:
                fc = pr.json()
                feats = fc.get("features") or []
                if feats:
                    geom = feats[0].get("geometry")
        out.append({"id": it.get("floodAreaID") or area.get("notation"), "description": it.get("description", ""),
                    "severity": it.get("severity", ""), "severityLevel": int(it.get("severityLevel", 3)),
                    "timeRaised": it.get("timeRaised", ""), "river": area.get("riverOrSea", ""), "geometry": geom})
    return out


def get_floods():
    return cached_fetch("floods.json", _live_floods)


def _rings(geom):
    if not geom:
        return []
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return geom["coordinates"]
    return []


def _pip(x, y, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def _dist_to_ring_m(lat, lon, ring):
    kx = 111320 * math.cos(math.radians(lat))
    ky = 110540
    best = float("inf")
    px, py = 0.0, 0.0
    for i in range(len(ring) - 1):
        ax, ay = (ring[i][0] - lon) * kx, (ring[i][1] - lat) * ky
        bx, by = (ring[i + 1][0] - lon) * kx, (ring[i + 1][1] - lat) * ky
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
        cx, cy = ax + t * dx, ay + t * dy
        best = min(best, math.hypot(cx, cy))
    return best


def assets_in_warnings(assets, warnings, types, buffer_m=None):
    """ids of assets of `types` inside or within buffer_m of any warning polygon."""
    buffer_m = C.FLOOD_BUFFER_M if buffer_m is None else buffer_m
    hit = set()
    for w in warnings or []:
        for poly in _rings(w.get("geometry")):
            outer = poly[0]
            xs = [p[0] for p in outer]
            ys = [p[1] for p in outer]
            pad = buffer_m / 60000
            x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
            for aid, a in assets.items():
                if a["t"] not in types or aid in hit:
                    continue
                if not (x0 <= a["lon"] <= x1 and y0 <= a["lat"] <= y1):
                    continue
                if _pip(a["lon"], a["lat"], outer) or _dist_to_ring_m(a["lat"], a["lon"], outer) <= buffer_m:
                    hit.add(aid)
    return hit


# ---------------------------------------------------------------------------
# Open-Meteo gusts (storm outlook)
# ---------------------------------------------------------------------------
def _live_gusts():
    lat, lon = C.GM_CENTRE
    r = requests.get(OPEN_METEO, params={"latitude": lat, "longitude": lon, "hourly": "wind_gusts_10m,wind_speed_10m",
                                         "forecast_days": 3, "timezone": "Europe/London", "wind_speed_unit": "kmh"},
                     timeout=TIMEOUT, headers=UA)
    r.raise_for_status()
    h = r.json()["hourly"]
    return {"time": h["time"], "gust": h["wind_gusts_10m"], "wind": h["wind_speed_10m"]}


def get_gusts():
    return cached_fetch("gusts.json", _live_gusts)


# ---------------------------------------------------------------------------
# Elexon system frequency
# ---------------------------------------------------------------------------
def _live_freq():
    to = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    frm = to - dt.timedelta(minutes=30)
    r = requests.get(ELEXON_FREQ, params={"measurementDateTimeFrom": frm.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                          "measurementDateTimeTo": to.strftime("%Y-%m-%dT%H:%M:%SZ"), "format": "json"},
                     timeout=TIMEOUT, headers=UA)
    r.raise_for_status()
    js = r.json()
    rows = js.get("data", js) if isinstance(js, dict) else js
    pts = [{"t": x["measurementTime"], "f": float(x["frequency"])} for x in rows if "frequency" in x]
    if not pts:
        raise ValueError("no frequency data")
    pts.sort(key=lambda p: p["t"])
    return pts[-180:]


def get_freq():
    return cached_fetch("freq.json", _live_freq)


# ---------------------------------------------------------------------------
# postcodes.io lookup (cached per postcode)
# ---------------------------------------------------------------------------
def postcode_latlon(pc):
    pc = "".join(ch for ch in pc.upper() if ch.isalnum())
    if not (5 <= len(pc) <= 7):
        return None, "Enter a full UK postcode"
    cache_p = os.path.join(CACHE_DIR, "postcodes.json")
    cache = {}
    if os.path.exists(cache_p):
        try:
            cache = _read(cache_p)
        except Exception:
            cache = {}
    if pc in cache:
        return tuple(cache[pc]), "cache"
    if offline():
        return None, "offline and not cached"
    try:
        r = requests.get(POSTCODES + pc, timeout=TIMEOUT, headers=UA)
        if r.status_code == 404:
            return None, "postcode not found"
        r.raise_for_status()
        res = r.json()["result"]
        cache[pc] = [res["latitude"], res["longitude"]]
        _write_cache("postcodes.json", cache)
        return tuple(cache[pc]), "live"
    except Exception as e:  # noqa: BLE001
        return None, f"lookup failed ({type(e).__name__})"
