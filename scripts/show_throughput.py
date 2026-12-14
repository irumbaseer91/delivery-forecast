import sys

sys.path.insert(0, "src")

import pandas as pd

from delivery_forecast.loader import load_project, weekly_throughput

project, start = sys.argv[1], sys.argv[2]
weeks = int(sys.argv[3]) if len(sys.argv) > 3 else 26

start_ts = pd.Timestamp(start)
df = load_project(f"data/{project}.csv")
series = weekly_throughput(df, start_ts - pd.Timedelta(weeks=weeks), start_ts)

print(f"{project}: the {weeks} weeks before {start_ts.date()}")
print("Total delivered:", int(series.sum()))
print("Mean per week:  ", round(series.mean(), 1))
print("Median per week:", series.median())
print("Min / Max:      ", series.min(), "/", series.max())
print("Weeks with zero deliveries:", int((series == 0).sum()))
print("Last 10 weeks:  ", list(series.tail(10)))
