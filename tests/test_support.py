import pandas as pd

from delivery_forecast.forecast import cumulative_probability, forecast
from delivery_forecast.loader import list_projects

REALISTIC = [14, 3, 12, 0, 9, 15, 4, 11, 8, 6, 13, 10]


def test_list_projects_returns_sorted_csv_names(tmp_path):
    (tmp_path / "B.csv").write_text("x")
    (tmp_path / "A.csv").write_text("x")
    (tmp_path / "notes.txt").write_text("x")
    assert list_projects(tmp_path) == ["A", "B"]


def test_cumulative_probability_for_constant_pace():
    result = forecast([10] * 10, 50, "2020-01-01", n_simulations=200, seed=1)
    series = cumulative_probability(result)
    assert len(series) == 5
    assert series.iloc[0] == 0.0
    assert series.iloc[-1] == 1.0
    assert series.index[0] == pd.Timestamp("2020-01-08")


def test_cumulative_probability_matches_the_headline_dates():
    result = forecast(REALISTIC, 60, "2020-01-01", seed=42)
    series = cumulative_probability(result)
    assert series.is_monotonic_increasing
    assert series.loc[result.p50_date] >= 0.5
    assert series.loc[result.p85_date] >= 0.85
