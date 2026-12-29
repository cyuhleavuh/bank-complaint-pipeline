"""Load the approved reports for the dashboard. It never touches raw data."""
from pathlib import Path

import pandas as pd

import config
from review import COMMENT_TEMPLATE


def published_weeks() -> list[str]:
    """Report weeks with a finished analyst comment, newest first."""
    weeks = []
    for comment in config.REPORTS_DIR.glob("*/comment.md"):
        text = comment.read_text(encoding="utf-8").strip()
        if text and text != COMMENT_TEMPLATE.strip():
            weeks.append(comment.parent.name)
    return sorted(weeks, reverse=True)


def read_text(week: str, name: str) -> str:
    return (config.REPORTS_DIR / week / name).read_text(encoding="utf-8").strip()


def load(week: str, name: str) -> pd.DataFrame:
    """One result from one report, exactly as it was approved."""
    path: Path = config.REPORTS_DIR / week / f"{name}.csv"
    table = pd.read_csv(path)
    if "week_start" in table:
        table["week_start"] = pd.to_datetime(table["week_start"])
    return table


def history(name: str) -> pd.DataFrame:
    """Every week on record, using the newest approved number for each one."""
    tables = [load(week, name) for week in reversed(published_weeks())]
    return (
        pd.concat(tables)
        .groupby(["week_start", "bank"], as_index=False)
        .last()
        .sort_values(["bank", "week_start"])
        .reset_index(drop=True)
    )


def recent_relief(relief: pd.DataFrame) -> pd.Series:
    """Relief rate per bank over the latest eight weeks past the waiting period."""
    weeks = sorted(relief["week_start"].unique())[-8:]
    recent = relief[relief["week_start"].isin(weeks)]
    totals = recent.groupby("bank")[["with_relief", "final_responses"]].sum()
    return 100 * totals["with_relief"] / totals["final_responses"]


def rolling_relief(relief: pd.DataFrame, bank: str) -> pd.DataFrame:
    """One bank's relief rate over a moving eight-week window."""
    table = relief[relief["bank"] == bank].set_index("week_start").sort_index()
    sums = table[["with_relief", "final_responses"]].rolling(8).sum().dropna()
    rate = 100 * sums["with_relief"] / sums["final_responses"]
    return rate.rename("relief_rate").reset_index()
