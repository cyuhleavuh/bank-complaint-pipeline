# Weekly Bank Complaint Pipeline

[![Tests](https://github.com/cyuhleavuh/bank-complaint-pipeline/actions/workflows/tests.yml/badge.svg)](https://github.com/cyuhleavuh/bank-complaint-pipeline/actions/workflows/tests.yml)

A data pipeline for a recurring business report: how many consumer complaints six major US banks receive each week, what is driving changes, and how the banks respond. It uses live public data from the Consumer Financial Protection Bureau (CFPB).

**Python · pandas · SQL · DuckDB · Streamlit · Plotly · pytest · GitHub Actions**

> **Status: live, with scheduled weekly reports starting January 2027.** Every Thursday the pipeline downloads, cleans and checks the data, calculates the metrics and opens a review for approval. Approved reports appear in the dashboard. Product-level warnings are next ([roadmap](#roadmap)).

**[Open the live dashboard](https://bank-complaints.streamlit.app)** (it may take a minute to wake up)

![Dashboard showing Capital One's weekly complaints, analyst comment and main drivers](docs/dashboard.png)

## Business questions

The report is designed for a bank's customer experience or compliance team:

1. Did complaints go up or down this week, and is the change unusual?
2. Which products and issues drove the change?
3. How often do complaints end in relief for the customer?
4. Is a change specific to one bank, or are its peers seeing it too?

**Banks covered:** Bank of America, Capital One, Chase, Citi, U.S. Bank and Wells Fargo.

**See a sample:** [weekly review](reports/2026-12-07/summary.md) and [analyst comment](reports/2026-12-07/comment.md) for December 7 to 13, 2026.

## Findings so far

*Based on 144,027 complaints received December 29, 2025 to December 27, 2026, downloaded December 28, 2026.*

### Recent weeks can mislead

The CFPB publishes a complaint once the bank responds, or after 15 days. The newest weeks are therefore incomplete, and by a different amount for each bank. For the week of December 14, two weeks before the download:

| Bank | Complaints published, as % of a typical week | Share marked "In progress" |
|---|---:|---:|
| Bank of America | 109% | 96% |
| Wells Fargo | 34% | 48% |
| Chase | 12% | 0% |
| Capital One | 11% | 15% |
| Citi | 7% | 0% |
| U.S. Bank | 5% | 0% |

Charted as is, that week would show Bank of America with far more complaints than its peers. The difference is timing: nearly all of its complaints that week had only an interim response.

**Design decision:** complaint volume is reported only for weeks that ended at least 15 days ago. Relief rates wait 60 days, the time a bank has to give a final response.

**Tested and adjusted:** a second download one day later showed the December 7 week still growing, from 3,315 to 3,372 complaints, with Citi up 5%. The weekly run moved from Monday to Thursday, 18 days after the report week ends, to let late complaints arrive.

### One bank's spike was partly industry-wide

Bank of America's complaints were 24% above normal in the week of October 19. Checking and savings accounts explained 50% of the increase, mostly under the issue "Managing an account". The other five banks were also 7% to 18% above normal that week, so the review summary always shows a bank next to its peers.

### Relief rates vary widely between banks

| Bank | Closed with relief |
|---|---:|
| Citi | 44.1% |
| Bank of America | 30.4% |
| U.S. Bank | 29.5% |
| Wells Fargo | 20.9% |
| Capital One | 16.9% |
| Chase | 15.7% |

*Monetary or non-monetary relief, as a share of complaints with a final response, for complaints received through October 25, 2026. The banks have different product mixes, so this is not a like-for-like ranking.*

### Timeliness is a poor headline metric

Only 172 of the 144,027 complaints received a late response. The measure works better as an alert than as a weekly headline.

## How it works

```mermaid
flowchart TB
    subgraph auto["Automatic, every Thursday"]
        direction LR
        A["Download<br/>52 weeks, 6 banks"] --> B["Clean, validate<br/>load to DuckDB"]
        B --> C["SQL metrics<br/>and checks"] --> D["Review<br/>summary"]
    end
    subgraph person["Analyst review"]
        direction LR
        E["Check warnings,<br/>write comment"] --> F{"Approve?"} --> G["Published report<br/>and dashboard"]
    end
    auto --> person
```

- **A person approves every report.** A scheduled GitHub Actions job opens a pull request with the review summary. The analyst checks the warnings, writes a comment and merges it to publish. A check fails if the comment is missing.
- **Late data is handled.** Each scheduled run downloads the last 52 weeks again, so late complaints and final responses replace earlier versions.
- **Runs are repeatable.** Running the pipeline twice gives the same result, with no duplicate rows.
- **Bad data stops the run.** The pipeline raises an error for missing columns, duplicate IDs, a missing bank or an unrecognized response type.
- **Checks come in two levels.** A failed check stops the report. A warning, such as unusual volume or a new complaint category, is passed to the analyst.
- **Outages are expected.** Downloads retry automatically and pause between requests to respect the site's rate limit.

## Project structure

```
├── .github/workflows/      Weekly schedule and automated tests
├── app.py                  Streamlit dashboard
├── data/raw/               Downloaded files (not stored in Git)
├── notebooks/
│   ├── 01_explore.ipynb    Data exploration and cleaning decisions
│   └── 02_metrics.ipynb    Metric development and findings
├── reports/                One folder per report week
├── sql/                    Volume, driver, relief and timeliness queries
├── src/
│   ├── config.py           Banks, waiting periods and thresholds
│   ├── extract.py          Downloads complaints from the CFPB API
│   ├── first_look.py       Quick summary of a new download
│   ├── clean.py            Cleans, validates and loads into DuckDB
│   ├── metrics.py          Runs the SQL for the current report week
│   ├── checks.py           Automated checks on the weekly numbers
│   ├── review.py           Writes the weekly review summary
│   ├── report_data.py      Loads approved reports for the dashboard
│   └── charts.py           Dashboard charts
├── tests/                  Automated tests
└── requirements.txt
```

## Run it

Requires Python 3.11 or later. No API key is needed.

```
git clone https://github.com/cyuhleavuh/bank-complaint-pipeline.git
cd bank-complaint-pipeline
python -m venv .venv
.venv\Scripts\activate          # macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt

python src/extract.py --weeks 52
python src/clean.py
python src/review.py
python -m pytest

streamlit run app.py             # open the dashboard
```

Results will differ slightly from those above, because the CFPB updates the database daily.

## Roadmap

- [x] Extract data from the CFPB API
- [x] Clean, validate and store in DuckDB
- [x] Weekly metrics in SQL, with automated checks
- [x] Weekly review summary
- [x] Scheduled weekly runs with GitHub Actions
- [x] Analyst review and approval before publishing
- [x] Streamlit dashboard with trends, peer comparison and an archive
- [ ] Four consecutive weekly reports
- [ ] Product-level trends and warnings

## Data notes

- **Source:** [CFPB Consumer Complaint Database](https://www.consumerfinance.gov/data-research/consumer-complaints/), public domain (CC0).
- Complaint counts are not adjusted for bank size, so each bank is best compared with its own history.
- Complaints describe consumers' experiences and are not findings of wrongdoing.
- This is an independent project, not affiliated with the CFPB or any bank.

## Author

**Cait Oliva** · [LinkedIn](https://www.linkedin.com/in/caitoliva) · [GitHub](https://github.com/cyuhleavuh)
