"""Build the weekly report folder: numbers, check results and a review summary.

Run from the project folder, after extract.py and clean.py:
    python src/review.py
"""
from datetime import date

import pandas as pd

import checks
import config
import metrics

COMMENT_TEMPLATE = "_Replace this line with your comment before approving._\n"


def to_markdown(table: pd.DataFrame) -> str:
    """Turn a table into Markdown, with every column after the first right-aligned."""
    header = "| " + " | ".join(table.columns) + " |"
    divider = "|---" + "|---:" * (len(table.columns) - 1) + "|"
    rows = ["| " + " | ".join(map(str, row)) + " |" for row in table.values]
    return "\n".join([header, divider, *rows])


def signed(value: float, digits: int = 0, suffix: str = "") -> str:
    return "n/a" if pd.isna(value) else f"{value:+,.{digits}f}{suffix}"


def bank_table(volume: pd.DataFrame, week: pd.Timestamp) -> pd.DataFrame:
    volume = volume.sort_values(["bank", "week_start"])
    volume = volume.assign(last_week=volume.groupby("bank")["complaints"].shift(1))
    now = volume[volume["week_start"] == week]
    now = now.sort_values("pct_vs_normal", ascending=False)
    return pd.DataFrame({
        "Bank": now["bank"],
        "Complaints": now["complaints"].map("{:,}".format),
        "Change from last week": [
            signed(a - b) for a, b in zip(now["complaints"], now["last_week"])
        ],
        "Normal week": now["normal"].map(lambda v: "n/a" if pd.isna(v) else f"{v:,.1f}"),
        "vs. normal": [signed(v, 1, "%") for v in now["pct_vs_normal"]],
        "Warning": now["is_warning"].map({True: "Yes", False: ""}),
    })


def movers_table(drivers: pd.DataFrame, rows: int = 6) -> pd.DataFrame:
    """Largest product changes at any bank, with the issue that moved most."""
    products = drivers.groupby(["bank", "product_label"], as_index=False)["change"].sum()
    order = products["change"].abs().sort_values(ascending=False).index[:rows]
    lines = []
    for item in products.loc[order].itertuples():
        inside = drivers[
            (drivers["bank"] == item.bank)
            & (drivers["product_label"] == item.product_label)
        ]
        # The issue that moved furthest in the same direction as the product
        pick = inside["change"].idxmax() if item.change > 0 else inside["change"].idxmin()
        top = inside.loc[pick]
        lines.append({
            "Bank": item.bank,
            "Product": item.product_label,
            "Change": signed(item.change, 1),
            "Main issue": f"{top['issue']} ({signed(top['change'], 1)})",
        })
    return pd.DataFrame(lines)


def relief_table(relief: pd.DataFrame) -> pd.DataFrame:
    """Relief rate over the latest eight weeks that are past the waiting period."""
    weeks = sorted(relief["week_start"].unique())[-8:]
    totals = (
        relief[relief["week_start"].isin(weeks)]
        .groupby("bank")[["final_responses", "with_relief"]].sum()
    )
    rate = (100 * totals["with_relief"] / totals["final_responses"]).sort_values(
        ascending=False
    )
    return pd.DataFrame({"Bank": rate.index, "Relief rate": rate.map("{:.1f}%".format)})


def build_summary(results: dict, checked: pd.DataFrame, settings: dict,
                  downloaded: date) -> str:
    week = pd.Timestamp(settings["report_week"])
    last_day = week + pd.Timedelta(days=6)
    relief_end = pd.Timestamp(settings["relief_week"]) + pd.Timedelta(days=6)
    counts = checked["result"].value_counts()
    shown = checked.rename(columns=str.title)[["Result", "Check", "Detail"]]
    total = results["weekly_volume"].query("week_start == @week")["complaints"].sum()

    return f"""# Weekly review: {week:%B} {week.day} to {last_day:%B} {last_day.day}, {last_day.year}

**{total:,} complaints** across {len(config.COMPANIES)} banks. Checks: {counts.get("PASS", 0)} passed, {counts.get("WARN", 0)} to review, {counts.get("FAIL", 0)} failed. Data downloaded {downloaded}.

## Checks

{to_markdown(shown).replace("---:", "---")}

## Volume by bank

{to_markdown(bank_table(results["weekly_volume"], week))}

*A normal week is the bank's average over the previous eight weeks.*

## Largest changes by product

{to_markdown(movers_table(results["drivers"])).replace("---:", "---")}

*Complaints above or below a normal week.*

## Relief rate

{to_markdown(relief_table(results["relief_rate"]))}

*Eight weeks to {relief_end:%B} {relief_end.day}, {relief_end.year}, the latest past the {config.RELIEF_LAG_DAYS}-day waiting period.*

## Before approving

- [ ] Every warning above has been looked into
- [ ] Changes make sense next to the other banks
- [ ] Holidays or category changes are mentioned if they matter
- [ ] The analyst comment is written in `comment.md`
"""


def main() -> None:
    downloaded = metrics.download_date()
    settings = metrics.build_settings(downloaded)
    results = metrics.run_queries(settings)
    checked = checks.run_checks(results, settings["report_week"])

    print(f"Report week: {settings['report_week']}\n")
    for row in checked.itertuples():
        print(f"  {row.result}  {row.check}: {row.detail}")

    if (checked["result"] == "FAIL").any():
        raise SystemExit("\nStopped: fix the failed checks. No report was written.")

    metrics.save_results(results, settings["report_week"])
    folder = config.REPORTS_DIR / settings["report_week"].isoformat()
    summary = build_summary(results, checked, settings, downloaded)
    (folder / "summary.md").write_text(summary, encoding="utf-8")

    # Never overwrite a comment the analyst has already written
    comment = folder / "comment.md"
    if not comment.exists():
        comment.write_text(COMMENT_TEMPLATE, encoding="utf-8")

    print(f"\nReady to review: reports/{folder.name}/summary.md")


if __name__ == "__main__":
    main()
