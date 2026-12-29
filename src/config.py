"""Settings for the pipeline. Change values here, not in the other scripts."""
from pathlib import Path

API_URL = (
    "https://www.consumerfinance.gov/data-research/"
    "consumer-complaints/search/api/v1/"
)

# Names must match the CFPB spelling exactly, or the API returns nothing.
COMPANIES = {
    "JPMORGAN CHASE & CO.": "Chase",
    "CITIBANK, N.A.": "Citi",
    "BANK OF AMERICA, NATIONAL ASSOCIATION": "Bank of America",
    "WELLS FARGO & COMPANY": "Wells Fargo",
    "CAPITAL ONE FINANCIAL CORPORATION": "Capital One",
    "U.S. BANCORP": "U.S. Bank",
}

# Recent weeks are incomplete because complaints reach the public database late.
# Only report on a week once it has been over for at least this many days.
REPORT_LAG_DAYS = 15

# Banks have up to 60 days to give a final response, so relief rates wait longer.
RELIEF_LAG_DAYS = 60

# Warn when a bank is more than this percent above or below its normal week.
WARNING_PCT = 20

# Warn when an earlier week has changed by more than this percent since the last report.
REVISION_PCT = 5

# Warn when a bank's on-time response rate for the week falls below this percent.
MIN_TIMELY_PCT = 98

# Every run downloads this many weeks again, to pick up late rows and changes.
# 12 weeks leaves time for "In progress" complaints to get a final response.
WEEKS_TO_PULL = 12

# The CFPB caps filtered CSV exports at 100,000 rows.
EXPORT_ROW_LIMIT = 100_000

# Wait between banks so the CFPB site does not block us (error 429).
PAUSE_SECONDS = 10

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "complaints.duckdb"
SQL_DIR = DATA_DIR.parent / "sql"
REPORTS_DIR = DATA_DIR.parent / "reports"  # one folder per report week

# If the CFPB renames or removes one of these, the run stops with a clear error.
EXPECTED_COLUMNS = [
    "Date received",
    "Product",
    "Sub-product",
    "Issue",
    "Sub-issue",
    "Company public response",
    "Company",
    "State",
    "ZIP code",
    "Tags",
    "Submitted via",
    "Date sent to company",
    "Company response to consumer",
    "Timely response?",
    "Complaint ID",
]

# Short product names for charts. The full CFPB name is kept in the data too.
# The four smallest products are grouped as "Other" (under 1% of complaints).
PRODUCT_LABELS = {
    "Credit card": "Credit card",
    "Checking or savings account": "Checking/savings",
    "Credit reporting or other personal consumer reports": "Credit reporting",
    "Debt collection": "Debt collection",
    "Money transfer, virtual currency, or money service": "Money transfer",
    "Mortgage": "Mortgage",
    "Vehicle loan or lease": "Vehicle loan",
    "Prepaid card": "Other",
    "Payday loan, title loan, personal loan, or advance loan": "Other",
    "Debt or credit management": "Other",
    "Student loan": "Other",
}

# What each company response means for the relief rate.
# None = no final answer yet, so the complaint is left out of the rate.
RELIEF_BY_RESPONSE = {
    "Closed with monetary relief": True,
    "Closed with non-monetary relief": True,
    "Closed with explanation": False,
    "Untimely response": False,
    "In progress": None,
}
