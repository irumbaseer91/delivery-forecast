# Delivery Forecast

A small web app that forecasts **when a team will finish a given number of tasks**, based on the team's real historical delivery pace. It uses public Jira data from Red Hat open-source projects.

> **Status: in development.** Data exploration is done. The forecasting code, web app and CI/CD pipeline are being built. This README will be updated as each part is completed.

## The question it answers

> *"If a team has to finish N more tasks, starting from a chosen date, when will they be done?"*

Instead of giving one fixed date, the tool gives a **range with probabilities**, for example: "50% chance of finishing by 15 May, 85% chance by 20 June."

## How it works

1. **Choose** a project, a start date and the number of tasks (N).
2. The app looks **only at data before the start date** and counts how many tasks the team delivered per week.
3. It runs thousands of **Monte Carlo simulations**, each time re-sampling the team's real weekly history, to see how long N tasks could take.
4. It shows the **range of likely finish dates** as a chart and a short summary.
5. If the project has **too little recent activity**, the app says so instead of producing a misleading forecast.

Probabilistic forecasting from historical throughput is a well-established technique, and commercial and open-source tools already do it. This project is a small, transparent implementation built mainly to practise data handling, automated testing and a complete CI/CD pipeline.

## Data

| | |
|---|---|
| **Dataset** | Process Data from Red Hat Public Jira Dataset 2001-2024 |
| **Source** | https://zenodo.org/records/14558684 |
| **Licence** | Creative Commons Attribution 4.0 (CC BY 4.0) |
| **Type** | Real historical data (no synthetic data is used) |

Authors and the recommended citation are listed on the Zenodo record above. This repository includes only a few small project files for demonstration; the full dataset is not redistributed here.

**Projects included:**

| File | Purpose in the demo |
|---|---|
| `ISPN.csv` | Large project with continuous activity |
| `JBPM.csv` | Medium project with long history |
| `RESTEASY.csv` | Smaller project, so forecasts are noisier |
| `AESH.csv` | Project that became inactive after about 2018, used to demonstrate the "not enough history" guard |

**Fields used:** issue key, issue type, status, resolution, created date, resolved date. Only tasks with resolution **"Done"** count as delivered. Tasks closed as Won't Do, Obsolete, Duplicate or Cannot Reproduce are excluded, because they do not represent delivered work.

Dates in the source files are in day/month/year format and are parsed explicitly.

## Limitations

Please read these before trusting any forecast:

- The dataset has **no due dates, milestones, budgets, story points or team capacity**. Forecasts use past delivery pace only.
- Forecasts **assume the future resembles the recent past**. Staffing changes, scope changes and release crunches are not modelled.
- All tasks are treated as **equal in size**, so one large task counts the same as a small one.
- The included projects are Red Hat middleware and developer-tool projects, not typical web or mobile products.
- The forecast has **not yet been validated** against what actually happened. An accuracy check on past data is planned as a later addition.

## Planned tech stack

- Python 3.11
- pandas and NumPy for data handling and simulation
- Streamlit for the web interface
- pytest for automated tests
- Docker for packaging
- GitHub Actions for CI/CD

## CI/CD (planned)

The pipeline will automatically run on every push:

- Automated tests
- Code style and quality checks
- Dependency and security scanning
- Docker image build
- Automated deployment
- A simple post-deployment check

This section will be updated with the real pipeline and a status badge once it is working.

## Project structure

```
delivery-forecast/
├── data/        # Sample project CSV files (Red Hat Jira dataset)
├── scripts/     # Data exploration helper scripts
└── README.md
```

More folders (source code, tests, workflows) will be added as development progresses.

## Roadmap

- [x] Explore and select suitable projects from the dataset
- [ ] Data loading and cleaning, with tests
- [ ] Forecasting module, with tests
- [ ] Streamlit web app
- [ ] CI/CD pipeline and deployment
- [ ] Accuracy check on past data (optional)

## Running locally

Instructions will be added once the app is working.

## Licence and attribution

The data is licensed under CC BY 4.0 by its original authors (see the Zenodo link above).
Code licence: to be added.