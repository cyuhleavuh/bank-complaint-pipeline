# Weekly Bank Complaint Pipeline

A data pipeline for a recurring business report: how many consumer complaints six major US banks receive each week, what is driving changes, and how the banks respond. It uses live public data from the Consumer Financial Protection Bureau (CFPB).

**Python · pandas · SQL · DuckDB · pytest**

> **Status: in development.** Extraction, cleaning, validation and storage are working. Metrics, scheduling, the approval step and the dashboard are next ([roadmap](#roadmap)).

## Business questions

The report is designed for a bank's customer experience or compliance team:

1. Did complaints go up or down this week, and is the change unusual?
2. Which products and issues drove the change?
3. How often do complaints end in relief for the customer?
4. Is a change specific to one bank, or are its peers seeing it too?

**Banks covered:** Bank of America, Capital One, Chase, Citi, U.S. Bank and Wells Fargo.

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

### Relief rates vary widely between banks

| Bank | Closed with relief |
|---|---:|
| Citi | 43.8% |
| Bank of America | 30.3% |
| U.S. Bank | 30.1% |
| Wells Fargo | 20.3% |
| Capital One | 16.6% |
| Chase | 16.1% |

*Monetary or non-monetary relief, as a share of complaints with a final response. The banks have different product mixes, so this is not a like-for-like ranking.*

### Timeliness is a poor headline metric

Only 172 of the 144,027 complaints received a late response. The measure works better as an alert than as a weekly headline.

## How it works

```mermaid
flowchart LR
    A[CFPB API] --> B[Extract<br/>12 weeks, 6 banks]
    B --> C[Clean<br/>and validate]
    C --> D[(DuckDB)]
    D -.-> E[Weekly metrics<br/>and checks]
    E -.-> F{Analyst<br/>approval}
    F -.-> G[Dashboard<br/>and archive]
```

*Solid lines are built. Dotted lines are planned.*

- **Late data is handled.** Each run downloads the last 12 weeks again, so late complaints and final responses replace earlier versions.
- **Runs are repeatable.** Running the pipeline twice gives the same result, with no duplicate rows.
- **Bad data stops the run.** The pipeline raises an error for missing columns, duplicate IDs, a missing bank or an unrecognized response type.
- **Outages are expected.** Downloads retry automatically and pause between requests to respect the site's rate limit.

## Project structure

```
├── data/raw/               Downloaded files (not stored in Git)
├── notebooks/
│   └── 02_explore.ipynb    Data exploration and cleaning decisions
├── src/
│   ├── config.py           Banks, waiting periods and category labels
│   ├── extract.py          Downloads complaints from the CFPB API
│   ├── first_look.py       Quick summary of a new download
│   └── clean.py            Cleans, validates and loads into DuckDB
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
python -m pytest
```

Results will differ slightly from those above, because the CFPB updates the database daily.

## Roadmap

- [x] Extract data from the CFPB API
- [x] Clean, validate and store in DuckDB
- [ ] Weekly metrics in SQL, with automated checks
- [ ] Scheduled weekly runs with GitHub Actions
- [ ] Analyst review and approval before publishing
- [ ] Streamlit dashboard with trends, peer comparison and an archive

## Data notes

- **Source:** [CFPB Consumer Complaint Database](https://www.consumerfinance.gov/data-research/consumer-complaints/), public domain (CC0).
- Complaint counts are not adjusted for bank size, so each bank is best compared with its own history.
- Complaints describe consumers' experiences and are not findings of wrongdoing.
- This is an independent project, not affiliated with the CFPB or any bank.

## Author

**Cait Oliva** · [LinkedIn](https://www.linkedin.com/in/caitoliva) · [GitHub](https://github.com/cyuhleavuh)
