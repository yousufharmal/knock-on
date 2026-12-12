import json
import os

import pytest

import feeds as F


def boom():
    raise ConnectionError("offline")


def test_live_success_writes_cache(tmp_path):
    data, src, _ = F.cached_fetch("x.json", lambda: {"v": 1}, cache_dir=str(tmp_path / "c"), sample_dir=str(tmp_path / "s"))
    assert src == "live" and data == {"v": 1}
    assert json.load(open(tmp_path / "c" / "x.json"))["data"] == {"v": 1}


def test_falls_back_to_cache_then_sample(tmp_path):
    c, s = tmp_path / "c", tmp_path / "s"
    os.makedirs(c)
    os.makedirs(s)
    (s / "x.json").write_text(json.dumps({"fetched": "sample", "data": {"v": "sample"}}))
    data, src, _ = F.cached_fetch("x.json", boom, cache_dir=str(c), sample_dir=str(s))
    assert (src, data) == ("sample", {"v": "sample"})
    (c / "x.json").write_text(json.dumps({"fetched": "t", "data": {"v": "cache"}}))
    data, src, _ = F.cached_fetch("x.json", boom, cache_dir=str(c), sample_dir=str(s))
    assert (src, data) == ("cache", {"v": "cache"})


def test_offline_env_skips_network(tmp_path, monkeypatch):
    monkeypatch.setenv("KNOCKON_OFFLINE", "1")
    called = []
    data, src, _ = F.cached_fetch("x.json", lambda: called.append(1), cache_dir=str(tmp_path), sample_dir=str(tmp_path))
    assert not called and src == "none" and data is None


def test_bundled_samples_present_offline(tmp_path):
    for name in ("floods.json", "gusts.json", "freq.json"):
        data, src, _ = F.cached_fetch(name, boom, cache_dir=str(tmp_path / "empty"))
        assert src == "sample" and data


def test_flood_polygon_selection():
    sq = {"type": "Polygon", "coordinates": [[[0, 0], [0.01, 0], [0.01, 0.01], [0, 0.01], [0, 0]]]}
    assets = {"in": {"t": "sub_primary", "lat": 0.005, "lon": 0.005},
              "near": {"t": "sub_primary", "lat": 0.005, "lon": 0.0115},   # ~170 m east
              "far": {"t": "sub_primary", "lat": 0.005, "lon": 0.05},
              "wrongtype": {"t": "hospital", "lat": 0.005, "lon": 0.005}}
    hit = F.assets_in_warnings(assets, [{"geometry": sq}], {"sub_primary"}, buffer_m=300)
    assert hit == {"in", "near"}
    assert F.assets_in_warnings(assets, [{"geometry": sq}], {"sub_primary"}, buffer_m=0) == {"in"}


@pytest.mark.parametrize("pc", ["", "XX", "NOT A POSTCODE AT ALL"])
def test_postcode_validation(pc):
    ll, msg = F.postcode_latlon(pc)
    assert ll is None
