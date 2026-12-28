"""Stage 1 check: complaints per bank per week from the newest download.

Look at the last two weeks. The drop is late reporting, not good news.
Run from the project folder:  python src/first_look.py
"""
import pandas as pd

import config


def load_newest_pull() -> pd.DataFrame:
    folders = sorted(config.RAW_DIR.glob("pulled_*"))
    if not folders:
        raise SystemExit("No data yet. Run: python src/extract.py")
    print(f"Reading {folders[-1].name}\n")
    files = sorted(folders[-1].glob("*.csv"))
    return pd.concat([pd.read_csv(f, dtype=str) for f in files], ignore_index=True)


def weekly_counts(df: pd.DataFrame) -> pd.DataFrame:
    received = pd.to_datetime(df["Date received"].str[:10])
    monday = received - pd.to_timedelta(received.dt.day_of_week, unit="D")
    return pd.crosstab(
        monday.dt.date.rename("week_starting"),
        df["Company"].map(config.COMPANIES).rename("bank"),
    )


if __name__ == "__main__":
    complaints = load_newest_pull()
    print(weekly_counts(complaints).to_string())
    print(f"\nRows: {len(complaints):,}")
    print(f"Duplicate complaint IDs: {complaints['Complaint ID'].duplicated().sum()}")
    print("\nMissing values per column:")
    print(complaints.isna().sum().to_string())
