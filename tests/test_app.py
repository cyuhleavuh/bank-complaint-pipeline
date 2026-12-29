"""Run from the project folder:  python -m pytest"""
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import config
import report_data
from review import COMMENT_TEMPLATE


@pytest.fixture
def reports(tmp_path, monkeypatch):
    """A copy of one published report, safe to change."""
    source = ROOT / "reports" / "2026-12-07"
    shutil.copytree(source, tmp_path / source.name)
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path)
    return tmp_path


def test_dashboard_runs_for_every_bank():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    for bank in config.COMPANIES.values():
        app.selectbox[0].set_value(bank).run()
        assert not app.exception


def test_report_without_a_comment_is_hidden(reports):
    draft = reports / "2026-12-14"
    shutil.copytree(reports / "2026-12-07", draft)
    (draft / "comment.md").write_text(COMMENT_TEMPLATE, encoding="utf-8")
    assert report_data.published_weeks() == ["2026-12-07"]


def test_history_uses_the_newest_number_but_keeps_old_weeks(reports):
    newer = reports / "2026-12-14"
    shutil.copytree(reports / "2026-12-07", newer)
    table = pd.read_csv(newer / "weekly_volume.csv")
    first_week = table["week_start"].min()
    table = table[table["week_start"] != first_week]
    table.loc[table["week_start"] == "2026-12-07", "complaints"] = 999
    table.to_csv(newer / "weekly_volume.csv", index=False)

    history = report_data.history("weekly_volume")
    changed = history[history["week_start"] == pd.Timestamp("2026-12-07")]
    assert (changed["complaints"] == 999).all()
    assert history["week_start"].min() == pd.Timestamp(first_week)
