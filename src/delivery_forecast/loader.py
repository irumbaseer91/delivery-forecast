"""Load Red Hat Jira process data and count delivered tasks per week."""

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = [
    "Issue key",
    "Issue Type",
    "Status",
    "Resolution",
    "Created",
    "Resolved",
]
DATE_FORMAT = "%d/%m/%Y %H:%M"  # day first, as in the source files


class DataFormatError(ValueError):
    """Raised when a CSV file does not have the expected columns."""


def load_project(path):
    """Read one project CSV and parse its dates (day/month/year)."""
    df = pd.read_csv(Path(path))
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DataFormatError(f"{path}: missing required columns {missing}")
    df = df[REQUIRED_COLUMNS].copy()
    for col in ("Created", "Resolved"):
        df[col] = pd.to_datetime(df[col], format=DATE_FORMAT, errors="coerce")
    return df


def delivered(df):
    """Keep only genuinely delivered tasks: resolution 'Done' with a resolved date.

    Won't Do, Obsolete, Duplicate and Cannot Reproduce are closed without
    delivering anything, so they are excluded.
    """
    return df[(df["Resolution"] == "Done") & df["Resolved"].notna()]


def weekly_throughput(df, start, end):
    """Count delivered tasks per 7-day week between start (inclusive) and end.

    Weeks are anchored to `start`. Only full weeks are counted, weeks with
    no deliveries appear as 0, and nothing resolved on or after the end of
    the last full week is used, so the forecast never sees the future.
    """
    start = pd.Timestamp(start).normalize()
    end = pd.Timestamp(end).normalize()
    n_weeks = (end - start).days // 7
    if n_weeks <= 0:
        raise ValueError("The period must cover at least one full week.")
    window_end = start + pd.Timedelta(weeks=n_weeks)

    done = delivered(df)
    in_window = done[(done["Resolved"] >= start) & (done["Resolved"] < window_end)]
    week_number = (in_window["Resolved"] - start).dt.days // 7
    counts = week_number.value_counts().reindex(range(n_weeks), fill_value=0)

    week_starts = [start + pd.Timedelta(weeks=i) for i in range(n_weeks)]
    return pd.Series(counts.sort_index().to_numpy(), index=week_starts, name="delivered")


def list_projects(data_dir):
    """Names of the project CSV files in a folder, sorted (without .csv)."""
    return sorted(p.stem for p in Path(data_dir).glob("*.csv"))
