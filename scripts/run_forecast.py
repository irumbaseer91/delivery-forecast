import sys

sys.path.insert(0, "src")

from delivery_forecast.forecast import (
    HorizonError,
    InsufficientHistoryError,
    forecast_project,
)

project, start, n_tasks = sys.argv[1], sys.argv[2], int(sys.argv[3])
try:
    r = forecast_project(f"data/{project}.csv", start, n_tasks, seed=42)
except (InsufficientHistoryError, HorizonError) as error:
    print("No forecast:", error)
else:
    print(f"{project}: {n_tasks} tasks starting {r.start.date()}")
    print(f"Recent pace: {r.mean_per_week:.1f} tasks per week")
    print(f"50% chance done within {r.p50_weeks} weeks (by {r.p50_date.date()})")
    print(f"85% chance done within {r.p85_weeks} weeks (by {r.p85_date.date()})")
