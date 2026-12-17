# Delivery Forecast

[![CI](https://github.com/irumbaseer91/delivery-forecast/actions/workflows/ci.yml/badge.svg)](https://github.com/irumbaseer91/delivery-forecast/actions/workflows/ci.yml)

**Live demo:** https://delivery-forecast.onrender.com

> The demo runs on a free hosting plan. After 15 minutes without visitors it goes to sleep, so the first page load can take about a minute.

A small web app that forecasts **when a team will finish a given number of tasks**, based on the team's real historical delivery pace. It uses public Jira data from Red Hat open-source projects, and includes a **backtest** that checks how accurate its forecasts were on past data.

> **Status:** forecasting code, web app, tests and backtest are done. The CI/CD pipeline and deployment are in progress.

## The question it answers

> *"If a team has to finish N more tasks, starting from a chosen date, when will they be done?"*

Instead of one fixed date, the tool gives a **range with probabilities**, for example: "50% chance of finishing within 6 weeks, 85% chance within 7 weeks."

## How it works

1. **Choose** a project, a start date and the number of tasks (N).
2. The app looks **only at data before the start date** and counts how many tasks the team delivered in each of the previous weeks (26 by default, adjustable from 8 to 104).
3. It runs **10,000 Monte Carlo simulations**. Each simulated future draws random weeks from the team's real weekly history until N tasks are done, and records how many weeks that took.
4. The **50th and 85th percentiles** of those results are shown as the 50% and 85% dates, in whole weeks, plus a chart.
5. If the recent history is too thin (fewer than 10 delivered tasks or fewer than 8 active weeks), the app **refuses to forecast** and explains why.

Probabilistic forecasting from historical throughput is a well-established technique, and commercial and open-source tools already do it. This project is a small, transparent implementation built to practise data handling, automated testing, validation and CI/CD.

## Validation

Because the data is historical, the forecast can be checked against what actually happened (a *backtest*).

**Method.** For each project, start dates were taken every 4 weeks. At each start date the forecast used only the 26 weeks before it, and was asked about a job sized as roughly 4, 12 or 26 weeks of that team's recent output. The result was compared with how long the data shows the next N delivered tasks really took. Only start dates with at least a year of later data were scored. A test (`scripts/audit_case.py`) shows that removing all data after the start date does not change the forecast.

**Results (four projects pooled; 658 scored forecasts per task size):**

| Task size | 50% date was met | 85% date was met |
|---|---|---|
| about 4 weeks of work | 55% | 79% |
| about 12 weeks of work | 49% | 70% |
| about 26 weeks of work | 49% | 65% |

For 26-week jobs the 85% date was met in 76% of cases for RESTEASY, 70% for ISPN, 56% for JBPM and 42% for AESH.

**Findings.**
- The 50% date was close to honest.
- The 85% date was **met less often than promised**, and the gap grows with job size. The forecast understates how often work drags on.
- A plausible reason (not tested here) is that the simulation treats weeks as independent, while real delivery pace drifts over time.
- The guard worked: AESH became inactive after about 2018, and the app refused to forecast it (84 refused start dates per task size), instead of producing misleading numbers.

**Caveats.**
- Start dates 4 weeks apart share most of their data, so the 658 forecasts are far fewer than 658 independent tests. Small differences between rows are noise.
- "Met" counts any result at or before the date, including results far too early, so the check does not measure over-pessimism. A one-week miss counts the same as a long delay.
- Results apply to these four Red Hat projects only. Job size is tied to each team's own pace, which is not how real backlogs are chosen.
- The data has no release plans, so the backtest tests "how long do N tasks take", not whether a specific release met a promised date.

All individual cases are saved in `docs/backtest_cases.csv` and can be regenerated with `scripts/run_backtest.py`.

## Data

| | |
|---|---|
| **Dataset** | Process Data from Red Hat Public Jira Dataset 2001-2024 |
| **Source** | https://zenodo.org/records/14558684 |
| **Licence** | Creative Commons Attribution 4.0 (CC BY 4.0) |
| **Type** | Real historical data (no synthetic data is used) |

Full citation and licence details are in data/README.md. This repository includes only four small project files; the full dataset is not redistributed.

| File | Purpose |
|---|---|
| `ISPN.csv` | Large project with continuous activity |
| `JBPM.csv` | Long-lived project with low volume in some periods |
| `RESTEASY.csv` | Smaller project, so forecasts are noisier |
| `AESH.csv` | Active until about 2018, then almost inactive; demonstrates the "not enough history" guard |

**Fields used:** issue key, issue type, status, resolution, created date, resolved date. Only tasks with resolution **"Done"** count as delivered; Won't Do, Obsolete, Duplicate, Cannot Reproduce and similar closures are excluded because nothing was delivered. Dates are day/month/year and parsed explicitly.

## Limitations

- The dataset has **no due dates, milestones, budgets, story points or team capacity**. Forecasts use past delivery pace only.
- Forecasts **assume the future resembles the recent past**. Staffing changes, scope changes and release crunches are not modelled.
- All tasks are treated as **equal in size**, and the forecast does not know which tasks are open.
- The files are a 2024 snapshot: each task shows its final state, not how the board looked on the chosen start date.
- The included projects are Red Hat middleware and developer-tool projects, not typical web or mobile products.
- The 85% date has been shown to be over-confident (see Validation). This is a learning and portfolio project, **not a tool for real planning decisions**.

## Tech stack

Python 3.11, pandas, NumPy, Streamlit, pytest, ruff. Docker and GitHub Actions.

## Project structure

```
delivery-forecast/
├── app.py                      # Streamlit web app
├── data/                       # Four sample project CSVs (Red Hat Jira dataset)
├── docs/backtest_cases.csv     # Every backtest case
├── scripts/
│   ├── run_forecast.py         # Command-line forecast
│   ├── run_backtest.py         # Runs the backtest
│   ├── read_backtest.py        # Summarises the backtest
│   ├── audit_case.py           # Shows one forecast cannot see the future
│   └── rank_projects.py        # How demo projects were chosen
├── src/delivery_forecast/
│   ├── loader.py               # Reads CSVs, counts delivered tasks per week
│   ├── forecast.py             # History guard and Monte Carlo simulation
│   └── backtest.py             # Compares past forecasts with actual outcomes
├── tests/                      # Automated tests
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
└── ruff.toml
```

## Running locally

```powershell
git clone https://github.com/irumbaseer91/delivery-forecast.git
cd delivery-forecast
python -m venv .venv
.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .

pytest                            # run the tests
ruff check .                      # code style checks
streamlit run app.py              # start the web app
python scripts\run_forecast.py ISPN 2015-01-01 100
python scripts\run_backtest.py    # reproduce the validation
```

## CI/CD

A GitHub Actions workflow (`.github/workflows/ci.yml`) runs on every push to `main` and on every pull request:

| Job | What it does |
|---|---|
| **test** | Installs the project, runs `ruff` (lint) and `pytest` |
| **security** | Runs `pip-audit` against `requirements.txt` to find dependencies with known vulnerabilities |
| **docker** | Builds the Docker image, starts the container and checks that the app answers its health check (runs only if the first two pass) |

The workflow has read-only repository permissions. The container runs as a non-root user.

The container smoke test only checks that the app starts and responds. The forecast logic itself is covered by the pytest suite.

**Deployment.** The app is hosted on Render's free plan, which builds the `Dockerfile` from this repository. Render is set to deploy only after the GitHub checks pass, so a failing test, lint error or vulnerability stops the deploy. After a successful CI run, a second workflow (`.github/workflows/post-deploy.yml`) calls the live app's health endpoint and fails if it does not answer. This confirms the site is up, but not that the newest version is the one serving.

## Roadmap

- [x] Explore the dataset and choose demo projects
- [x] Data loading and cleaning, with tests
- [x] Forecasting module with history guard, with tests
- [x] Streamlit web app
- [x] Backtest against historical outcomes
- [x] CI/CD pipeline (tests, security scan, Docker)
- [x] Deployment and post-deployment check
- [ ] Improve the web interface
- [ ] Investigate the over-confidence of the 85% date (for example other history windows)

## Licence and attribution

Code: MIT (see `LICENSE`). Data: CC BY 4.0 by its original authors (see the Zenodo link above).