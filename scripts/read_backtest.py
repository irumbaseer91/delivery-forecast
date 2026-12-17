import pandas as pd

cases = pd.read_csv("docs/backtest_cases.csv", parse_dates=["start"])
f = cases[cases["status"] == "forecast"].copy()


def verdict(row):
    if row["actual_weeks"] <= row["p50_weeks"]:
        return "inside 50%"
    if row["actual_weeks"] <= row["p85_weeks"]:
        return "inside 85%"
    return "LATER than 85%"


f["verdict"] = f.apply(verdict, axis=1)
pd.set_option("display.width", 200)
print(f.groupby(["project", "verdict"]).size().unstack(fill_value=0))
print()
print(f[f["project"] == "ISPN"].sample(10, random_state=1).sort_values("start").to_string(index=False))
