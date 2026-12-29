"""Stage 3: run every query in the sql folder for the current report week."""
from datetime import date

import duckdb
import pandas as pd

import config
from extract import report_week


def download_date() -> date:
    """Date of the newest download, read from its folder name."""
    folders = sorted(config.RAW_DIR.glob("pulled_*"))
    if not folders:
        raise SystemExit("No data yet. Run: python src/extract.py")
    return date.fromisoformat(folders[-1].name.removeprefix("pulled_"))


def build_settings(as_of: date) -> dict:
    """Values that replace the $names in the SQL files."""
    return {
        "report_week": report_week(as_of)[0],
        "relief_week": report_week(as_of, config.RELIEF_LAG_DAYS)[0],
        "warning_pct": config.WARNING_PCT,
    }


def run_queries(settings: dict) -> dict[str, pd.DataFrame]:
    """Run each .sql file. Returns results by name, such as 'weekly_volume'."""
    results = {}
    con = duckdb.connect(str(config.DB_PATH), read_only=True)
    try:
        for path in sorted(config.SQL_DIR.glob("*.sql")):
            query = path.read_text(encoding="utf-8")
            used = {k: v for k, v in settings.items() if f"${k}" in query}
            name = path.stem.split("_", 1)[1]
            results[name] = con.execute(query, used).df()
    finally:
        con.close()
    return results


def save_results(results: dict[str, pd.DataFrame], week: date) -> None:
    """Save each result as a CSV in the report week's folder."""
    folder = config.REPORTS_DIR / week.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    for name, table in results.items():
        table.to_csv(folder / f"{name}.csv", index=False)
