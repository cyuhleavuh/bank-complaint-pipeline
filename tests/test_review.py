"""Run from the project folder:  python -m pytest"""
import sys
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import checks
import config
import metrics
import review

WEEK = date(2026, 12, 7)
MONDAYS = pd.date_range("2026-10-12", periods=9, freq="7D")  # ends December 7


def build(tmp_path, monkeypatch, spike=0, skip_bank=None, repeat_id=False, late=0):
    """Ten complaints per bank per week, with optional problems in the last week."""
    rows = []
    for monday in MONDAYS:
        last = monday == MONDAYS[-1]
        for bank in config.COMPANIES.values():
            if last and bank == skip_bank:
                continue
            extra = spike if last and bank == "Chase" else 0
            for i in range(10 + extra):
                rows.append({
                    "complaint_id": f"{monday:%m%d}-{bank}-{i}",
                    "week_start": monday,
                    "bank": bank,
                    "product": "Credit card",
                    "product_label": "Credit card",
                    "issue": "Fees" if i < 10 else "New issue",
                    "got_relief": i < 3,
                    "is_timely": not (last and i < late),
                })
    if repeat_id:
        rows[1]["complaint_id"] = rows[0]["complaint_id"]
    raw = tmp_path / "raw"
    (raw / "pulled_2026-12-28").mkdir(parents=True)
    monkeypatch.setattr(config, "RAW_DIR", raw)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.duckdb")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    con = duckdb.connect(str(config.DB_PATH))
    con.register("t", pd.DataFrame(rows))
    con.execute("CREATE TABLE complaints AS SELECT * FROM t")
    con.close()


def outcomes():
    results = metrics.run_queries(metrics.build_settings(date(2026, 12, 28)))
    table = checks.run_checks(results, WEEK)
    return dict(zip(table["check"], table["result"]))


def test_clean_week_passes_every_check(tmp_path, monkeypatch):
    build(tmp_path, monkeypatch)
    assert set(outcomes().values()) == {"PASS"}


@pytest.mark.parametrize("problem, check, expected", [
    ({"skip_bank": "Citi"}, "Every bank has data", "FAIL"),
    ({"repeat_id": True}, "No duplicate complaints", "FAIL"),
    ({"spike": 5}, "Volume within 20% of normal", "WARN"),
    ({"spike": 5}, "No new product or issue names", "WARN"),
    ({"late": 1}, "On-time responses at least 98%", "WARN"),
])
def test_each_problem_is_caught(tmp_path, monkeypatch, problem, check, expected):
    build(tmp_path, monkeypatch, **problem)
    assert outcomes()[check] == expected


def test_drivers_that_do_not_add_up_fail(tmp_path, monkeypatch):
    build(tmp_path, monkeypatch)
    results = metrics.run_queries(metrics.build_settings(date(2026, 12, 28)))
    results["drivers"].loc[0, "this_week"] += 1
    table = checks.run_checks(results, WEEK).set_index("check")
    assert table.loc["Drivers add up to the total", "result"] == "FAIL"


def test_changed_history_is_flagged(tmp_path, monkeypatch):
    build(tmp_path, monkeypatch)
    folder = config.REPORTS_DIR / "2026-11-30"
    folder.mkdir(parents=True)
    pd.DataFrame({
        "week_start": ["2026-11-30"], "bank": ["Chase"], "complaints": [8],
    }).to_csv(folder / "weekly_volume.csv", index=False)
    assert outcomes()["Earlier weeks changed less than 5%"] == "WARN"


def test_failed_check_writes_no_report(tmp_path, monkeypatch):
    build(tmp_path, monkeypatch, skip_bank="Citi")
    with pytest.raises(SystemExit, match="Stopped"):
        review.main()
    assert not config.REPORTS_DIR.exists()


def test_rerun_keeps_the_analyst_comment(tmp_path, monkeypatch):
    build(tmp_path, monkeypatch, spike=5)
    review.main()
    folder = config.REPORTS_DIR / "2026-12-07"
    assert "Chase +50.0%" in (folder / "summary.md").read_text(encoding="utf-8")
    (folder / "comment.md").write_text("My comment", encoding="utf-8")
    review.main()
    assert (folder / "comment.md").read_text(encoding="utf-8") == "My comment"
