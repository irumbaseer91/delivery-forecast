from pathlib import Path

import pandas as pd

from delivery_forecast.backtest import backtest_project, summarise
from delivery_forecast.loader import list_projects, load_project

data_dir = Path("data")
frames = []
for name in list_projects(data_dir):
    print("Backtesting", name, "...", flush=True)
    frames.append(backtest_project(load_project(data_dir / f"{name}.csv"), name))
cases = pd.concat(frames, ignore_index=True)

pd.set_option("display.width", 200)
print()
print(summarise(cases).to_string(index=False))
print()
print("All projects together:")
print(summarise(cases.assign(project="ALL")).to_string(index=False))

Path("docs").mkdir(exist_ok=True)
cases.to_csv("docs/backtest_cases.csv", index=False)
print()
print("Saved every case to docs/backtest_cases.csv")
