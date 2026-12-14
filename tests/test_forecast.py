from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from delivery_forecast.forecast import (
    HorizonError,
    InsufficientHistoryError,
    check_history,
    forecast,
    forecast_project,
)

DATA = Path(__file__).resolve().parent.parent / "data"
REALISTIC = [14, 3, 12, 0, 9, 15, 4, 11, 8, 6, 13, 10]


def test_guard_rejects_empty_history():
    with pytest.raises(InsufficientHistoryError):
        check_history([0] * 26)


def test_guard_rejects_too_few_deliveries():
    with pytest.raises(InsufficientHistoryError):
        check_history([1] * 8)  # 8 active weeks but only 8 tasks


def test_guard_rejects_too_few_active_weeks():
    with pytest.raises(InsufficientHistoryError):
        check_history([3] * 7 + [0] * 19)  # 21 tasks but only 7 active weeks


def test_guard_accepts_enough_history():
    check_history([2] * 8)  # 16 tasks in 8 active weeks: exactly at the limit


def test_constant_pace_gives_exact_answer():
    result = forecast([10] * 10, 50, "2020-01-01", n_simulations=500, seed=1)
    assert result.p50_weeks == 5
    assert result.p85_weeks == 5


def test_remainder_rounds_up_to_whole_weeks():
    result = forecast([10] * 10, 55, "2020-01-01", n_simulations=500, seed=1)
    assert result.p50_weeks == 6


def test_p85_is_not_earlier_than_p50():
    result = forecast(REALISTIC, 60, "2020-01-01", seed=42)
    assert result.p85_weeks >= result.p50_weeks
    assert result.p85_date >= result.p50_date


def test_same_seed_gives_same_result():
    a = forecast(REALISTIC, 60, "2020-01-01", seed=7)
    b = forecast(REALISTIC, 60, "2020-01-01", seed=7)
    assert (a.p50_weeks, a.p85_weeks) == (b.p50_weeks, b.p85_weeks)
    assert np.array_equal(a.simulated_weeks, b.simulated_weeks)


def test_more_tasks_never_finish_earlier():
    small = forecast(REALISTIC, 50, "2020-01-01", seed=3)
    large = forecast(REALISTIC, 100, "2020-01-01", seed=3)
    assert large.p50_weeks >= small.p50_weeks
    assert large.p85_weeks >= small.p85_weeks


def test_dates_follow_weeks():
    result = forecast([10] * 10, 50, "2020-01-01", n_simulations=100, seed=1)
    assert result.p50_date == pd.Timestamp("2020-01-01") + pd.Timedelta(weeks=5)


def test_forecast_beyond_horizon_raises():
    with pytest.raises(HorizonError):
        forecast([1] * 10, 100_000, "2020-01-01", n_simulations=100, max_weeks=20)


def test_zero_tasks_rejected():
    with pytest.raises(ValueError):
        forecast(REALISTIC, 0, "2020-01-01")


@pytest.mark.skipif(not (DATA / "ISPN.csv").exists(), reason="sample data missing")
def test_real_busy_project_gives_plausible_forecast():
    # ISPN delivered about 20 tasks a week in 2014, so 100 tasks is roughly 5 weeks.
    result = forecast_project(DATA / "ISPN.csv", "2015-01-01", 100, seed=1)
    assert 3 <= result.p50_weeks <= 10
    assert result.p85_weeks >= result.p50_weeks


@pytest.mark.skipif(not (DATA / "AESH.csv").exists(), reason="sample data missing")
def test_real_inactive_project_is_refused():
    with pytest.raises(InsufficientHistoryError):
        forecast_project(DATA / "AESH.csv", "2021-01-01", 20, seed=1)
