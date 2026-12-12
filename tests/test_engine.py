import engine as E


def tiny():
    """TS -> PS -> DS1 / DS2; mast on DS1 (2h battery) + EX backhaul; EX on DS2 (24h);
    hospital on DS1 with alt feed DS2 available."""
    assets = {
        "TS": {"t": "sub_transmission", "lat": 0, "lon": 0, "area": "A", "deps": {}, "alt": {}},
        "PS": {"t": "sub_primary", "lat": 0, "lon": 0, "area": "A", "deps": {"power": ["TS"]}, "alt": {}},
        "PS2": {"t": "sub_primary", "lat": 0, "lon": 0, "area": "A", "deps": {"power": ["TS"]}, "alt": {}},
        "DS1": {"t": "sub_distribution", "lat": 0, "lon": 0, "area": "A", "deps": {"power": ["PS"]}, "alt": {"power": "PS2"}},
        "DS2": {"t": "sub_distribution", "lat": 0, "lon": 0, "area": "B", "deps": {"power": ["PS2"]}, "alt": {}},
        "MM": {"t": "mobile_mast", "lat": 0, "lon": 0, "area": "A", "deps": {"power": ["DS1"], "backhaul": ["EX"]}, "alt": {}},
        "EX": {"t": "exchange", "lat": 0, "lon": 0, "area": "B", "deps": {"power": ["DS2"]}, "alt": {}},
        "HO": {"t": "hospital", "lat": 0, "lon": 0, "area": "A", "deps": {"power": ["DS1"]}, "alt": {"power": "DS2"}},
    }
    backup = {"sub_primary": {"power": 0}, "sub_distribution": {"power": 0}, "mobile_mast": {"power": 2, "backhaul": 0},
              "exchange": {"power": 24}, "hospital": {"power": 6}}
    weights = {k: 1.0 for k in assets}
    weights["HO"] = 100.0
    return E.Graph(assets, weights=weights, backup=backup)


def test_backup_clock_respected():
    g = tiny()
    r = E.simulate(g, ["PS"])
    assert r.fail["PS"] == 0 and r.fail["DS1"] == 0
    assert r.fail["MM"] == 2            # battery clock
    assert r.fail["HO"] == 6            # generator clock
    assert "MM" in r.backup_at(1) and "MM" not in r.down_at(1)
    assert "MM" in r.down_at(2)


def test_no_failure_without_dependency_loss():
    g = tiny()
    r = E.simulate(g, ["PS"])
    for untouched in ("TS", "PS2", "DS2", "EX"):
        assert untouched not in r.fail and untouched not in r.lost


def test_second_feed_prevents_failure():
    g = tiny()
    r = E.simulate(g, ["DS1"], {"feeds": {"HO": {"power": ["DS2"]}}})
    assert "HO" not in r.fail


def test_backhaul_cascade_and_earliest_clock():
    g = tiny()
    r = E.simulate(g, ["PS2"])          # DS2 down -> EX on 24h -> MM loses backhaul at 24h, 0h clock
    assert r.fail["EX"] == 24 and r.fail["MM"] == 24
    r2 = E.simulate(g, ["TS"])          # both feeds: MM fails on power at 2h (earliest)
    assert r2.fail["MM"] == 2


def test_horizon_cut():
    g = tiny()
    r = E.simulate(g, ["PS2"], horizon=8)
    assert "EX" not in r.fail


def test_optimiser_reduces_impact():
    g = tiny()
    o = E.optimise(g, ["PS"], budget=2)
    assert o["after_ih"] < o["base_ih"]
    assert o["chosen"] and o["chosen"][0]["iv"][1] in ("DS1", "HO")


def test_impact_hours():
    g = tiny()
    r = E.simulate(g, ["DS2"])
    assert E.impact_hours(g, r) == (72 - 0) * 1 + (72 - 24) * 1 + (72 - 24) * 1  # DS2, EX, MM


def test_real_data_loads_and_is_consistent():
    g = E.load_graph()
    assert len(g.assets) > 1500
    types = {a["t"] for a in g.assets.values()}
    assert {"sub_transmission", "sub_primary", "sub_distribution", "hospital", "mobile_mast", "payments"} <= types
    for a in g.assets.values():
        for provs in a["deps"].values():
            assert all(p in g.assets for p in provs)
    assert all(a.get("synthetic") for a in g.assets.values() if a["t"] == "payments")
    assert len(E.load_lines()) > 100


def test_real_scenario_runs():
    g = E.load_graph()
    ts = next(a for a, x in g.assets.items() if x["t"] == "sub_transmission" and g.dependents.get(a))
    r = E.simulate(g, [ts])
    assert len(r.fail) > 1
    assert E.injects_markdown(g, r, "test").startswith("# Tabletop")


def test_restoration_stops_clocks_and_recovers():
    g = tiny()
    r = E.simulate(g, ["PS"], restore_h=1)      # mast battery 2h, hospital 6h: neither should fail
    assert "MM" not in r.fail and "HO" not in r.fail
    assert "DS1" in r.down_at(0.5) and "DS1" not in r.down_at(1)
    assert r.backup_at(1.5) == set()
    assert E.impact_hours(g, r) == 2 * 1.0       # PS and DS1 down for 1h each


def test_per_asset_override_beats_type_default():
    g = tiny()
    g.per_asset = {"MM": {"power": 0.5}}
    assert E.simulate(g, ["PS"]).fail["MM"] == 0.5


def test_mast_distribution_matches_ofcom_shape():
    g = E.load_graph()
    hs = [g.hours(a, "power") for a, x in g.assets.items() if x["t"] == "mobile_mast"]
    share_under_1h = sum(h < 1 for h in hs) / len(hs)
    assert 0.7 < share_under_1h < 0.9
    assert E.load_graph().per_asset == g.per_asset          # deterministic
    assert all(E.load_graph(profile="low").hours(a, "power") == 0 for a in g.per_asset)
    assert all(E.load_graph(profile="high").hours(a, "power") >= 1 for a in g.per_asset)


def test_every_backup_entry_has_source_and_grade():
    import config as C
    for t, d in C.BACKUP_TABLE.items():
        for k, v in d.items():
            assert len(v) == 5 and v[0] <= v[1] <= v[2] and v[3] and v[4], (t, k)


def test_decision_clock_deadlines_and_status():
    g = tiny()
    open_ = E.simulate(g, ["PS"])
    rows = {r["sector"]: r for r in E.decision_clock(g, open_)}
    assert rows["Telecoms"]["deadline_h"] == 2 and rows["Health"]["deadline_h"] == 6
    assert rows["Rail"]["status"] == "safe"
    early = E.simulate(g, ["PS"], restore_h=1)
    rows = {r["sector"]: r for r in E.decision_clock(g, open_, early)}
    assert rows["Telecoms"]["status"] == "beaten" and rows["Telecoms"]["prevented"] == 1
    late = E.simulate(g, ["PS"], restore_h=3)
    rows = {r["sector"]: r for r in E.decision_clock(g, open_, late)}
    assert rows["Telecoms"]["status"] == "missed" and rows["Health"]["status"] == "beaten"


def test_fmt_dur():
    assert E.fmt_dur(0) == "immediately" and E.fmt_dur(0.25) == "15 min"
    assert E.fmt_dur(11) == "11 h" and E.fmt_dur(200) == "8.3 days" and E.fmt_dur(None) == "beyond 72 h"


def test_sitrep_has_sections_and_phia():
    g = tiny()
    open_ = E.simulate(g, ["PS"])
    md = E.sitrep_markdown(g, open_, open_, {"typical": open_}, "test scenario", 1, "none", "typical",
                           produced="now")
    for part in ("EXERCISE ONLY", "## BLUF", "## Key judgements", "## Decision clock", "## Recommended actions",
                 "## Sources", "highly likely"):
        assert part in md
    assert "Telecoms at T+2h" in md   # next deadline after T+1h


def test_t_at():
    assert E.t_at(0) == "T0" and E.t_at(0.75) == "T+45m" and E.t_at(8.15) == "T+8.2h" and E.t_at(24) == "T+24h"


def test_story_steps_narrate_the_cascade():
    g = tiny()
    open_ = E.simulate(g, ["PS"])
    st = E.story_steps(g, open_, open_, steps=[0, 1, 2, 6])
    assert [s["chip"] for s in st] == ["T0 · TRIGGER", "T+1h", "T+2h", "T+6h", "SUMMARY"]
    assert st[1]["tone"] == "amber"                       # nothing new at T+1h, masts still on battery
    assert st[2]["head"] == "Phone masts go dark"          # mast battery (2h) runs out
    assert st[3]["head"] == "Hospitals start to fail"      # hospital generator (6h)
    restored = E.simulate(g, ["PS"], restore_h=1)
    st = E.story_steps(g, restored, open_, steps=[0, 1, 2])
    assert st[1]["head"] == "Power is back" and st[1]["tone"] == "green"
