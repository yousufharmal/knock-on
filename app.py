"""Knock-On: what fails next when critical infrastructure goes down (Greater Manchester).

Run:  .venv/bin/streamlit run app.py
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import pydeck as pdk  # noqa: E402
import streamlit as st  # noqa: E402

import config as C  # noqa: E402
import engine as E  # noqa: E402
import feeds as F  # noqa: E402
import style as S  # noqa: E402

st.set_page_config(page_title="Knock-On", layout="wide", page_icon=":zap:")
S.inject()

SUBS = ("sub_transmission", "sub_primary", "sub_distribution")
STORY_SECONDS = 3.2   # scenario player: seconds per step


def _clean_path(path, tol=0.007):
    """Simplify a power line for display: keep the ends and points more than ~tol degrees (~500 m) from the
    last kept point. Keeps the whole layer near 2k segments, which every WebGL renderer draws correctly."""
    out = [path[0]]
    for p in path[1:-1]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > tol:
            out.append(p)
    if len(path) > 1 and path[-1] != out[-1]:
        out.append(path[-1])
    return out


# ---------------------------------------------------------------------------
# Cached loaders
# ---------------------------------------------------------------------------
@st.cache_resource
def graph(profile="typical"):
    return E.load_graph(profile=profile)


@st.cache_resource
def lines():
    return E.load_lines()


@st.cache_data(ttl=900, show_spinner="Checking live feeds...")
def feed(name, live):
    if not live:
        os.environ["KNOCKON_OFFLINE"] = "1"
    try:
        return {"floods": F.get_floods, "gusts": F.get_gusts, "freq": F.get_freq}[name]()
    finally:
        if not live:
            os.environ.pop("KNOCKON_OFFLINE", None)


@st.cache_data(show_spinner=False)
def run_sim(triggers, profile, restore_h):
    return E.simulate(graph(profile), list(triggers), restore_h=restore_h)


@st.cache_data(show_spinner="Optimising interventions...")
def run_opt(triggers, budget, profile, restore_h):
    return E.optimise(graph(profile), list(triggers), budget, restore_h=restore_h)


@st.cache_data(show_spinner="Comparing random failures vs targeted loss...")
def run_rvt(profile, restore_h):
    return E.random_vs_targeted(graph(profile), restore_h=restore_h)


g = graph()
A = g.assets

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
S.hero("Knock-On", "Greater Manchester · infrastructure resilience",
       "When one piece of infrastructure fails, what else fails because of it, and when? "
       "Greater Manchester: power, telecoms, water, health, emergency services, rail and payments.",
       ["~2,400 real sites (OpenStreetMap)", "Live EA · Open-Meteo · Elexon feeds", "Sourced backup clocks",
        "Public data only"])
S.banner(C.DISCLAIMER)

# ---------------------------------------------------------------------------
# Sidebar: scenario
# ---------------------------------------------------------------------------
sb = st.sidebar
sb.header("1. Trigger")
live = sb.toggle("Use live feeds (EA floods, Open-Meteo, Elexon)", value=True,
                 help="Falls back to the last cached response, then to a bundled synthetic sample.")
mode = sb.radio("Scenario", ["Flood warnings (Environment Agency)", "Single substation", "All substations in an area",
                             "Postcode -> nearest primary substation"], index=0)

triggers, scenario = [], ""
if mode.startswith("Flood"):
    warnings, src, fetched = feed("floods", live)
    active = [w for w in (warnings or []) if w.get("geometry")]
    use_sample = False
    if not active:
        sb.info(f"No active EA flood warnings with polygons within {C.GM_RADIUS_KM} km of Manchester "
                f"(source: {src}, {fetched}). Using the bundled SAMPLE (synthetic) warning scenario.")
        import json
        with open(os.path.join(F.SAMPLE_DIR, "floods.json"), encoding="utf-8") as fh:
            active = json.load(fh)["data"]
        use_sample = True
    else:
        sb.success(f"{len(active)} EA warning area(s) - source: {src} ({fetched})")
        use_sample = sb.checkbox("Use the bundled SAMPLE scenario instead", value=False)
        if use_sample:
            import json
            with open(os.path.join(F.SAMPLE_DIR, "floods.json"), encoding="utf-8") as fh:
                active = json.load(fh)["data"]
    names = [w["description"][:80] for w in active]
    pick = sb.multiselect("Warning areas", names, default=names)
    chosen_w = [w for w in active if w["description"][:80] in pick]
    buf = sb.slider("Buffer around warning polygon (m)", 0, 1000, C.FLOOD_BUFFER_M, 50)
    triggers = sorted(F.assets_in_warnings(A, chosen_w, SUBS, buf))
    scenario = ("SAMPLE " if use_sample else "") + f"flood warnings ({len(chosen_w)} areas, {buf} m buffer)"
    flood_polys = chosen_w
else:
    flood_polys = []

if mode == "Single substation":
    opts = sorted([a for a in A if A[a]["t"] in ("sub_transmission", "sub_primary")],
                  key=lambda a: (A[a]["t"], A[a]["area"]))
    sel = sb.selectbox("Substation", opts, format_func=g.label)
    triggers = [sel]
    scenario = f"loss of {g.label(sel)}"
elif mode == "All substations in an area":
    areas = sorted({A[a]["area"] for a in A})
    area = sb.selectbox("Area", areas, index=areas.index("Salford"))
    tiers = sb.multiselect("Tiers", list(SUBS), default=["sub_primary", "sub_distribution"],
                           format_func=lambda t: C.ASSET_TYPES[t]["label"])
    triggers = sorted(a for a in A if A[a]["t"] in tiers and A[a]["area"] == area)
    scenario = f"all {', '.join(C.ASSET_TYPES[t]['label'].lower() for t in tiers)} in {area}"
elif mode.startswith("Postcode"):
    pc = sb.text_input("UK postcode (postcodes.io, cached)", "M13 9PL")
    ll, how = F.postcode_latlon(pc)
    if ll:
        sid, dkm = E.nearest(g, ll[0], ll[1], ("sub_primary",))
        sb.caption(f"{pc.upper()} -> {g.label(sid)}, {dkm:.1f} km away ({how})")
        triggers = [sid]
        scenario = f"loss of the primary substation nearest {pc.upper()}"
    else:
        sb.error(how)

sb.header("2. Event duration & assumptions")
preset = sb.selectbox("Outage duration preset (real UK events)", list(C.OUTAGE_PRESETS), index=0)
restore_h = C.OUTAGE_PRESETS[preset]["restore_h"]
sb.caption(C.OUTAGE_PRESETS[preset]["note"])
profile = sb.radio("Backup-clock profile (sensitivity)", C.BACKUP_PROFILES, index=1, horizontal=True,
                   help="low / typical / high values from the sourced table (Model & assumptions tab). "
                        "Typical gives each mobile mast its own battery time drawn from Ofcom's 2025 distribution.")
g = graph(profile)

sb.header("3. Harden")
budget = sb.slider("Intervention budget (count)", 0, 15, 5)
show_hardened = sb.checkbox("Show the hardened network on the map", value=False)

sb.header("4. Layers")
show_lines = sb.checkbox("Power lines (OSM)", value=False, help="Off by default: drawn in some browsers as stray streaks.")
show_arcs = sb.checkbox("Inferred dependency arcs (affected only)", value=True)
show_healthy = sb.checkbox("Unaffected assets", value=True)

tkey = tuple(triggers)
base = run_sim(tkey, profile, restore_h)
opt = run_opt(tkey, budget, profile, restore_h) if budget else None
res = opt["after"] if (opt and show_hardened) else base

# ---------------------------------------------------------------------------
# Time slider + counters
# ---------------------------------------------------------------------------
S.heading(f"Scenario: {scenario or 'none selected'}" + ("  (hardened)" if res is not base else ""),
          f"Duration: {preset}  ·  backup profile: {profile}  ·  drag the slider to move through time")
t = st.select_slider("Time since trigger", options=C.TIME_STEPS_H, value=4, format_func=C.step_label)
down = res.down_at(t)
backup = res.backup_at(t)
c = st.columns(5)
c[0].metric("Trigger assets", len(res.triggers))
c[1].metric("Assets down", len(down))
c[2].metric("On backup (clock running)", len(backup))
_imp = E.impact_at(g, res, t)
c[3].metric("Impact score now", f"{_imp / 1e3:,.0f}k" if _imp >= 1e4 else f"{_imp:,.0f}", help=f"{_imp:,.0f} (weighted)")
c[4].metric("Impact-hours (72h)", f"{E.impact_hours(g, res) / 1e6:,.1f} M",
            delta=(f"{(E.impact_hours(g, res) - E.impact_hours(g, base)) / 1e6:,.1f} M vs unhardened" if res is not base else None),
            delta_color="inverse")
sec_counts = pd.Series([C.ASSET_TYPES[A[a]["t"]]["sector"] for a in down]).value_counts()
st.caption("Assets down, by sector")
sc = st.columns(len(C.SECTORS))
for i, s in enumerate(C.SECTORS):
    total = sum(1 for a in A.values() if C.ASSET_TYPES[a["t"]]["sector"] == s)
    sc[i].metric(s, f"{int(sec_counts.get(s, 0))}", help=f"{s} assets down, of {total} modelled")

# ---------------------------------------------------------------------------
# Decision clock: restoration deadline per sector (unhardened network)
# ---------------------------------------------------------------------------
res_open = run_sim(tkey, profile, None)
clocks = E.decision_clock(g, res_open, base)
S.heading("Decision clock",
          "How long the power can stay off before each sector starts failing. Green = power is back in time with the "
          f"chosen outage duration ({preset}); red = the sector fails before power returns."
          + ("  Shown for the unhardened network." if res is not base else ""))
S.decision_clock(clocks, restore_h)

# ---------------------------------------------------------------------------
# Map
# ---------------------------------------------------------------------------
gust_data, gust_src, _ = feed("gusts", live)
max_gust = max(gust_data["gust"]) if gust_data else 0
storm = max_gust >= C.GUST_THRESHOLD_KMH

def make_deck(res_, t_):
    """pydeck map of the network state at time t_ for simulation result res_."""
    down_, backup_ = res_.down_at(t_), res_.backup_at(t_)
    rows = []
    for aid, a in A.items():
        if aid in down_:
            state, col, r = "DOWN", [235, 40, 40, 230], 220
        elif aid in backup_:
            state, col, r = "ON BACKUP", [255, 190, 0, 230], 180
        else:
            if not show_healthy:
                continue
            state, col, r = "OK", C.ASSET_TYPES[a["t"]]["color"] + [110], 70
        if a["t"] == "sub_transmission":
            r *= 1.8
        lost = res_.lost.get(aid)
        why = f"lost {lost[1]} at {C.step_label(lost[0]) if lost[0] in C.TIME_STEPS_H else f'T+{lost[0]:.2g}h'}" if lost else ""
        rows.append({"lon": a["lon"], "lat": a["lat"], "color": col, "r": r, "state": state,
                     "label": f"{C.ASSET_TYPES[a['t']]['label']} {aid}", "area": a["area"], "why": why})
    pts = pd.DataFrame(rows)

    layers = []
    if show_lines:
        lcol = [255, 80, 80, 160] if storm else [140, 140, 160, 120]
        # LineLayer (one segment per row): PathLayer joins rendered as full-map spikes in some WebGL builds
        ldf = [{"s": a_, "t": b_, "w": 3 if ln["kv"] >= 132000 else 1.5}
               for ln in lines() for pth in [_clean_path(ln["path"])] for a_, b_ in zip(pth, pth[1:])]
        layers.append(pdk.Layer("LineLayer", ldf, get_source_position="s", get_target_position="t", get_color=lcol,
                                get_width="w", width_units="pixels", pickable=False))
    if flood_polys:
        fp = [{"polygon": poly[0]} for w in flood_polys for poly in F._rings(w["geometry"])]
        layers.append(pdk.Layer("PolygonLayer", pd.DataFrame(fp), get_polygon="polygon",
                                get_fill_color=[30, 120, 255, 70], get_line_color=[80, 160, 255, 200],
                                line_width_min_pixels=1, pickable=False))
    if show_arcs:
        arcs = []
        for aid in down_ | backup_:
            lost = res_.lost.get(aid)
            if lost and lost[2] in A:
                p = A[lost[2]]
                arcs.append({"s": [p["lon"], p["lat"]], "t": [A[aid]["lon"], A[aid]["lat"]],
                             "c": [235, 40, 40, 160] if aid in down_ else [255, 190, 0, 160]})
        if arcs:
            layers.append(pdk.Layer("ArcLayer", pd.DataFrame(arcs), get_source_position="s", get_target_position="t",
                                    get_source_color="c", get_target_color="c", get_width=1.5, pickable=False))
    layers.append(pdk.Layer("ScatterplotLayer", pts, get_position=["lon", "lat"], get_fill_color="color",
                            get_radius="r", radius_min_pixels=2, radius_max_pixels=14, pickable=True))
    return pdk.Deck(layers=layers, map_style=None,  # None = Streamlit theme-matched Carto basemap (dark)
                    initial_view_state=pdk.ViewState(latitude=53.50, longitude=-2.29, zoom=10.1, pitch=35),
                    tooltip={"html": "<b>{label}</b><br/>{area}<br/>{state} {why}"})


deck = make_deck(res, t)
mcol, lcol_ = st.columns([4, 1])
mcol.pydeck_chart(deck, height=560)
with lcol_:
    st.markdown("**Legend**")
    st.markdown(":red[●] down  \n:orange[●] on backup  \nother colours = sector, OK  \narcs = inferred dependency that failed")
    for s in C.SECTORS:
        typ = next(k for k, v in C.ASSET_TYPES.items() if v["sector"] == s)
        rgb = C.ASSET_TYPES[typ]["color"]
        st.markdown(f"<span style='color:rgb({rgb[0]},{rgb[1]},{rgb[2]})'>●</span> {s}", unsafe_allow_html=True)
    if storm:
        st.markdown(f":red[Power lines red: gusts up to {max_gust:.0f} km/h forecast]")

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_pl, tab_tl, tab_sr, tab_h, tab_rt, tab_ctx, tab_model = st.tabs(
    ["▶ Scenario player", "Knock-on timeline", "SITREP", "Hardening optimiser", "Random vs targeted", "Storm & grid context",
     "Model & assumptions"])

with tab_pl:
    story = E.story_steps(g, res, res_open)
    ss = st.session_state
    sig = (tkey, profile, restore_h, res is not base)
    if ss.get("story_sig") != sig:          # scenario changed: restart the story
        ss.story_sig, ss.story_i, ss.story_play = sig, 0, False
    ss.setdefault("story_i", 0)
    ss.setdefault("story_play", False)
    ss.story_i = min(ss.story_i, len(story) - 1)

    def _toggle():
        ss.story_play = not ss.story_play
        if ss.story_play and ss.story_i >= len(story) - 1:
            ss.story_i = 0
        ss.story_last = time.time()
        ss.story_full = True                # play/pause changes the auto-refresh: needs a full rerun

    def _step(d):
        ss.story_i = max(0, min(len(story) - 1, ss.story_i + d))
        ss.story_last = time.time()

    @st.fragment(run_every=(STORY_SECONDS if ss.story_play else None))
    def player():
        if ss.pop("story_full", False):
            st.rerun()
        if ss.story_play and time.time() - ss.get("story_last", 0) >= 0.8 * STORY_SECONDS:
            if ss.story_i < len(story) - 1:
                ss.story_i += 1
                ss.story_last = time.time()
            else:
                ss.story_play = False
                st.rerun()
        i = ss.story_i
        step = story[i]
        with st.container(key="cz_player"):
            c = st.columns([1, 1, 1.4, 1, 1, 6])
            c[0].button("⏮", key="pl_first", on_click=lambda: _step(-99), help="Back to the start")
            c[1].button("◀", key="pl_prev", on_click=lambda: _step(-1), help="Previous step")
            c[2].button("⏸ Pause" if ss.story_play else "▶ Play", key="pl_play", on_click=_toggle, type="primary")
            c[3].button("▶", key="pl_next", on_click=lambda: _step(1), help="Next step")
            c[4].button("⏭", key="pl_last", on_click=lambda: _step(99), help="Jump to the summary")
            with c[5]:
                S.story_progress(story, i)
            left, right = st.columns([2, 3])
            with left:
                S.story_card(step, i, len(story))
            with right:
                right.pydeck_chart(make_deck(res, step["t"]), height=470)
        st.caption("The captions are written from the simulation: change the scenario, outage duration or hardening "
                   "in the sidebar and the story rewrites itself.")

    player()

with tab_sr:
    st.markdown(f"**One-click situation report at {C.step_label(t)}**: an intelligence-style brief (BLUF, PHIA key "
                "judgements, decision clock, actions, caveats, sources). Move the time slider to re-date it.")
    sims = {p: run_sim(tkey, p, restore_h) for p in C.BACKUP_PROFILES}
    sitrep = E.sitrep_markdown(g, res, res_open, sims, scenario, t, preset, profile,
                               chosen=(opt["chosen"] if opt else None))
    st.download_button("Download SITREP (.md)", sitrep, file_name=f"knock-on_sitrep_{C.step_label(t)}.md",
                       mime="text/markdown")
    with st.container(key="cz_sitrep"):
        st.markdown(sitrep)

with tab_tl:
    summ = pd.DataFrame(E.summary_by_step(g, res))
    left, right = st.columns([2, 3])
    with left:
        st.markdown("**Assets down by sector over time**")
        long = summ.melt(id_vars=["step", "hours"], value_vars=C.SECTORS, var_name="sector", value_name="assets down")
        order = [C.step_label(h) for h in C.TIME_STEPS_H]
        chart = alt.Chart(long).mark_bar().encode(
            x=alt.X("step:N", sort=order, title=None),
            y=alt.Y("assets down:Q", stack=True),
            color=alt.Color("sector:N", scale=alt.Scale(
                domain=C.SECTORS,
                range=[f"rgb({c[0]},{c[1]},{c[2]})" for c in (
                    C.ASSET_TYPES[next(k for k, v in C.ASSET_TYPES.items() if v["sector"] == s_)]["color"] for s_ in C.SECTORS)])),
            tooltip=["step", "sector", "assets down"]).properties(height=260)
        S.chart(chart)
        S.table(summ[["step", "down", "on_backup", "impact"]])
    with right:
        ev = [e for e in E.timeline_events(g, res) if e["hours"] <= t]
        st.markdown(f"**What happens, step by step (up to {C.step_label(t)})**")
        if ev:
            S.table(pd.DataFrame(ev)[["when", "sector", "event", "areas"]], height=460)
        else:
            st.info("No cascade within this window.")
        st.download_button("Export as tabletop-exercise injects (.md)",
                           E.injects_markdown(g, res, scenario or "scenario"),
                           file_name="knock-on_injects.md", mime="text/markdown")

with tab_h:
    if not opt:
        st.info("Set an intervention budget > 0 in the sidebar.")
    else:
        b_ih, a_ih = opt["base_ih"], opt["after_ih"]
        k = st.columns(3)
        k[0].metric("Impact-hours before", f"{b_ih / 1e6:,.1f} M")
        k[1].metric("Impact-hours after", f"{a_ih / 1e6:,.1f} M", delta=f"{-(b_ih - a_ih) / 1e6:,.1f} M",
                    delta_color="inverse")
        k[2].metric("Reduction", f"{(1 - a_ih / b_ih) * 100 if b_ih else 0:.0f}%")
        fine = [0, 0.25, 0.5, 1, 2, 3, 4, 6, 8, 12, 16, 24, 36, 48, 72]
        curve = pd.DataFrame({"hours": fine,
                              "before": [E.impact_at(g, opt["base"], h) for h in fine],
                              "after hardening": [E.impact_at(g, opt["after"], h) for h in fine]}).set_index("hours")
        S.line_chart(curve, "hours since trigger", "impact score", 260, colors=("#FF375F", "#30D158"))
        st.markdown(f"**Greedy plan ({len(opt['chosen'])} of {budget} interventions used)**: each step picks the "
                    "action that removes the most impact-hours for this scenario.")
        if opt["chosen"]:
            S.table(pd.DataFrame([{"#": i + 1, "action": c_["action"], "impact-hours saved": f"{c_['saved_impact_hours']:,}"}
                                  for i, c_ in enumerate(opt["chosen"])]))
        else:
            st.info("No single intervention reduces impact further for this scenario.")
        st.caption("Interventions: extend backup by "
                   f"{C.HARDEN_EXTRA_BACKUP_H}h (batteries, fuel, storage), or add a second feed from the next-nearest "
                   "provider of the same kind (inferred). Tick 'Show the hardened network' in the sidebar to see it on the map.")

with tab_rt:
    st.markdown("**Are the city's linked services robust to random failures but fragile to targeted loss?** "
                "Impact-hours when k substations fail at random (mean of 20 draws, any tier) versus the k upstream "
                "substations with the greatest modelled reach. Aggregate only: no sites are listed.")
    rvt = pd.DataFrame(run_rvt(profile, restore_h)).set_index("k")
    S.line_chart(rvt / 1e6, "k substations lost", "impact-hours (M)", 300,
                 colors=[{"random failures": "#778DA9"}.get(c_, "#FF375F") for c_ in rvt.columns])
    ratio = rvt["targeted (max reach)"].iloc[2] / max(rvt["random failures"].iloc[2], 1)
    st.caption(f"At k=3, loss of high-reach nodes is ~{ratio:,.0f}x worse than random loss: resilience spend should "
               "follow dependency reach, not asset count.")

with tab_ctx:
    l_, r_ = st.columns(2)
    with l_:
        st.markdown(f"**Storm outlook, Manchester gusts (Open-Meteo, source: {gust_src})**")
        if gust_data:
            gdf = pd.DataFrame({"time": pd.to_datetime(gust_data["time"]), "gust km/h": gust_data["gust"]})
            top = max(C.GUST_THRESHOLD_KMH, max_gust) * 1.1
            gl = alt.Chart(gdf).mark_line(color="#778DA9").encode(
                x=alt.X("time:T", title=None), y=alt.Y("gust km/h:Q", scale=alt.Scale(domain=[0, top])))
            rule = alt.Chart(pd.DataFrame({"y": [C.GUST_THRESHOLD_KMH]})).mark_rule(color="#ff5050", strokeDash=[6, 4]).encode(y="y:Q")
            S.chart((gl + rule).properties(height=240))
            hrs = sum(1 for x in gust_data["gust"] if x >= C.GUST_THRESHOLD_KMH)
            st.caption(f"Max gust {max_gust:.0f} km/h; {hrs} h at or above the illustrative "
                       f"{C.GUST_THRESHOLD_KMH} km/h overhead-line threshold. "
                       + ("Overhead lines are highlighted red on the map." if storm else "No line-risk flag."))
        else:
            st.info("No gust data available.")
    with r_:
        fq, fsrc, fts = feed("freq", live)
        st.markdown(f"**GB system frequency (Elexon BMRS FREQ, source: {fsrc})**")
        if fq:
            fdf = pd.DataFrame(fq)
            fdf["t"] = pd.to_datetime(fdf["t"])
            st.metric("Latest", f"{fdf['f'].iloc[-1]:.3f} Hz", help="Statutory range 49.5 to 50.5 Hz")
            lo, hi = min(49.5, fdf["f"].min()), max(50.5, fdf["f"].max())
            fl = alt.Chart(fdf).mark_line(color="#778DA9").encode(
                x=alt.X("t:T", title=None), y=alt.Y("f:Q", title="Hz", scale=alt.Scale(domain=[lo, hi])))
            band = alt.Chart(pd.DataFrame({"y": [49.5, 50.5]})).mark_rule(color="#ff5050", strokeDash=[6, 4]).encode(y="y:Q")
            S.chart((fl + band).properties(height=200))
            st.caption(f"Last 30 min, fetched {fts}. Context only: national frequency events are the trigger for "
                       "low-frequency demand disconnection, a real-world cascade path (9 Aug 2019: 48.8 Hz, 1.15m customers shed; Ofgem 2020). Dashed = statutory 49.5-50.5 Hz.")
        else:
            st.info("No frequency data available.")

with tab_model:
    bk = pd.DataFrame([{"asset type": C.ASSET_TYPES[t]["label"], "input": k_, "low h": v[0], "typical h": v[1],
                        "high h": v[2], "grade": v[4], "source": v[3]}
                       for t, d in C.BACKUP_TABLE.items() for k_, v in d.items()])
    dep = pd.DataFrame([{"asset type": C.ASSET_TYPES[t]["label"], "needs": k_,
                         "from nearest": ", ".join(C.ASSET_TYPES[p]["label"] for p in v[0]), "radius km": v[1]}
                        for t, d in C.DEPENDENCY_RULES.items() for k_, v in d.items()])
    first = {}
    for a_id, a_ in A.items():
        first.setdefault(a_["t"], a_id)
    wt = pd.DataFrame([{"asset type": C.ASSET_TYPES[t]["label"], "count": sum(1 for a in A.values() if a["t"] == t),
                        "people proxy": round(g.weights[first[t]] / v["criticality"]) if t in first else 0,
                        "criticality": v["criticality"]} for t, v in C.IMPACT.items()])
    st.markdown("Every parameter lives in `config.py`. **Backup clocks are sourced** where a source exists "
                "(grade A = government/regulator/standard, B = peer-reviewed/official industry, C = press/vendor); rows graded "
                "**ASSUMPTION** have no primary source. Dependencies and impact weights are **ILLUSTRATIVE**. "
                "Full source list with URLs: `docs/findings.md` section 2 (accessed 12 Dec 2026).")
    st.markdown("**Backup clocks (hours of autonomy after losing an input)**")
    S.table(bk, height=520)
    mh = sorted(g.hours(a_, "power") for a_ in A if A[a_]["t"] == "mobile_mast")
    if mh:
        st.caption(f"Mobile masts ({profile} profile): per-mast battery hours drawn deterministically from Ofcom's 2025 "
                   f"distribution (80% under 0.75h, 15% 1-6h, 5% 6-120h). Here: {sum(h < 1 for h in mh) / len(mh):.0%} "
                   f"under 1h, {sum(h >= 6 for h in mh) / len(mh):.0%} at 6h or more, median {mh[len(mh) // 2]:.2f}h.")
    st.markdown("**Outage-duration presets**")
    S.table(pd.DataFrame([{"preset": k_, "power restored at": (f"T+{v['restore_h']:g}h" if v["restore_h"] else "not within 72h"),
                           "basis": v["note"]} for k_, v in C.OUTAGE_PRESETS.items()]))
    st.caption("Restart lags after restoration: " + ", ".join(f"{C.ASSET_TYPES[k_]['label']} {v}h" for k_, v in C.RESTART_LAG_H.items())
               + " (technician resets after 9 Aug 2019, Ofgem 2020; the duration is an ASSUMPTION).")
    a1, a2 = st.columns(2)
    a1.markdown("**Inferred dependency rules (ILLUSTRATIVE)**")
    with a1:
        S.table(dep, height=420)
    a2.markdown("**Assets and impact weights (ILLUSTRATIVE)**")
    with a2:
        S.table(wt, height=420)
    st.caption("Model logic: an asset needs every input kind; an input is lost when all its feeds are down; the asset "
               "then runs on backup and fails when that clock expires. If supply returns (duration preset) before a clock "
               "expires, that asset never fails; failed assets recover at restoration plus any restart lag. Failure times "
               "are exact (event queue), shown at T0, 15m, 1h, 2h, 4h, 8h, 24h, 72h. Impact-hours = sum of weight x hours "
               "down within 72h.")

st.divider()
st.caption(f"{C.ATTRIBUTION} Public data only; no target lists; "
           "card-payment clusters are synthetic.")
