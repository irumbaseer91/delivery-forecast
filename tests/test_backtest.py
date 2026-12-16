import pandas as pd

from delivery_forecast.backtest import actual_weeks, backtest_project, summarise


def steady_project(weeks=200, per_week=10):
    """Ten tasks delivered every Monday for 200 weeks."""
    monday = pd.Timestamp("2018-01-01")
    resolved = [
        monday + pd.Timedelta(weeks=w) for w in range(weeks) for _ in range(per_week)
    ]
    return pd.DataFrame(
        {
            "Issue key": [f"T-{i}" for i in range(len(resolved))],
            "Issue Type": "Bug",
            "Status": "Resolved",
            "Resolution": "Done",
            "Created": monday,
            "Resolved": resolved,
        }
    )


def sparse_project():
    """One task every 20 weeks: far too little history to forecast."""
    monday = pd.Timestamp("2018-01-01")
    resolved = [monday + pd.Timedelta(weeks=20 * i) for i in range(12)]
    return pd.DataFrame(
        {
            "Issue key": [f"T-{i}" for i in range(len(resolved))],
            "Issue Type": "Bug",
            "Status": "Resolved",
            "Resolution": "Done",
            "Created": monday,
            "Resolved": resolved,
        }
    )


DONE = pd.Series(
    pd.to_datetime(["2020-01-02", "2020-01-07", "2020-01-08", "2020-01-14"])
)


def test_actual_weeks_counts_from_start_and_ignores_earlier_tasks():
    assert actual_weeks(DONE, "2020-01-06", 1) == 1  # 7 Jan, 1 day after start
    assert actual_weeks(DONE, "2020-01-06", 2) == 1  # 8 Jan, 2 days after start
    assert actual_weeks(DONE, "2020-01-06", 3) == 2  # 14 Jan, 8 days after start
    assert actual_weeks(DONE, "2020-01-06", 4) is None  # 2 Jan is before the start


def test_actual_weeks_boundary_between_weeks():
    done = pd.Series(pd.to_datetime(["2020-01-13"]))  # exactly 7 days after start
    assert actual_weeks(done, "2020-01-06", 1) == 2


def test_backtest_of_a_perfectly_steady_team_is_always_right():
    cases = backtest_project(steady_project(), "STEADY", n_simulations=200)
    assert len(cases) > 0
    assert (cases["status"] == "forecast").all()
    summary = summarise(cases)
    assert (summary["within_p50"] == 1.0).all()
    assert (summary["within_p85"] == 1.0).all()


def test_backtest_records_refusals_when_history_is_too_thin():
    cases = backtest_project(sparse_project(), "SPARSE", n_simulations=200)
    assert len(cases) > 0
    assert (cases["status"] == "refused").all()
    summary = summarise(cases)
    assert (summary["forecasts"] == 0).all()
    assert summary["within_p85"].isna().all()
