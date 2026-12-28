"""Run from the project folder:  python -m pytest"""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import config
import extract
import first_look

CHASE = "JPMORGAN CHASE & CO."


def make_csv(company=CHASE, columns=None):
    columns = columns or config.EXPECTED_COLUMNS
    values = {
        "Company": f'"{company}"',
        "ZIP code": "02134",
        "Date received": "2026-12-06T23:35:51.000Z",
    }
    return ",".join(columns) + "\n" + ",".join(values.get(c, "x") for c in columns)


def test_pull_ends_on_the_last_finished_sunday():
    assert extract.last_sunday(date(2026, 12, 28)) == date(2026, 12, 27)  # Monday
    assert extract.last_sunday(date(2026, 12, 27)) == date(2026, 12, 20)  # Sunday


def test_report_week_skips_incomplete_weeks():
    expected = (date(2026, 12, 7), date(2026, 12, 13))
    assert extract.report_week(date(2026, 12, 28)) == expected
    assert extract.report_week(date(2027, 1, 3)) == expected
    assert extract.report_week(date(2027, 1, 4))[1] == date(2026, 12, 20)


def test_good_file_passes_and_keeps_leading_zero():
    df = extract.check(make_csv(), CHASE)
    assert df["ZIP code"].iloc[0] == "02134"


def test_missing_column_stops_the_run():
    columns = [c for c in config.EXPECTED_COLUMNS if c != "Issue"]
    with pytest.raises(ValueError, match="Issue"):
        extract.check(make_csv(columns=columns), CHASE)


def test_wrong_company_stops_the_run():
    with pytest.raises(ValueError, match="other companies"):
        extract.check(make_csv(company="CITIBANK, N.A."), CHASE)


def test_sunday_counts_in_the_week_that_started_monday():
    counts = first_look.weekly_counts(extract.check(make_csv(), CHASE))
    assert counts.index[0] == date(2026, 11, 30)
