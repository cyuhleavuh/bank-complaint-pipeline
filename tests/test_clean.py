"""Run from the project folder:  python -m pytest"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import clean
import config


def make_raw():
    """One complaint per bank, all received on Sunday, December 6, 2026."""
    rows = []
    for number, company in enumerate(config.COMPANIES):
        row = {column: "x" for column in config.EXPECTED_COLUMNS}
        row.update({
            "Complaint ID": str(number),
            "Date received": "2026-12-06T23:35:51.000Z",
            "Date sent to company": "2026-12-06T23:36:14.000Z",
            "Company": company,
            "Product": "Credit card",
            "Company response to consumer": "Closed with explanation",
            "Timely response?": "Yes",
        })
        rows.append(row)
    return pd.DataFrame(rows, dtype="str")


def test_sunday_belongs_to_the_week_that_started_monday():
    assert clean.clean(make_raw())["week_start"].iloc[0] == pd.Timestamp("2026-11-30")


def test_blanks_are_labelled():
    raw = make_raw()
    raw.loc[0, ["Sub-issue", "State", "Tags"]] = None
    row = clean.clean(raw).iloc[0]
    assert (row["sub_issue"], row["state"], row["tags"]) == (
        "Not specified", "Unknown", "None",
    )


def test_in_progress_is_left_out_of_the_relief_rate():
    raw = make_raw()
    raw.loc[0, "Company response to consumer"] = "In progress"
    raw.loc[1, "Company response to consumer"] = "Closed with monetary relief"
    relief = clean.clean(raw)["got_relief"]
    assert pd.isna(relief.iloc[0])
    assert relief.mean() == pytest.approx(1 / 5)


@pytest.mark.parametrize("column, value, message", [
    ("Complaint ID", "1", "duplicate"),
    ("Company response to consumer", "Something new", "Something new"),
    ("Timely response?", "Maybe", "is_timely"),
])
def test_bad_data_stops_the_run(column, value, message):
    raw = make_raw()
    raw.loc[0, column] = value
    with pytest.raises(ValueError, match=message):
        clean.check_clean(clean.clean(raw))


def test_saving_twice_does_not_double_the_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.duckdb")
    df = clean.clean(make_raw())
    assert clean.save(df) == 6
    assert clean.save(df) == 6
