import sys
from pathlib import Path

import pandas as pd

folder = Path(sys.argv[1])
rows = []
for f in folder.glob("*.csv"):
    try:
        df = pd.read_csv(f)
        res = pd.to_datetime(df["Resolved"], format="%d/%m/%Y %H:%M", errors="coerce")
        done = res[df["Resolution"] == "Done"].dropna()
        if len(done) < 100:
            continue
        active = done.dt.to_period("M").nunique()
        span = (done.max().to_period("M") - done.min().to_period("M")).n + 1
        rows.append({
            "file": f.name,
            "done": len(done),
            "first": done.min().date(),
            "last": done.max().date(),
            "active_months": active,
            "span_months": span,
            "steadiness": round(active / span, 2),
        })
    except (KeyError, ValueError, pd.errors.ParserError) as e:
        print("Skipped", f.name, e)

out = pd.DataFrame(rows).sort_values("active_months", ascending=False)
print(out.head(15).to_string(index=False))
