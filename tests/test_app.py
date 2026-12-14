from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_runs_with_default_inputs():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert not at.exception
    assert len(at.metric) == 2


def test_app_warns_instead_of_forecasting_for_inactive_project():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    at.selectbox[0].set_value("AESH")
    at.date_input[0].set_value(date(2021, 1, 1))
    at.run()
    assert not at.exception
    assert len(at.warning) == 1
    assert len(at.metric) == 0
