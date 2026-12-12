import os

from streamlit.testing.v1 import AppTest

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


def test_app_renders_offline(monkeypatch):
    monkeypatch.setenv("KNOCKON_OFFLINE", "1")
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    assert any("Assets down" in m.label for m in at.metric)
    at.sidebar.radio[0].set_value("Single substation").run()
    assert not at.exception
