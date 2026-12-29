"""Run from the project folder:  python -m pytest"""
import sys
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import config
import metrics

MONDAYS = pd.date_range("2026-10-12", periods=9, freq="7D")  # ends December 7
SETTINGS = {
    "report_week": date(2026, 12, 7),
    "relief_week": date(2026, 10, 19),
    "warning_pct": 20,
}


@pytest.fixture
def results(tmp_path, monkeypatch):
    """Eight weeks of 10 complaints, then a week of 13 with a new issue."""
    rows = []
    for number, monday in enumerate(MONDAYS):
        for i in range(13 if number == 8 else 10):
            rows.append({
                "week_start": monday,
                "bank": "Chase",
                "product_label": "Credit card",
                "issue": "Fees" if i < 10 else "New issue",
                "got_relief": None if i < 2 else i < 4,
                "is_timely": i != 0,
            })
    table = pd.DataFrame(rows).astype({"got_relief": "boolean"})
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.duckdb")
    con = duckdb.connect(str(config.DB_PATH))
    con.register("t", table)
    con.execute("CREATE TABLE complaints AS SELECT * FROM t")
    con.close()
    return metrics.run_queries(SETTINGS)


def test_waiting_periods():
    settings = metrics.build_settings(date(2026, 12, 28))
    assert settings["report_week"] == date(2026, 12, 7)
    assert settings["relief_week"] == date(2026, 10, 19)


def test_volume_is_compared_with_the_previous_eight_weeks(results):
    volume = results["weekly_volume"]
    last = volume.iloc[-1]
    assert (last["complaints"], last["normal"], last["pct_vs_normal"]) == (13, 10, 30)
    assert last["is_warning"]
    assert volume["normal"].iloc[:-1].isna().all()  # not enough history yet
    assert not volume["is_warning"].iloc[:-1].any()


def test_drivers_add_up_to_the_total_change(results):
    drivers = results["drivers"]
    assert drivers["change"].sum() == 3
    assert drivers.iloc[0]["issue"] == "New issue"


def test_relief_skips_in_progress_and_recent_weeks(results):
    relief = results["relief_rate"]
    assert len(relief) == 2
    assert (relief["final_responses"] == 8).all()
    assert (relief["relief_rate"] == 25).all()


def test_timely_rate(results):
    assert results["timely_rate"].iloc[0]["late_responses"] == 1
    assert results["timely_rate"].iloc[0]["timely_rate"] == 90
