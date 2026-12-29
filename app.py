"""Weekly bank complaint dashboard.

Run from the project folder:  streamlit run app.py
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
import charts
import config
import report_data as data

st.set_page_config(page_title="Weekly Bank Complaint Report", layout="wide")


def week_label(week: str) -> str:
    start = pd.Timestamp(week)
    end = start + pd.Timedelta(days=6)
    return f"{start:%B} {start.day} to {end:%B} {end.day}, {end.year}"


def show_chart(figure) -> None:
    st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})


weeks = data.published_weeks()
if not weeks:
    st.info("No reports have been published yet.")
    st.stop()

latest = weeks[0]
latest_day = pd.Timestamp(latest)
volume = data.history("weekly_volume")
relief = data.history("relief_rate")
timely = data.history("timely_rate")
drivers = data.load(latest, "drivers")

st.title("Weekly Bank Complaint Report")
st.caption(
    f"Latest approved week: {week_label(latest)}. "
    "Source: CFPB Consumer Complaint Database."
)

banks = sorted(config.COMPANIES.values())
bank = st.selectbox("Bank", banks, index=banks.index("Capital One"), width=280)

this_week, trends, peers, archive, about = st.tabs(
    ["This week", "Trends", "Peer comparison", "Archive", "About the data"]
)

bank_volume = volume[volume["bank"] == bank]
now = bank_volume[bank_volume["week_start"] == latest_day].iloc[0]
before = bank_volume[bank_volume["week_start"] < latest_day].iloc[-1]
relief_now = data.recent_relief(relief)
on_time = timely[(timely["bank"] == bank) & (timely["week_start"] == latest_day)].iloc[0]

with this_week:
    columns = st.columns(4)
    columns[0].metric(
        "Complaints", f"{now['complaints']:,}",
        f"{now['complaints'] - before['complaints']:+,} from last week",
        delta_color="inverse",
    )
    columns[1].metric(
        "Compared with normal", f"{now['pct_vs_normal']:+.1f}%",
        help="Normal is the bank's own average over the previous eight weeks.",
    )
    columns[2].metric(
        "Relief rate", f"{relief_now[bank]:.1f}%",
        help="Latest eight weeks that ended at least "
             f"{config.RELIEF_LAG_DAYS} days before the download.",
    )
    columns[3].metric("On-time responses", f"{on_time['timely_rate']:.1f}%")

    if now["is_warning"]:
        st.warning(f"{bank} is more than {config.WARNING_PCT}% from a normal week.")

    st.subheader("Analyst comment")
    st.caption("Covers all six banks")
    with st.container(border=True):
        st.markdown(data.read_text(latest, "comment.md").replace("$", "\\$"))

    st.subheader(f"What moved at {bank}")
    left, right = st.columns([2, 3], gap="large")
    bank_drivers = drivers[drivers["bank"] == bank]
    with left:
        st.caption("Complaints above or below a normal week, by product")
        show_chart(charts.driver_bars(
            bank_drivers.groupby("product_label")["change"].sum()
        ))
    with right:
        st.caption("Issues that moved most")
        order = bank_drivers["change"].abs().sort_values(ascending=False).index[:8]
        st.dataframe(
            bank_drivers.loc[order, ["issue", "product_label", "this_week", "change"]],
            hide_index=True,
            column_config={
                "issue": st.column_config.TextColumn("Issue", width=250),
                "product_label": st.column_config.TextColumn("Product", width=120),
                "this_week": st.column_config.NumberColumn("This week", width=80),
                "change": st.column_config.NumberColumn("Change", format="%+.1f", width=70),
            },
        )

with trends:
    st.subheader(f"Weekly complaints at {bank}")
    show_chart(charts.volume_trend(bank_volume))
    st.subheader(f"Relief rate at {bank}")
    st.caption(
        "Share of final responses that ended in relief, over a moving eight-week window. "
        f"Stops earlier than the chart above because banks have up to "
        f"{config.RELIEF_LAG_DAYS} days to respond."
    )
    show_chart(charts.relief_trend(data.rolling_relief(relief, bank)))
    with st.expander("See the weekly numbers"):
        st.dataframe(
            bank_volume.sort_values("week_start", ascending=False),
            hide_index=True,
            column_order=["week_start", "complaints", "normal", "pct_vs_normal"],
            column_config={
                "week_start": st.column_config.DateColumn("Week starting"),
                "complaints": "Complaints",
                "normal": st.column_config.NumberColumn("Normal", format="%.1f"),
                "pct_vs_normal": st.column_config.NumberColumn("vs. normal", format="%+.1f%%"),
            },
        )

with peers:
    current = volume[volume["week_start"] == latest_day].set_index("bank")
    left, right = st.columns(2)
    with left:
        st.subheader("Volume against normal")
        st.caption(
            f"Week of {week_label(latest)}. Dotted lines mark the "
            f"{config.WARNING_PCT}% warning level."
        )
        show_chart(charts.bank_bars(
            current["pct_vs_normal"], bank, "+.1f", config.WARNING_PCT
        ))
    with right:
        st.subheader("Relief rate")
        relief_end = relief["week_start"].max() + pd.Timedelta(days=6)
        st.caption(f"Eight weeks to {relief_end:%B} {relief_end.day}, {relief_end.year}.")
        show_chart(charts.bank_bars(relief_now, bank, ".1f"))
    st.caption(
        "Banks have different sizes and product mixes. Each is compared with its own "
        "normal, and relief rates are not a like-for-like ranking."
    )

with archive:
    chosen = st.selectbox("Report week", weeks, format_func=week_label, width=360)
    st.caption("Shown exactly as approved. Later revisions appear only in Trends.")
    st.subheader("Analyst comment")
    with st.container(border=True):
        st.markdown(data.read_text(chosen, "comment.md").replace("$", "\\$"))
    report = data.read_text(chosen, "summary.md").split("## Before approving")[0]
    st.markdown(report.split("\n", 1)[1].replace("\n## ", "\n#### ").replace("$", "\\$"))

with about:
    st.markdown(f"""
#### How a report gets here
Each week an automated job downloads the data, checks it and calculates the metrics. An
analyst reviews the results, writes a comment and approves the report. Only approved
reports appear here.

#### What the numbers mean
- **Normal week:** the bank's own average over the previous eight weeks.
- **Unusual week:** more than {config.WARNING_PCT}% above or below normal.
- **Relief rate:** the share of final responses that ended in monetary or non-monetary relief.

#### Limits
- Complaints reach the public database late, so a week is reported only once it has been
  over for at least {config.REPORT_LAG_DAYS} days. Relief rates wait {config.RELIEF_LAG_DAYS} days.
- Counts are not adjusted for bank size.
- Complaints describe consumers' experiences and are not findings of wrongdoing.

#### Source
[CFPB Consumer Complaint Database](https://www.consumerfinance.gov/data-research/consumer-complaints/),
public domain (CC0). This is an independent project by Cait Oliva, not affiliated with the
CFPB or any bank. [Code on GitHub](https://github.com/cyuhleavuh/bank-complaint-pipeline).
""")
