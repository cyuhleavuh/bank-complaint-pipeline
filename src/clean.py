"""Stage 2: clean the newest raw download and store it in DuckDB.

Run from the project folder:  python src/clean.py
Running it twice is safe: the weeks in the download replace the stored ones.
"""
import duckdb
import pandas as pd

import config
from first_look import load_newest_pull

COLUMN_NAMES = {
    "Complaint ID": "complaint_id",
    "Date received": "date_received",
    "Date sent to company": "date_sent",
    "Company": "company",
    "Product": "product",
    "Sub-product": "sub_product",
    "Issue": "issue",
    "Sub-issue": "sub_issue",
    "Company response to consumer": "company_response",
    "Timely response?": "timely_response",
    "State": "state",
    "ZIP code": "zip_code",
    "Tags": "tags",
    "Submitted via": "submitted_via",
}


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Apply the cleaning rules decided in notebooks/02_explore.ipynb."""
    # "Company public response" is left out: some banks never fill it in.
    df = raw[list(COLUMN_NAMES)].rename(columns=COLUMN_NAMES)

    # Dates: keep the day only, and label each complaint with its Monday
    for column in ["date_received", "date_sent"]:
        df[column] = pd.to_datetime(df[column].str[:10])
    weekday = df["date_received"].dt.day_of_week
    df["week_start"] = df["date_received"] - pd.to_timedelta(weekday, unit="D")

    # Short names for the dashboard
    df["bank"] = df["company"].map(config.COMPANIES)
    df["product_label"] = df["product"].map(config.PRODUCT_LABELS).fillna("Other")

    # Blanks mean different things in different columns. ZIP code stays blank.
    df = df.fillna({"sub_issue": "Not specified", "state": "Unknown", "tags": "None"})

    # Outcomes as True / False / blank, ready to count in SQL
    df["got_relief"] = (
        df["company_response"].map(config.RELIEF_BY_RESPONSE).astype("boolean")
    )
    df["is_timely"] = df["timely_response"].map({"Yes": True, "No": False})
    return df.drop(columns="timely_response")


def check_clean(df: pd.DataFrame) -> None:
    """Stop if the cleaned data breaks a rule. Warn about new product names."""
    problems = []
    if df["complaint_id"].duplicated().any():
        problems.append("duplicate complaint IDs")

    required = ["complaint_id", "date_received", "bank", "product", "is_timely"]
    for column in required:
        if df[column].isna().any():
            problems.append(f"blank or unrecognized values in {column}")

    absent = set(config.COMPANIES.values()) - set(df["bank"].dropna())
    if absent:
        problems.append(f"no data for {sorted(absent)}")

    responses = set(df["company_response"].dropna()) - set(config.RELIEF_BY_RESPONSE)
    if responses or df["company_response"].isna().any():
        problems.append(f"blank or new company responses {sorted(responses)}")

    if problems:
        raise ValueError("Cleaning checks failed: " + "; ".join(problems))

    new_products = set(df["product"]) - set(config.PRODUCT_LABELS)
    if new_products:
        print(f"WARNING: new product names counted as Other: {sorted(new_products)}")


def save(df: pd.DataFrame) -> int:
    """Replace the downloaded weeks in the database. Returns total rows stored."""
    first_week, last_week = df["week_start"].min(), df["week_start"].max()
    con = duckdb.connect(str(config.DB_PATH))
    try:
        con.register("new_rows", df)
        con.execute(
            "CREATE TABLE IF NOT EXISTS complaints AS SELECT * FROM new_rows LIMIT 0"
        )
        # Both steps succeed together or neither happens
        con.execute("BEGIN")
        con.execute(
            "DELETE FROM complaints WHERE week_start BETWEEN ? AND ?",
            [first_week, last_week],
        )
        con.execute("INSERT INTO complaints BY NAME SELECT * FROM new_rows")
        con.execute("COMMIT")
        return con.execute("SELECT count(*) FROM complaints").fetchone()[0]
    finally:
        con.close()


def main() -> None:
    df = clean(load_newest_pull())
    check_clean(df)
    total = save(df)
    print(f"Cleaned rows: {len(df):,}")
    print(f"Rows now in the database: {total:,}")
    print(f"Weeks: {df['week_start'].min():%Y-%m-%d} to {df['week_start'].max():%Y-%m-%d}")
    print("\nRelief rate, final responses only (%):")
    print((df.groupby("bank")["got_relief"].mean() * 100).astype(float).round(1).to_string())


if __name__ == "__main__":
    main()
