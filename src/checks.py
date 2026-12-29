"""Automated checks on the weekly numbers, run before anyone reviews them.

FAIL: the numbers can't be trusted, so the run stops.
WARN: the numbers are valid, but the analyst should look at something.
"""
from datetime import date

import duckdb
import pandas as pd

import config


def result(name: str, problems: list[str], level: str, ok: str) -> dict:
    """One line of the report: PASS if there are no problems, else the level."""
    if problems:
        return {"check": name, "result": level, "detail": "; ".join(problems)}
    return {"check": name, "result": "PASS", "detail": ok}


def query(sql: str, values: dict | None = None) -> pd.DataFrame:
    con = duckdb.connect(str(config.DB_PATH), read_only=True)
    try:
        return con.execute(sql, values or {}).df()
    finally:
        con.close()


# Checks that stop the run

def all_banks_present(volume: pd.DataFrame, week: pd.Timestamp) -> dict:
    found = set(volume.loc[volume["week_start"] == week, "bank"])
    missing = sorted(set(config.COMPANIES.values()) - found)
    return result("Every bank has data", missing, "FAIL", f"{len(found)} banks")


def no_duplicates() -> dict:
    count = query(
        "SELECT COUNT(*) - COUNT(DISTINCT complaint_id) AS n FROM complaints"
    )["n"][0]
    problems = [f"{count:,} repeated IDs"] if count else []
    return result("No duplicate complaints", problems, "FAIL", "All IDs are unique")


def drivers_match_volume(volume: pd.DataFrame, drivers: pd.DataFrame,
                         week: pd.Timestamp) -> dict:
    current = volume[volume["week_start"] == week].set_index("bank")["complaints"]
    by_bank = drivers.groupby("bank")["this_week"].sum()
    problems = [
        f"{bank}: {total} complaints, but drivers add up to {by_bank.get(bank, 0)}"
        for bank, total in current.items() if by_bank.get(bank, 0) != total
    ]
    return result("Drivers add up to the total", problems, "FAIL",
                  f"{current.sum():,} complaints in both")


# Checks that ask the analyst to look

def unusual_volume(volume: pd.DataFrame, week: pd.Timestamp) -> dict:
    current = volume[volume["week_start"] == week]
    problems = [
        f"{row.bank} {row.pct_vs_normal:+.1f}%"
        for row in current[current["is_warning"]].itertuples()
    ]
    return result(f"Volume within {config.WARNING_PCT}% of normal", problems,
                  "WARN", "All banks within range")


def new_categories(week: pd.Timestamp) -> dict:
    names = query(
        """
        WITH names AS (
            SELECT 'product' AS kind, product AS name, week_start FROM complaints
            UNION ALL
            SELECT 'issue', issue, week_start FROM complaints
        )
        SELECT kind, name FROM names
        GROUP BY kind, name
        HAVING MIN(week_start) = $week
        ORDER BY kind, name
        """,
        {"week": week.date()},
    )
    problems = [f"new {row.kind} '{row.name}'" for row in names.itertuples(index=False)]
    return result("No new product or issue names", problems, "WARN", "None this week")


def timely_responses(timely: pd.DataFrame, week: pd.Timestamp) -> dict:
    current = timely[timely["week_start"] == week]
    low = current[current["timely_rate"] < config.MIN_TIMELY_PCT]
    problems = [f"{row.bank} {row.timely_rate:.1f}%" for row in low.itertuples()]
    return result(f"On-time responses at least {config.MIN_TIMELY_PCT}%", problems,
                  "WARN", f"Lowest is {current['timely_rate'].min():.1f}%")


def revised_weeks(volume: pd.DataFrame, week: pd.Timestamp) -> dict:
    """Compare earlier weeks with the numbers in the previous report."""
    name = f"Earlier weeks changed less than {config.REVISION_PCT}%"
    earlier = [
        path for path in sorted(config.REPORTS_DIR.glob("*/weekly_volume.csv"))
        if path.parent.name < week.date().isoformat()
    ]
    if not earlier:
        return result(name, [], "WARN", "No earlier report to compare")

    old = pd.read_csv(earlier[-1], parse_dates=["week_start"])
    both = volume.merge(old, on=["week_start", "bank"], suffixes=("", "_old"))
    change = (both["complaints"] / both["complaints_old"] - 1) * 100
    moved = both[change.abs() > config.REVISION_PCT]
    problems = [
        f"{row.bank}, week of {row.week_start:%Y-%m-%d}: "
        f"{row.complaints_old} to {row.complaints}"
        for row in moved.itertuples()
    ]
    return result(name, problems, "WARN", f"Compared with {earlier[-1].parent.name}")


def run_checks(results: dict[str, pd.DataFrame], report_week: date) -> pd.DataFrame:
    week = pd.Timestamp(report_week)
    volume = results["weekly_volume"]
    return pd.DataFrame([
        all_banks_present(volume, week),
        no_duplicates(),
        drivers_match_volume(volume, results["drivers"], week),
        unusual_volume(volume, week),
        new_categories(week),
        timely_responses(results["timely_rate"], week),
        revised_weeks(volume, week),
    ])
