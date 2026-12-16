"""Backtest: compare past forecasts with what the data shows really happened.

For many past start dates, forecast how long N tasks would take using only the
history before that date, then measure how long the next N delivered tasks
actually took.
"""

import numpy as np
import pandas as pd

from delivery_forecast.forecast import HorizonError, InsufficientHistoryError, forecast
from delivery_forecast.loader import delivered, weekly_throughput

MIN_FOLLOW_UP_WEEKS = 52  # only test start dates with this much later data

COLUMNS = [
    "project",
    "start",
    "target_weeks",
    "n_tasks",
    "p50_weeks",
    "p85_weeks",
    "actual_weeks",
    "status",
]


def actual_weeks(done_dates, start, n_tasks):
    """Weeks (counted from 1) until the n-th delivered task on or after start.

    Returns None if fewer than n_tasks were delivered after start.
    """
    start = pd.Timestamp(start).normalize()
    after = done_dates[done_dates >= start].sort_values()
    if len(after) < n_tasks:
        return None
    return int((after.iloc[n_tasks - 1] - start).days // 7) + 1


def _run_case(
    project,
    start,
    target_weeks,
    n_tasks,
    weekly,
    done_dates,
    last,
    n_simulations,
    max_weeks,
    seed,
):
    row = dict.fromkeys(COLUMNS, np.nan)
    row.update(
        project=project, start=start, target_weeks=target_weeks, n_tasks=n_tasks
    )
    try:
        result = forecast(
            weekly,
            n_tasks,
            start,
            n_simulations=n_simulations,
            seed=seed,
            max_weeks=max_weeks,
        )
    except InsufficientHistoryError:
        row["status"] = "refused"
        return row
    except HorizonError:
        row["status"] = "too_far"
        return row

    row["p50_weeks"] = result.p50_weeks
    row["p85_weeks"] = result.p85_weeks
    actual = actual_weeks(done_dates, start, n_tasks)
    if actual is None:
        available = int((last - start).days // 7)
        if result.p85_weeks > available:
            row["status"] = "skipped"  # the data ends before the outcome is known
            return row
        actual = np.inf  # not finished within the data, later than the forecast
    row["actual_weeks"] = actual
    row["status"] = "forecast"
    return row


def backtest_project(
    df,
    project,
    target_weeks=(4, 12, 26),
    step_weeks=4,
    history_weeks=26,
    n_simulations=2000,
    max_weeks=104,
):
    """Run forecasts from many past start dates and record what really happened."""
    done_dates = delivered(df)["Resolved"]
    first = done_dates.min().normalize()
    last = done_dates.max().normalize()
    start = first + pd.Timedelta(weeks=history_weeks)
    latest_start = last - pd.Timedelta(weeks=MIN_FOLLOW_UP_WEEKS)

    rows = []
    seed = 0
    while start <= latest_start:
        weekly = weekly_throughput(
            df, start - pd.Timedelta(weeks=history_weeks), start
        )
        pace = float(weekly.mean())
        for target in target_weeks:
            seed += 1
            n_tasks = max(1, round(pace * target))
            rows.append(
                _run_case(
                    project,
                    start,
                    target,
                    n_tasks,
                    weekly,
                    done_dates,
                    last,
                    n_simulations,
                    max_weeks,
                    seed,
                )
            )
        start += pd.Timedelta(weeks=step_weeks)
    return pd.DataFrame(rows, columns=COLUMNS)


def summarise(cases):
    """Per project and target: how often the real outcome fell inside the forecast."""
    rows = []
    for (project, target), group in cases.groupby(["project", "target_weeks"]):
        scored = group[group["status"] == "forecast"]
        row = {
            "project": project,
            "target_weeks": int(target),
            "forecasts": len(scored),
            "refused": int(group["status"].isin(["refused", "too_far"]).sum()),
            "skipped": int((group["status"] == "skipped").sum()),
            "within_p50": np.nan,
            "within_p85": np.nan,
            "median_error_weeks": np.nan,
        }
        if len(scored):
            row["within_p50"] = round(
                float((scored["actual_weeks"] <= scored["p50_weeks"]).mean()), 2
            )
            row["within_p85"] = round(
                float((scored["actual_weeks"] <= scored["p85_weeks"]).mean()), 2
            )
            finished = scored[np.isfinite(scored["actual_weeks"])]
            if len(finished):
                row["median_error_weeks"] = float(
                    (finished["actual_weeks"] - finished["p50_weeks"]).median()
                )
        rows.append(row)
    return pd.DataFrame(rows)
