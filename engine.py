"""Knock-On engine: load graph, time-stepped cascade simulation, hardening optimiser, comparisons.

Model (all ILLUSTRATIVE, see config.py):
  * each asset needs every input kind it depends on (power, telecoms, water, ...);
  * an input kind is LOST when ALL providers of that kind have failed (a "second feed" adds a provider);
  * after losing input k at time t, the asset runs on backup and fails at t + BACKUP_HOURS[type][k];
  * an asset's failure time is the earliest over its lost inputs; triggers fail at T0.
Failure times are computed exactly with a Dijkstra-style event queue, then sampled at TIME_STEPS_H.
"""
from __future__ import annotations

import heapq
import json
import math
import os
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field

import config as C

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
INF = float("inf")


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------
@dataclass
class Graph:
    assets: dict                      # id -> asset dict (t, lat, lon, area, deps, alt)
    dependents: dict = field(default_factory=dict)   # provider id -> [(dependent id, kind)]
    weights: dict = field(default_factory=dict)      # id -> impact weight
    backup: dict = field(default_factory=dict)       # type -> {kind: hours}
    per_asset: dict = field(default_factory=dict)    # id -> {kind: hours} overrides (e.g. per-mast batteries)
    profile: str = "typical"

    def __post_init__(self):
        if not self.dependents:
            dep = defaultdict(list)
            for aid, a in self.assets.items():
                for kind, provs in a.get("deps", {}).items():
                    for p in provs:
                        dep[p].append((aid, kind))
            self.dependents = dict(dep)
        if not self.backup:
            self.backup = C.BACKUP_HOURS
        if not self.weights:
            self.weights = compute_weights(self.assets)

    def hours(self, aid, kind):
        o = self.per_asset.get(aid)
        if o and kind in o:
            return o[kind]
        return self.backup.get(self.assets[aid]["t"], {}).get(kind, 0)

    def label(self, aid):
        a = self.assets[aid]
        return f"{C.ASSET_TYPES[a['t']]['label']} {aid} ({a.get('area', '?')})"


def compute_weights(assets):
    n_dist = sum(1 for a in assets.values() if a["t"] == "sub_distribution") or 1
    w = {}
    for aid, a in assets.items():
        spec = C.IMPACT.get(a["t"], {"people": 0, "criticality": 1})
        people = spec["people"] if spec["people"] is not None else C.GM_POPULATION / n_dist
        w[aid] = people * spec["criticality"]
    return w


def mast_battery_hours(aid, profile="typical"):
    """Deterministic per-mast draw from the Ofcom 2025 distribution (config.MAST_BATTERY_DISTRIBUTION)."""
    if profile == "low":
        return C.BACKUP_TABLE["mobile_mast"]["power"][0]
    rng = random.Random(f"{C.MAST_SEED}-{aid}")
    u, acc = rng.random(), 0.0
    for share, lo, hi in C.MAST_BATTERY_DISTRIBUTION:
        acc += share
        if u <= acc:
            h = round(rng.uniform(lo, hi), 2)
            break
    else:
        h = C.MAST_BATTERY_DISTRIBUTION[-1][2]
    return max(h, C.MAST_HIGH_FLOOR_H) if profile == "high" else h


def load_graph(path=None, profile="typical") -> Graph:
    path = path or os.path.join(DATA_DIR, "assets.json")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    assets = {a["id"]: a for a in data["assets"]}
    per_asset = {aid: {"power": mast_battery_hours(aid, profile)} for aid, a in assets.items() if a["t"] == "mobile_mast"}
    return Graph(assets, backup=C.backup_hours(profile), per_asset=per_asset, profile=profile)


def load_lines(path=None):
    path = path or os.path.join(DATA_DIR, "lines.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------
@dataclass
class SimResult:
    fail: dict           # id -> failure time (h), only <= horizon
    lost: dict           # id -> (time input first lost, kind, provider)
    triggers: list
    horizon: float
    restore_h: float = None   # power back to triggers at this time (None = not within horizon)
    restore: dict = field(default_factory=dict)  # id -> recovery time

    def down_at(self, t):
        return {a for a, ft in self.fail.items() if ft <= t < self.restore.get(a, INF)}

    def backup_at(self, t):
        if self.restore_h is not None and t >= self.restore_h:
            return set()
        return {a for a, (lt, _, _) in self.lost.items() if lt <= t and self.fail.get(a, INF) > t}


def simulate(g: Graph, triggers, hardening=None, horizon=C.HORIZON_H, restore_h=None) -> SimResult:
    """hardening = {"backup": {id: extra_hours}, "feeds": {id: {kind: [extra provider ids]}}}
    restore_h: supply to the triggers returns at this time; only failures strictly before it happen,
    and every failed asset recovers at restore_h + RESTART_LAG_H[type]."""
    cut = horizon if restore_h is None else min(horizon, restore_h - 1e-9)
    hardening = hardening or {}
    extra_backup = hardening.get("backup", {})
    extra_feeds = hardening.get("feeds", {})
    extra_dependents = defaultdict(list)
    for aid, kinds in extra_feeds.items():
        for kind, provs in kinds.items():
            for p in provs:
                extra_dependents[p].append((aid, kind))

    fail = {}
    lost = {}
    best = {t: 0.0 for t in triggers if t in g.assets}
    trig = list(best)
    heap = [(0.0, t) for t in best]
    heapq.heapify(heap)
    while heap:
        t, n = heapq.heappop(heap)
        if n in fail or t > best.get(n, INF):
            continue
        if t > cut:
            break
        fail[n] = t
        for d, kind in g.dependents.get(n, []) + extra_dependents.get(n, []):
            if d in fail:
                continue
            provs = g.assets[d]["deps"].get(kind, []) + extra_feeds.get(d, {}).get(kind, [])
            if not all(p in fail for p in provs):
                continue  # another feed still alive
            if d not in lost or lost[d][0] > t:
                lost[d] = (t, kind, n)
            hours = g.hours(d, kind) + extra_backup.get(d, 0)
            cand = t + hours
            if cand < best.get(d, INF):
                best[d] = cand
                heapq.heappush(heap, (cand, d))
    restore = {}
    if restore_h is not None:
        restore = {a: restore_h + C.RESTART_LAG_H.get(g.assets[a]["t"], 0) for a in fail}
    return SimResult(fail=fail, lost=lost, triggers=trig, horizon=horizon, restore_h=restore_h, restore=restore)


def impact_at(g: Graph, res: SimResult, t):
    return sum(g.weights[a] for a in res.down_at(t))


def impact_hours(g: Graph, res: SimResult):
    H = res.horizon
    return sum(g.weights[a] * (min(H, res.restore.get(a, INF)) - ft) for a, ft in res.fail.items() if ft <= H)


def summary_by_step(g: Graph, res: SimResult, steps=C.TIME_STEPS_H):
    rows = []
    for t in steps:
        down = res.down_at(t)
        on_backup = res.backup_at(t)
        row = {"step": C.step_label(t), "hours": t, "impact": round(impact_at(g, res, t)),
               "down": len(down), "on_backup": len(on_backup)}
        sec = Counter(C.ASSET_TYPES[g.assets[a]["t"]]["sector"] for a in down)
        for s in C.SECTORS:
            row[s] = sec.get(s, 0)
        rows.append(row)
    return rows


def _areas(g, ids, k=3):
    c = Counter(g.assets[a]["area"] for a in ids)
    top = [n for n, _ in c.most_common(k)]
    more = len(c) - len(top)
    return ", ".join(top) + (f" +{more} more areas" if more > 0 else "")


def timeline_events(g: Graph, res: SimResult, steps=C.TIME_STEPS_H):
    """Neutral narrative: per step window, counts by asset type + areas (no named sites)."""
    events = []
    prev = -1.0
    for t in steps:
        failed = defaultdict(list)
        trig = set(res.triggers)
        for a, ft in res.fail.items():
            if prev < ft <= t:
                failed[(g.assets[a]["t"], a in trig)].append(a)
        to_backup = defaultdict(list)
        for a, (lt, kind, _) in res.lost.items():
            if prev < lt <= t and res.fail.get(a, INF) > lt:
                to_backup[(g.assets[a]["t"], kind)].append(a)
        for (typ, is_trig), ids in sorted(failed.items(), key=lambda kv: (not kv[0][1], -len(kv[1]))):
            label = C.ASSET_TYPES[typ]["label"]
            cause = "hit by hazard/trigger" if is_trig else "knock-on: lost supply or backup exhausted"
            events.append({"when": C.step_label(t), "hours": t, "sector": C.ASSET_TYPES[typ]["sector"],
                           "event": f"{len(ids)} x {label} DOWN ({cause})", "areas": _areas(g, ids),
                           "impact": round(sum(g.weights[i] for i in ids))})
        for (typ, kind), ids in sorted(to_backup.items(), key=lambda kv: -len(kv[1])):
            label = C.ASSET_TYPES[typ]["label"]
            hs = sorted(g.hours(i, kind) for i in ids)
            clock = f"~{hs[0]:g}h clock" if hs[0] == hs[-1] else f"{hs[0]:g}-{hs[-1]:g}h clocks, median {hs[len(hs) // 2]:g}h"
            events.append({"when": C.step_label(t), "hours": t, "sector": C.ASSET_TYPES[typ]["sector"],
                           "event": f"{len(ids)} x {label} lose {kind}, running on backup ({clock})",
                           "areas": _areas(g, ids), "impact": 0})
        rec = defaultdict(list)
        for a, rt in res.restore.items():
            if prev < rt <= t:
                rec[g.assets[a]["t"]].append(a)
        if res.restore_h is not None and prev < res.restore_h <= t:
            events.append({"when": C.step_label(t), "hours": t, "sector": "Electricity",
                           "event": f"Supply restored to trigger assets at T+{res.restore_h:g}h; backup clocks stop",
                           "areas": "-", "impact": 0})
        for typ, ids in sorted(rec.items(), key=lambda kv: -len(kv[1])):
            lag = C.RESTART_LAG_H.get(typ, 0)
            events.append({"when": C.step_label(t), "hours": t, "sector": C.ASSET_TYPES[typ]["sector"],
                           "event": f"{len(ids)} x {C.ASSET_TYPES[typ]['label']} back in service"
                                    + (f" (after {lag:g}h restart lag)" if lag else ""),
                           "areas": _areas(g, ids), "impact": 0})
        prev = t
    return events


def injects_markdown(g: Graph, res: SimResult, scenario_name: str):
    ev = timeline_events(g, res)
    lines = [f"# Tabletop exercise injects: {scenario_name}", "",
             f"_{C.DISCLAIMER}_", "",
             "Generated by Knock-On. Map data (c) OpenStreetMap contributors, ODbL.", ""]
    by_when = defaultdict(list)
    for e in ev:
        by_when[e["when"]].append(e)
    for i, (when, es) in enumerate(by_when.items(), 1):
        lines.append(f"## Inject {i} ({when})")
        for e in es:
            lines.append(f"- [{e['sector']}] {e['event']}. Areas: {e['areas']}.")
        lines.append("")
        lines.append("**Discussion:** Who is told first? Which backup clock expires next? What would you prioritise?")
        lines.append("")
    if not ev:
        lines.append("No cascade within the horizon.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Hardening optimiser (greedy)
# ---------------------------------------------------------------------------
def blame_tree_weight(g: Graph, res: SimResult):
    """Weight of everything that failed 'because of' each node (cause = first lost provider)."""
    children = defaultdict(list)
    for a, (_, _, p) in res.lost.items():
        if a in res.fail:
            children[p].append(a)
    memo = {}

    def sub(n, depth=0):
        if n in memo:
            return memo[n]
        if depth > 50:
            return 0
        memo[n] = g.weights[n] + sum(sub(c, depth + 1) for c in children.get(n, []))
        return memo[n]

    return {a: sub(a) for a in res.fail}


def candidate_interventions(g: Graph, res: SimResult, n=C.OPTIMISER_CANDIDATES):
    reach = blame_tree_weight(g, res)
    trig = set(res.triggers)
    ranked = sorted((a for a in res.fail if a not in trig), key=lambda a: -reach[a])[:n]
    out = []
    for a in ranked:
        out.append(("backup", a, None))
        for kind, alt in g.assets[a].get("alt", {}).items():
            if alt not in trig:
                out.append(("feed", a, kind))
    return out


def apply_intervention(g: Graph, hardening, iv):
    h = {"backup": dict(hardening.get("backup", {})),
         "feeds": {k: {kk: list(vv) for kk, vv in v.items()} for k, v in hardening.get("feeds", {}).items()}}
    kind_, aid, dep_kind = iv
    if kind_ == "backup":
        h["backup"][aid] = h["backup"].get(aid, 0) + C.HARDEN_EXTRA_BACKUP_H
    else:
        alt = g.assets[aid]["alt"][dep_kind]
        h["feeds"].setdefault(aid, {}).setdefault(dep_kind, [])
        if alt not in h["feeds"][aid][dep_kind]:
            h["feeds"][aid][dep_kind].append(alt)
    return h


def describe_intervention(g: Graph, iv):
    kind_, aid, dep_kind = iv
    if kind_ == "backup":
        return f"Extend backup +{C.HARDEN_EXTRA_BACKUP_H}h at {g.label(aid)}"
    alt = g.assets[aid]["alt"][dep_kind]
    alt_t = C.ASSET_TYPES[g.assets[alt]["t"]]["label"]
    return f"Second {dep_kind} feed for {g.label(aid)} from another {alt_t[0].lower() + alt_t[1:]}"


def optimise(g: Graph, triggers, budget, restore_h=None):
    base = simulate(g, triggers, restore_h=restore_h)
    base_ih = impact_hours(g, base)
    hardening = {}
    chosen = []
    cur_ih, cur_res = base_ih, base
    for _ in range(budget):
        best_iv, best_ih, best_res = None, cur_ih, None
        for iv in candidate_interventions(g, cur_res):
            if iv in [c["iv"] for c in chosen]:
                continue
            h = apply_intervention(g, hardening, iv)
            r = simulate(g, triggers, h, restore_h=restore_h)
            ih = impact_hours(g, r)
            if ih < best_ih - 1e-9:
                best_iv, best_ih, best_res = iv, ih, r
        if best_iv is None:
            break
        hardening = apply_intervention(g, hardening, best_iv)
        chosen.append({"iv": best_iv, "action": describe_intervention(g, best_iv),
                       "saved_impact_hours": round(cur_ih - best_ih)})
        cur_ih, cur_res = best_ih, best_res
    return {"base": base, "after": cur_res, "base_ih": base_ih, "after_ih": cur_ih,
            "chosen": chosen, "hardening": hardening}


# ---------------------------------------------------------------------------
# Random failure vs targeted attack (aggregate only, no site names shown)
# ---------------------------------------------------------------------------
def random_vs_targeted(g: Graph, k_max=8, trials=20, seed=7, restore_h=None):
    subs = [a for a, x in g.assets.items() if x["t"].startswith("sub_")]
    upstream = [a for a, x in g.assets.items() if x["t"] in ("sub_transmission", "sub_primary")]
    single = {a: impact_hours(g, simulate(g, [a], restore_h=restore_h)) for a in upstream}
    ranked = sorted(upstream, key=lambda a: -single[a])
    rng = random.Random(seed)
    rows = []
    for k in range(1, k_max + 1):
        targeted = impact_hours(g, simulate(g, ranked[:k], restore_h=restore_h))
        rand = sum(impact_hours(g, simulate(g, rng.sample(subs, k), restore_h=restore_h)) for _ in range(trials)) / trials
        rows.append({"k": k, "random failures": rand, "targeted (max reach)": targeted})
    return rows


# ---------------------------------------------------------------------------
# Geometry helpers for triggers
# ---------------------------------------------------------------------------
def nearest(g: Graph, lat, lon, types):
    best, bd = None, INF
    for aid, a in g.assets.items():
        if a["t"] in types:
            d = hav_km(lat, lon, a["lat"], a["lon"])
            if d < bd:
                best, bd = aid, d
    return best, bd


def hav_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# ---------------------------------------------------------------------------
# Decision clock + SITREP
# ---------------------------------------------------------------------------
def fmt_dur(h):
    """Human duration: 0 -> 'immediately', 0.25 -> '15 min', 11 -> '11 h', 200 -> '8.3 days'."""
    if h is None:
        return "beyond 72 h"
    if h <= 0:
        return "immediately"
    if h < 1:
        return f"{round(h * 60)} min"
    if h < 10:
        return f"{h:.1f}".rstrip("0").rstrip(".") + " h"
    if h < 48:
        return f"{h:.0f} h"
    return f"{h / 24:.1f} days"


def t_at(h):
    """Clock-time label: 0 -> 'T0', 0.75 -> 'T+45m', 8.15 -> 'T+8.2h', 24 -> 'T+24h'."""
    if h is None:
        return "beyond T+72h"
    if h <= 0:
        return "T0"
    if h < 1:
        return f"T+{round(h * 60)}m"
    if h < 10:
        return "T+" + f"{h:.1f}".rstrip("0").rstrip(".") + "h"
    return f"T+{h:.0f}h"


def _sector(g, a):
    return C.ASSET_TYPES[g.assets[a]["t"]]["sector"]


def decision_clock(g: Graph, res_open: SimResult, res_now: SimResult = None):
    """Per sector, the restoration deadline: when its first knock-on failure happens if power never
    comes back (res_open must be simulated with restore_h=None). res_now (the chosen outage duration)
    says how many of those failures the chosen restoration time prevents."""
    trig = set(res_open.triggers)
    restore_h = res_now.restore_h if res_now is not None else None
    rows = []
    for s in C.SECTORS:
        times = sorted(ft for a, ft in res_open.fail.items() if a not in trig and _sector(g, a) == s)
        exposed = sum(1 for a in res_open.lost if _sector(g, a) == s)
        now_fails = (sum(1 for a in res_now.fail if a not in trig and _sector(g, a) == s)
                     if res_now is not None else len(times))
        first = times[0] if times else None
        if first is None:
            status = "safe"            # nothing in this sector fails within 72h even with no restoration
        elif restore_h is not None and restore_h <= first:
            status = "beaten"          # chosen restoration arrives before the first failure
        else:
            status = "missed"
        rows.append({"sector": s, "deadline_h": first, "fails_open": len(times), "fails_now": now_fails,
                     "prevented": len(times) - now_fails, "exposed": exposed, "status": status})
    rows.sort(key=lambda r: (r["deadline_h"] is None, r["deadline_h"] if r["deadline_h"] is not None else 0))
    return rows


PHIA = {3: "highly likely", 2: "likely", 1: "a realistic possibility", 0: "unlikely"}
SECTOR_PHRASE = {"Electricity": "downstream electricity substations", "Telecoms": "mobile and fixed telecoms",
                 "Water": "water and wastewater services", "Health": "hospital services",
                 "Emergency": "emergency-service stations", "Rail": "rail stations and signalling",
                 "Payments": "card payments"}


def sector_agreement(g: Graph, sims_by_profile: dict):
    """How many backup-clock profiles (low/typical/high) show knock-on failures per sector within the horizon."""
    out = {s: 0 for s in C.SECTORS}
    for res in sims_by_profile.values():
        trig = set(res.triggers)
        hit = {_sector(g, a) for a in res.fail if a not in trig}
        for s in hit:
            out[s] += 1
    return out


def sitrep_markdown(g: Graph, res: SimResult, res_open: SimResult, sims_by_profile: dict, scenario: str, t: float,
                    preset: str, profile: str, chosen=None, produced=None):
    """Intelligence-style situation report at time t: BLUF, PHIA key judgements, decision clock,
    recommended actions, confidence and sources. Neutral wording: areas and counts only, no named sites."""
    import datetime as _dt
    produced = produced or _dt.datetime.now(_dt.timezone.utc).strftime("%d %b %Y %H:%M UTC")
    step = C.step_label(t) if t in C.TIME_STEPS_H else f"T+{t:g}h"
    down, backup = res.down_at(t), res.backup_at(t)
    trig = set(res.triggers)
    clocks = decision_clock(g, res_open, res)
    agree = sector_agreement(g, sims_by_profile)
    n_prof = max(len(sims_by_profile), 1)
    ih = impact_hours(g, res)

    pending = [c for c in clocks if c["status"] == "missed" and c["deadline_h"] > t]
    L = ["**EXERCISE ONLY: synthetic model output, not real intelligence.**", "",
         f"# SITREP: {scenario or 'no scenario'}", "",
         f"| As at | Outage duration | Backup profile | Produced |", "|---|---|---|---|",
         f"| {step} | {preset} | {profile} | {produced} |", "", "## BLUF", ""]
    bluf = (f"At {step}, **{len(down)} modelled assets are down** ({len(trig)} hit directly) and "
            f"**{len(backup)} are running on backup** with their clocks running. ")
    if pending:
        nxt = pending[0]
        bluf += (f"The next critical deadline is **{nxt['sector']} at {t_at(nxt['deadline_h'])}**: restoring power "
                 f"before then prevents up to {nxt['fails_now']} {nxt['sector'].lower()} failures. ")
    elif res.restore_h is not None and all(c["status"] != "missed" for c in clocks):
        bluf += f"Restoration at {t_at(res.restore_h)} beats every sector deadline; impact stays with the trigger assets. "
    else:
        bluf += "No further sector deadlines fall after this point within 72 h. "
    bluf += f"Total modelled impact over 72 h: **{ih / 1e6:,.1f}M impact-hours**."
    L += [bluf, "", "## Key judgements", ""]
    n = 0
    for c in clocks:
        s = c["sector"]
        if c["exposed"] == 0 and agree[s] == 0:
            continue
        n += 1
        word = PHIA[min(3, round(3 * agree[s] / n_prof))]
        if c["deadline_h"] is not None and c["deadline_h"] <= t and c["fails_now"]:
            when = f"already degrading (first knock-on failure at {t_at(c['deadline_h'])})"
            L.append(f"- **KJ{n} {s}:** {SECTOR_PHRASE[s].capitalize()} are {when}; it is **{word}** that failures "
                     f"continue to spread within 72 h ({agree[s]} of {n_prof} backup profiles).")
        else:
            tail = (f"first failure at {t_at(c['deadline_h'])} if power is not restored"
                    if c["deadline_h"] is not None else "no failure within 72 h in the selected profile")
            L.append(f"- **KJ{n} {s}:** It is **{word}** that {SECTOR_PHRASE[s]} suffer knock-on failures within 72 h "
                     f"({agree[s]} of {n_prof} backup profiles; {tail}).")
    if n == 0:
        L.append("- No sector shows knock-on failures for this scenario.")
    L += ["", "_Probability language follows the UK PHIA yardstick. Likelihood is derived from how many of the "
          "low / typical / high backup-clock profiles show the outcome (3 = highly likely, 2 = likely, "
          "1 = a realistic possibility, 0 = unlikely)._", "", "## Decision clock (if power is never restored)", "",
          "| Sector | Restore power within | Sites that fail if power stays off | With chosen duration |", "|---|---|---|---|"]
    label = {"safe": "no failures in 72 h", "beaten": "power back in time", "missed": "fails before power returns"}
    for c in clocks:
        if c["exposed"] == 0 and c["fails_open"] == 0:
            continue
        L.append(f"| {c['sector']} | {fmt_dur(c['deadline_h'])} | {c['fails_open']} | {label[c['status']]}"
                 + (f" ({c['prevented']} prevented)" if c["prevented"] and c["status"] != "safe" else "") + " |")
    L += ["", "## Current situation by sector", "", "| Sector | Down | On backup |", "|---|---|---|"]
    for s in C.SECTORS:
        d = sum(1 for a in down if _sector(g, a) == s)
        b = sum(1 for a in backup if _sector(g, a) == s)
        if d or b:
            L.append(f"| {s} | {d} | {b} |")
    L += ["", "## Recommended actions", ""]
    recs = []
    if pending:
        recs.append(f"Prioritise restoring supply to the trigger substations before {t_at(pending[0]['deadline_h'])} "
                    f"({pending[0]['sector']} deadline).")
    short = Counter(_sector(g, a) for a in backup
                    if res.lost.get(a) and g.hours(a, res.lost[a][1]) <= 24)
    for s, k in short.most_common(3):
        recs.append(f"Pre-position mobile generation or fuel for {k} {s.lower()} site(s) on backup clocks of 24 h or less.")
    if down:
        recs.append(f"Brief Local Resilience Forum partners covering {_areas(g, down)} on expected service loss.")
    if any(c["sector"] == "Emergency" and c["exposed"] for c in clocks):
        recs.append("Confirm emergency-service fallback communications (radio, alternative masts) before telecoms clocks expire.")
    for c_ in (chosen or [])[:3]:
        recs.append(f"Longer term (hardening): {c_['action']} (saves ~{c_['saved_impact_hours']:,} impact-hours).")
    if not recs:
        recs.append("No action needed beyond monitoring.")
    L += [f"{i}. {r}" for i, r in enumerate(recs, 1)]
    L += ["", "## Confidence and caveats", "",
          f"- {C.DISCLAIMER}",
          "- Backup clocks are graded (A1 Ofcom / NHS HTM 06-01 / NESO, B2 RAEng, C3 press); some rows are ASSUMPTION.",
          "- Impact weights are illustrative: compare scenarios, do not read impact-hours as a real-world count.",
          "", "## Sources", "",
          "- Map data (c) OpenStreetMap contributors, ODbL (Geofabrik extract).",
          "- Environment Agency flood monitoring (OGL); Open-Meteo (CC BY 4.0); Elexon BMRS.",
          "- Ofcom (2023, 2025); NHS HTM 06-01; E3C (2020, 2022); Ofgem (2020, 2022); NESO North Hyde review (2025); "
          "RAEng Lancaster report (2016).",
          "", "_Generated by Knock-On._"]
    return "\n".join(L)


# ---------------------------------------------------------------------------
# Scenario player: one caption per time step, generated from the simulation
# ---------------------------------------------------------------------------
STORY_HEAD = {"Telecoms": "Phone masts go dark", "Water": "Water pumping fails", "Health": "Hospitals start to fail",
              "Emergency": "Emergency services lose power", "Rail": "Rail stations stop",
              "Payments": "Card payments fail", "Electricity": "More substations fail"}
STORY_UNIT = {"Telecoms": "telecoms sites down", "Water": "water sites down", "Health": "hospitals down",
              "Emergency": "emergency stations down", "Rail": "rail stations down", "Payments": "payment points down",
              "Electricity": "electricity sites down"}


def story_steps(g: Graph, res: SimResult, res_open: SimResult = None, steps=C.TIME_STEPS_H):
    """A neutral narrative for the scenario player: per time step a chip, headline, headline number, body and
    tone ('red' new failures, 'amber' holding on backup, 'green' power restored), then a summary card."""
    trig = set(res.triggers)
    clocks = decision_clock(g, res_open, res) if res_open is not None else []
    out, prev = [], set()
    for i, t in enumerate(steps):
        down, backup = res.down_at(t), res.backup_at(t)
        new = down - prev
        by_sec = Counter(_sector(g, a) for a in new)
        tot = Counter(_sector(g, a) for a in down)
        chip = "T0" if t == 0 else t_at(t)
        if i == 0:
            out.append({"t": t, "chip": "T0 · TRIGGER", "tone": "red",
                        "head": f"{len(trig)} substations fail at once" if trig else "Nothing has failed yet",
                        "num": str(len(down)), "unit": "sites lose power immediately",
                        "body": f"{len(backup)} more sites switch to batteries and generators. Their backup clocks "
                                "start now."})
        elif res.restore_h is not None and t >= res.restore_h and not down:
            out.append({"t": t, "chip": chip, "tone": "green", "head": "Power is back",
                        "num": "0", "unit": "sites still down",
                        "body": f"Supply returned at {t_at(res.restore_h)}. Sites restart once their crews reset them."})
        elif new:
            others = [s for s in by_sec if s != "Electricity"]
            lead = max(others or by_sec, key=lambda s: by_sec[s])
            also = ", ".join(f"{by_sec[s]} {s.lower()}" for s in by_sec if s != lead)
            out.append({"t": t, "chip": chip, "tone": "red", "head": STORY_HEAD[lead],
                        "num": str(tot[lead]), "unit": STORY_UNIT[lead],
                        "body": (f"{by_sec[lead]} more failed in this window" + (f"; also {also}" if also else "")
                                 + f". {len(down)} sites are down and {len(backup)} still on backup.")})
        else:
            nxt = next((c for c in clocks if c["status"] == "missed" and c["deadline_h"] and c["deadline_h"] > t), None)
            out.append({"t": t, "chip": chip, "tone": "amber", "head": "Holding on backup",
                        "num": str(len(backup)), "unit": "sites running on backup",
                        "body": "No new failures in this window."
                                + (f" Next deadline: {nxt['sector'].lower()} at {t_at(nxt['deadline_h'])}." if nxt else "")})
        prev = down
    ih = impact_hours(g, res)
    dl = [c for c in clocks if c["deadline_h"] and c["deadline_h"] > 0][:4]
    out.append({"t": steps[-1], "chip": "SUMMARY", "tone": "green" if ih < 5e6 else "amber",
                "head": "What it adds up to", "num": f"{ih / 1e6:,.1f}M", "unit": "impact-hours over 72 h",
                "body": ("Deadlines: " + "; ".join(f"{c['sector'].lower()} within {fmt_dur(c['deadline_h'])}" for c in dl)
                         + ". Beat a deadline and that sector never fails.") if dl else
                        "No sector deadlines in this scenario."})
    return out
