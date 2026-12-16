import sys

sys.path.insert(0, "src")

import pandas as pd

from delivery_forecast.loader import delivered, load_project

df = load_project("data/ISPN.csv")
dates = delivered(df)["Resolved"].sort_values()

start = pd.Timestamp("2015-01-01")
after = dates[dates >= start]

print("Forecast said: 50% within 6 weeks, 85% within 7 weeks")
print("Date the 100th task was actually delivered:", after.iloc[99].date())
print("Actual weeks after the start:", (after.iloc[99] - start).days / 7)
