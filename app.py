"""Streamlit web app: forecast when N more tasks will be finished."""

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from delivery_forecast.forecast import (
    HorizonError,
    InsufficientHistoryError,
    cumulative_probability,
    forecast,
)
from delivery_forecast.loader import (
    delivered,
    list_projects,
    load_project,
    weekly_throughput,
)

DATA_DIR = Path(__file__).resolve().parent / "data"


@st.cache_data
def get_project(name):
    return load_project(DATA_DIR / f"{name}.csv")


st.set_page_config(page_title="Delivery Forecast", layout="centered")
st.title("Delivery Forecast")
st.write(
    "When will a team finish N more tasks? The forecast replays the team's real "
    "weekly delivery history thousands of times and shows a range of likely dates."
)

projects = list_projects(DATA_DIR)
if not projects:
    st.error("No project files found in the data folder.")
    st.stop()

with st.sidebar:
    st.header("Inputs")
    project = st.selectbox(
        "Project", projects, index=projects.index("ISPN") if "ISPN" in projects else 0
    )
    start = st.date_input(
        "Start date",
        value=date(2015, 1, 1),
        min_value=date(2001, 1, 1),
        max_value=date(2024, 12, 31),
    )
    n_tasks = int(st.number_input("Tasks to finish", min_value=1, max_value=5000, value=100, step=10))
    history_weeks = st.slider("History window (weeks)", 8, 104, 26)

df = get_project(project)
done = delivered(df)
st.caption(
    f"{project}: {len(done)} delivered tasks in the data file, "
    f"from {done['Resolved'].min().date()} to {done['Resolved'].max().date()}."
)

start_ts = pd.Timestamp(start)
weekly = weekly_throughput(df, start_ts - pd.Timedelta(weeks=history_weeks), start_ts)

try:
    result = forecast(weekly, n_tasks, start_ts, seed=42)
except (InsufficientHistoryError, HorizonError) as error:
    st.warning(f"No forecast: {error}")
    st.stop()

col1, col2 = st.columns(2)
col1.metric("50% chance done by", str(result.p50_date.date()), f"{result.p50_weeks} weeks")
col2.metric("85% chance done by", str(result.p85_date.date()), f"{result.p85_weeks} weeks")
st.write(
    f"Recent pace: **{result.mean_per_week:.1f} tasks per week** "
    f"(average of the {result.history_weeks} weeks before the start date)."
)

st.subheader("Chance of being finished by each date")
st.line_chart(cumulative_probability(result))

st.subheader("Weekly deliveries used as history")
st.bar_chart(weekly)

with st.expander("How to read this, and its limits"):
    st.markdown(
        "- Each simulated week is a random pick from the real history, repeated "
        "10,000 times.\n"
        "- The forecast assumes the future looks like the recent past.\n"
        "- All tasks are treated as equal in size; budgets, due dates and team "
        "capacity are not in the data.\n"
        "- Data: Red Hat public Jira dataset (CC BY 4.0). "
        "This is a learning project, not a planning tool."
    )
