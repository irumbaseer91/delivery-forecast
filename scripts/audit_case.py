import sys

sys.path.insert(0, "src")

import pandas as pd

from delivery_forecast.forecast import forecast
from delivery_forecast.loader import delivered, load_project, weekly_throughput

project, start = sys.argv[1], sys.argv[2]
n_tasks = int(sys.argv[3])
weeks = int(sys.argv[4]) if len(sys.argv) > 4 else 26

start_ts = pd.Timestamp(start)
window_start = start_ts - pd.Timedelta(weeks=weeks)
cols = ["Issue key", "Resolution", "Created", "Resolved"]

df = load_project(f"data/{project}.csv")
weekly = weekly_throughput(df, window_start, start_ts)

print(f"HISTORY WINDOW: {window_start.date()} up to (not including) {start_ts.date()}")
print()
print("1. Weekly table the forecast uses:")
print(weekly.to_string())
print("Total:", int(weekly.sum()))

done = delivered(df)
in_window = done[(done["Resolved"] >= window_start) & (done["Resolved"] < start_ts)]
print()
print("2. Raw CSV rows counted ('Done' and resolved inside the window):", len(in_window))
print("   Same as the weekly total?", len(in_window) == int(weekly.sum()))
print("   Latest three of those rows:")
print(in_window.sort_values("Resolved")[cols].tail(3).to_string(index=False))

not_done = df[
    df["Resolved"].between(window_start, start_ts, inclusive="left")
    & (df["Resolution"] != "Done")
]
print()
print("3. Closed in the window but NOT 'Done' (ignored):", len(not_done))
print(not_done["Resolution"].value_counts().to_string())

future = done[done["Resolved"] >= start_ts].sort_values("Resolved")
print()
print("4. Rows in the file resolved on/after the start date (never shown to the forecast):", len(future))
print(future[cols].head(3).to_string(index=False))

truncated = df[~(df["Resolved"] >= start_ts)]
print()
print("5. LEAKAGE PROOF: delete every row resolved on/after the start date")
print("   Rows removed:", len(df) - len(truncated))
weekly_cut = weekly_throughput(truncated, window_start, start_ts)
print("   Weekly table identical?", weekly.equals(weekly_cut))
a = forecast(weekly, n_tasks, start_ts, seed=42)
b = forecast(weekly_cut, n_tasks, start_ts, seed=42)
print("   Forecast with all data:      ", a.p50_weeks, a.p85_weeks)
print("   Forecast with future removed:", b.p50_weeks, b.p85_weeks)
