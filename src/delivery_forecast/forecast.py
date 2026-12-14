"""Monte Carlo forecast: when will N more tasks be finished?"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from delivery_forecast.loader import load_project, weekly_throughput

MIN_DELIVERED = 10  # at least this many delivered tasks in the history window
MIN_ACTIVE_WEEKS = 8  # at least this many weeks with some delivery
DEFAULT_SIMULATIONS = 10_000
DEFAULT_MAX_WEEKS = 260  # about 5 years; forecasts beyond this are not meaningful


class InsufficientHistoryError(ValueError):
    """Raised when the recent history is too thin for a trustworthy forecast."""


class HorizonError(ValueError):
    """Raised when the forecast would run beyond the maximum horizon."""


@dataclass(frozen=True, eq=False)
class ForecastResult:
    start: pd.Timestamp
    n_tasks: int
    history_weeks: int
    mean_per_week: float
    p50_weeks: int
    p85_weeks: int
    p50_date: pd.Timestamp
    p85_date: pd.Timestamp
    simulated_weeks: np.ndarray  # one finishing time (in weeks) per simulation


def check_history(weekly):
    """Refuse to forecast from a history that is too thin."""
    weekly = np.asarray(weekly)
    total = int(weekly.sum())
    active = int((weekly > 0).sum())
    if total < MIN_DELIVERED or active < MIN_ACTIVE_WEEKS:
        raise InsufficientHistoryError(
            f"Not enough recent history: {total} delivered tasks in {active} "
            f"active weeks. At least {MIN_DELIVERED} delivered tasks and "
            f"{MIN_ACTIVE_WEEKS} active weeks are required."
        )


def simulate_weeks(
    weekly,
    n_tasks,
    n_simulations=DEFAULT_SIMULATIONS,
    seed=None,
    max_weeks=DEFAULT_MAX_WEEKS,
):
    """Simulate how many weeks it takes to deliver n_tasks.

    Each simulated week is a random draw from the real weekly history.
    Runs that do not finish within max_weeks are returned as infinity.
    """
    rng = np.random.default_rng(seed)
    weekly = np.asarray(weekly, dtype=np.int64)
    picks = weekly[rng.integers(0, len(weekly), size=(n_simulations, max_weeks))]
    reached = picks.cumsum(axis=1) >= n_tasks
    return np.where(reached.any(axis=1), reached.argmax(axis=1) + 1, np.inf)


def forecast(
    weekly,
    n_tasks,
    start,
    n_simulations=DEFAULT_SIMULATIONS,
    seed=None,
    max_weeks=DEFAULT_MAX_WEEKS,
):
    """Forecast the finishing time for n_tasks from a weekly delivery history."""
    if n_tasks <= 0:
        raise ValueError("The number of tasks must be at least 1.")
    weekly = np.asarray(weekly, dtype=np.int64)
    check_history(weekly)

    weeks = simulate_weeks(weekly, n_tasks, n_simulations, seed, max_weeks)
    p50, p85 = np.quantile(weeks, [0.5, 0.85], method="higher")
    if np.isinf(p85):
        raise HorizonError(
            f"At the recent pace, {n_tasks} tasks would take more than "
            f"{max_weeks} weeks, so no meaningful forecast is given."
        )

    start = pd.Timestamp(start).normalize()
    return ForecastResult(
        start=start,
        n_tasks=n_tasks,
        history_weeks=len(weekly),
        mean_per_week=float(weekly.mean()),
        p50_weeks=int(p50),
        p85_weeks=int(p85),
        p50_date=start + pd.Timedelta(weeks=int(p50)),
        p85_date=start + pd.Timedelta(weeks=int(p85)),
        simulated_weeks=weeks,
    )


def forecast_project(
    csv_path,
    start,
    n_tasks,
    history_weeks=26,
    n_simulations=DEFAULT_SIMULATIONS,
    seed=None,
):
    """Load a project file and forecast from the weeks before `start`."""
    start_ts = pd.Timestamp(start).normalize()
    df = load_project(csv_path)
    weekly = weekly_throughput(
        df, start_ts - pd.Timedelta(weeks=history_weeks), start_ts
    )
    return forecast(weekly, n_tasks, start_ts, n_simulations, seed)


def cumulative_probability(result):
    """Chance of being finished by each week-end date, for charting."""
    weeks = result.simulated_weeks
    finite = np.sort(weeks[np.isfinite(weeks)])
    steps = np.arange(1, int(finite.max()) + 1)
    shares = np.searchsorted(finite, steps, side="right") / len(weeks)
    dates = [result.start + pd.Timedelta(weeks=int(w)) for w in steps]
    return pd.Series(shares, index=pd.DatetimeIndex(dates), name="chance_done")
