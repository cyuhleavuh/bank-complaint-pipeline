"""Plotly charts for the dashboard, sharing one style."""
import pandas as pd
import plotly.graph_objects as go

import config

BLUE = "#257de0"
RED = "#ec4647"
MUTED = "#c2c2c2"
INK = "#191919"
SECONDARY = "#666666"
GRID = "#e7e7e7"


def style(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=24, t=32, b=8),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(color=SECONDARY, size=13),
        hoverlabel=dict(bgcolor="#ffffff", font_color=INK),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None),
        bargap=0.35,
        barcornerradius=4,
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True)
    return fig


def volume_trend(table: pd.DataFrame) -> go.Figure:
    """Weekly complaints against a normal week, with unusual weeks marked."""
    fig = go.Figure()
    fig.add_scatter(
        x=table["week_start"], y=table["normal"], name="Normal week",
        mode="lines", line=dict(color="#8a8a8a", width=2, dash="dot"),
        hovertemplate="%{y:,.0f}",
    )
    fig.add_scatter(
        x=table["week_start"], y=table["complaints"], name="Complaints",
        mode="lines", line=dict(color=BLUE, width=2), hovertemplate="%{y:,}",
    )
    unusual = table[table["is_warning"]]
    if not unusual.empty:
        fig.add_scatter(
            x=unusual["week_start"], y=unusual["complaints"],
            name=f"More than {config.WARNING_PCT}% from normal", mode="markers",
            marker=dict(color=RED, size=11, symbol="diamond",
                        line=dict(color="#ffffff", width=2)),
            customdata=unusual["pct_vs_normal"],
            hovertemplate="%{customdata:+.1f}%",
        )
    style(fig, 360).update_layout(hovermode="x unified")
    fig.update_xaxes(showgrid=False, hoverformat="Week of %b %d, %Y")
    fig.update_yaxes(rangemode="tozero", tickformat=",")
    return fig


def relief_trend(table: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Scatter(
        x=table["week_start"], y=table["relief_rate"], mode="lines",
        line=dict(color=BLUE, width=2),
        hovertemplate="Eight weeks to week of %{x|%b %d, %Y}<br>%{y:.1f}%<extra></extra>",
    ))
    style(fig, 280)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(rangemode="tozero", ticksuffix="%")
    return fig


def driver_bars(products: pd.Series) -> go.Figure:
    """Complaints above or below normal, by product."""
    products = products.sort_values()
    fig = go.Figure(go.Bar(
        x=products.values, y=products.index, orientation="h",
        marker_color=[RED if value > 0 else BLUE for value in products],
        text=[f"{value:+.1f}" for value in products],
        textposition="outside", textfont_color=INK, cliponaxis=False,
        hovertemplate="%{y}: %{x:+.1f} complaints<extra></extra>",
    ))
    style(fig, 60 + 38 * len(products))
    fig.update_xaxes(zeroline=True, zerolinecolor=MUTED, showticklabels=False,
                     showgrid=False)
    fig.update_yaxes(showgrid=False)
    widest = max(products.abs().max(), 1)
    fig.update_xaxes(range=[min(products.min(), 0) - widest * 0.2,
                            max(products.max(), 0) + widest * 0.2])
    return fig


def bank_bars(values: pd.Series, selected: str, number_format: str,
              limit: float | None = None) -> go.Figure:
    """One bar per bank, with the selected bank highlighted."""
    values = values.sort_values()
    fig = go.Figure(go.Bar(
        x=values.values, y=values.index, orientation="h",
        marker_color=[BLUE if bank == selected else MUTED for bank in values.index],
        customdata=[f"{value:{number_format}}%" for value in values],
        hovertemplate="%{y}: %{customdata}<extra></extra>",
    ))
    style(fig, 300)
    fig.update_yaxes(showgrid=False)
    # Labels get a white background so the warning lines never cross them
    for name, value in values.items():
        fig.add_annotation(
            x=value, y=name, text=f"{value:{number_format}}%", showarrow=False,
            xanchor="right" if value < 0 else "left", xshift=-4 if value < 0 else 4,
            font_color=INK, bgcolor="#ffffff", borderpad=1,
        )
    fig.update_xaxes(showgrid=False, showticklabels=False, zeroline=True,
                     zerolinecolor=MUTED)
    if limit:
        reach = max(values.abs().max(), limit) * 1.25
        fig.update_xaxes(range=[-reach, reach])
        for edge in (-limit, limit):
            fig.add_vline(x=edge, line=dict(color="#8a8a8a", width=1, dash="dot"),
                          annotation_text=f"{edge:+.0f}%", annotation_position="top",
                          annotation_font_color=SECONDARY)
    else:
        fig.update_xaxes(range=[0, values.max() * 1.15])
    return fig
