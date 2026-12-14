import pandas as pd
import pytest

from delivery_forecast.loader import (
    DataFormatError,
    delivered,
    load_project,
    weekly_throughput,
)

HEADER = "Issue key,Issue Type,Status,Project key,Project name,Project type,Resolution,Created,Resolved\n"


def write_csv(tmp_path, rows):
    path = tmp_path / "TEST.csv"
    path.write_text(HEADER + "\n".join(rows) + "\n")
    return path


def row(key, resolution, resolved):
    return f"T-{key},Bug,Resolved,T,Test,software,{resolution},01/12/2019 09:00,{resolved}"


def test_dates_are_read_day_first(tmp_path):
    path = write_csv(tmp_path, [row(1, "Done", "03/10/2023 16:23")])
    df = load_project(path)
    assert df["Resolved"].iloc[0] == pd.Timestamp(2023, 10, 3, 16, 23)


def test_missing_column_raises_clear_error(tmp_path):
    path = tmp_path / "BAD.csv"
    path.write_text("Issue key,Created\nT-1,01/01/2020 10:00\n")
    with pytest.raises(DataFormatError):
        load_project(path)


def test_only_done_counts_as_delivered(tmp_path):
    path = write_csv(
        tmp_path,
        [
            row(1, "Done", "07/01/2020 10:00"),
            row(2, "Duplicate", "07/01/2020 11:00"),
            row(3, "Won't Do", "07/01/2020 12:00"),
        ],
    )
    df = delivered(load_project(path))
    assert list(df["Issue key"]) == ["T-1"]


def test_weekly_throughput_includes_empty_weeks_and_ignores_outside_window(tmp_path):
    # Window: Mon 6 Jan 2020 to Mon 27 Jan 2020 = 3 weeks.
    path = write_csv(
        tmp_path,
        [
            row(1, "Done", "07/01/2020 10:00"),       # week 0
            row(2, "Done", "08/01/2020 10:00"),       # week 0
            row(3, "Duplicate", "14/01/2020 10:00"),  # not delivered
            row(4, "Done", "22/01/2020 10:00"),       # week 2
            row(5, "Done", "02/01/2020 10:00"),       # before the window
            row(6, "Done", "28/01/2020 10:00"),       # after the window (the future)
        ],
    )
    df = load_project(path)
    series = weekly_throughput(df, "2020-01-06", "2020-01-27")
    assert list(series) == [2, 0, 1]


def test_period_shorter_than_one_week_is_rejected(tmp_path):
    path = write_csv(tmp_path, [row(1, "Done", "07/01/2020 10:00")])
    df = load_project(path)
    with pytest.raises(ValueError):
        weekly_throughput(df, "2020-01-06", "2020-01-10")
