"""Stage 1: download raw complaints from the CFPB, one file per bank.

Run from the project folder:
    python src/extract.py              (the last 12 weeks)
    python src/extract.py --weeks 52   (a year of history)
"""
import argparse
import io
import time
from datetime import date, timedelta

import pandas as pd
import requests

import config


def last_sunday(today: date) -> date:
    """Most recent Sunday before today. Weeks run Monday to Sunday."""
    return today - timedelta(days=today.weekday() + 1)


def report_week(
    today: date, lag_days: int = config.REPORT_LAG_DAYS
) -> tuple[date, date]:
    """Newest Monday-Sunday week old enough to be treated as complete."""
    cutoff = today - timedelta(days=lag_days)
    end = cutoff - timedelta(days=(cutoff.weekday() + 1) % 7)
    return end - timedelta(days=6), end


def download(company: str, start: date, end: date, tries: int = 3) -> str:
    """Download one bank's complaints as CSV text, retrying if the site fails."""
    params = {
        "format": "csv",
        "no_aggs": "true",
        "company": company,
        "date_received_min": start.isoformat(),
        "date_received_max": end.isoformat(),
    }
    for attempt in range(1, tries + 1):
        try:
            response = requests.get(config.API_URL, params=params, timeout=120)
            response.raise_for_status()
            return response.content.decode("utf-8-sig")
        except requests.RequestException as error:
            if attempt == tries:
                raise
            print(f"  attempt {attempt} failed ({error}), trying again...")
            time.sleep(30 * attempt)


def check(csv_text: str, company: str) -> pd.DataFrame:
    """Stop the run if the download is not what we expect."""
    # dtype=str keeps ZIP codes such as 02134 from losing the leading zero
    df = pd.read_csv(io.StringIO(csv_text), dtype=str)

    missing = [c for c in config.EXPECTED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{company}: the CFPB file is missing columns {missing}")
    if df.empty:
        raise ValueError(f"{company}: no rows. Check the spelling in config.py")
    if len(df) >= config.EXPORT_ROW_LIMIT:
        raise ValueError(f"{company}: hit the export limit. Use fewer weeks")
    if set(df["Company"]) != {company}:
        raise ValueError(f"{company}: the file contains other companies")
    return df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weeks", type=int, default=config.WEEKS_TO_PULL)
    parser.add_argument(
        "--show-week", action="store_true", help="print the report week and stop"
    )
    args = parser.parse_args()

    today = date.today()
    if args.show_week:
        print(report_week(today)[0])
        return

    end = last_sunday(today)
    start = end - timedelta(days=7 * args.weeks - 1)
    out_dir = config.RAW_DIR / f"pulled_{today.isoformat()}"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Pulling complaints received {start} to {end}")
    for company, short_name in config.COMPANIES.items():
        csv_text = download(company, start, end)
        df = check(csv_text, company)
        file_name = short_name.lower().replace(".", "").replace(" ", "_") + ".csv"
        (out_dir / file_name).write_text(csv_text, encoding="utf-8", newline="")
        print(f"  {short_name:<16} {len(df):>7,} rows")
        time.sleep(config.PAUSE_SECONDS)

    week_start, week_end = report_week(today)
    print(f"Saved to {out_dir}")
    print(f"Newest week complete enough to report: {week_start} to {week_end}")


if __name__ == "__main__":
    main()
