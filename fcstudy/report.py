"""Render the report for the committed snapshot with python -m fcstudy.report."""

import json
from textwrap import wrap

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D

from .data import ROOT, checksums

INK = "#162e46"
MUTED = "#4d6579"
TEAL = "#00756c"
RUST = "#b14a28"
LINE = "#d5dfe4"
mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "svg.hashsalt": "cambricon",
        "pdf.fonttype": 42,
    }
)


def line(fig, y):
    fig.add_artist(
        Line2D([0.08, 0.92], [y, y], color=LINE, lw=0.8, transform=fig.transFigure)
    )


def page(num, section, title, deck):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(
        0.08,
        0.946,
        "FINANCIAL COMPUTING     /     " + section,
        color=TEAL,
        weight="bold",
        size=9,
    )
    fig.text(0.92, 0.946, "688256.SH", ha="right", size=9, weight="bold")
    line(fig, 0.929)
    fig.text(0.08, 0.873, title, family="DejaVu Serif", size=21)
    para(fig, 0.846, deck)
    line(fig, 0.074)
    fig.text(
        0.08,
        0.047,
        "JIARUI CAO     /     BNBU                                      2 JAN – 30 APR 2025",
        size=8.5,
        color=MUTED,
    )
    fig.text(0.92, 0.047, f"{num:02d}    /    03", ha="right", size=9, weight="bold")
    return fig


def para(fig, y, body):
    fig.text(0.08, y, "\n".join(wrap(body, 86)), va="top", size=10.35, linespacing=1.46)


def heading(fig, y, title):
    fig.text(0.08, y, title, weight="bold", color=TEAL, size=12.4)


def table(fig, y, head, rows, x):
    for i, row in enumerate([head] + rows):
        for j, value in enumerate(row):
            fig.text(
                x[j],
                y,
                str(value),
                ha="left" if j == 0 else "right",
                size=9.7 if i else 9.1,
                weight="normal" if i else "bold",
                color=INK if i else TEAL,
            )
        line(fig, y - 0.009)
        y -= 0.032


def plot(ax, frame, kind):
    dates = pd.to_datetime(frame.index)
    xs = np.arange(len(frame))
    if kind == "gain":
        y = frame.squared_gain.to_numpy()
        ax.bar(xs, y, width=0.81, color=np.where(y > 0, TEAL, RUST))
        ax.axhline(0, lw=0.8, color=INK)
        ax.set_ylim(-850, 930)
        ax.set_yticks([-600, -300, 0, 300, 600])
        for i in (y.argmin(), y.argmax()):
            ax.text(
                i,
                y[i] + np.sign(y[i]) * 92,
                dates[i].strftime("%d %b").lstrip("0"),
                color=TEAL if y[i] > 0 else RUST,
                ha="center",
                weight="bold",
                size=9,
            )
    else:
        low = frame.scaled_garch_lower
        high = frame.scaled_garch_upper
        missed = ~frame.actual.between(low, high)
        ax.fill_between(xs, low, high, color="#c6e8e4")
        ax.plot(xs, frame.actual, color=INK, lw=1.6)
        ax.scatter(xs[missed], frame.actual[missed], s=24, color=RUST, zorder=3)
        ax.set_yticks([500, 600, 700, 800, 900])
    ax.set_xlim(-1, len(frame))
    ax.grid(axis="y", color=LINE, lw=0.6)
    ax.set_axisbelow(True)
    ticks = np.flatnonzero(~dates.to_period("M").duplicated())
    ax.set_xticks(
        [*ticks, len(frame) - 1],
        [dates[i].strftime("%d %b").lstrip("0") for i in [*ticks, -1]],
    )
    ax.tick_params(length=0, pad=5, labelsize=9)


def render():
    src = ROOT / "results"
    meta = json.loads((src / "fit.json").read_text())
    if meta["sha256_lf"] != checksums() or meta["selected_order"] != [2, 1, 0]:
        raise ValueError("Review the accompanying narrative for this new analysis")
    p = pd.read_csv(src / "point.csv", index_col="model")
    v = pd.read_csv(src / "intervals.csv", index_col="method")
    f = pd.read_csv(src / "forecasts.csv", index_col="date")
    g = pd.read_csv(src / "influence.csv", index_col="date")
    figures = ROOT / "figures"
    reports = ROOT / "reports"
    figures.mkdir(exist_ok=True)
    reports.mkdir(exist_ok=True)
    for frame, kind, title, subtitle in [
        (
            g,
            "gain",
            "Which days changed the comparison?",
            "Squared error saved by ARIMA (CNY²)   /   Green favours ARIMA. Orange favours the previous close.",
        ),
        (
            f,
            "band",
            "How wide was the 90% prediction interval?",
            "Scaled GARCH band   /   The line shows the actual close in CNY. Orange dots mark misses.",
        ),
    ]:
        fig = plt.figure(figsize=(9.5, 3.75))
        fig.text(0.08, 0.89, title, weight="bold", size=15)
        fig.text(0.08, 0.809, subtitle, size=10, color=MUTED)
        plot(fig.add_axes([0.08, 0.13, 0.875, 0.62]), frame, kind)
        fig.savefig(figures / f"{kind}.svg", metadata={"Date": None})
        plt.close(fig)
    with PdfPages(
        reports / "cambricon_forecasts.pdf",
        metadata={
            "Title": "Can ARIMA beat yesterday’s close?",
            "Author": "Jiarui Cao",
            "CreationDate": None,
        },
    ) as pdf:
        fig = page(
            1,
            "PRICE FORECASTS",
            "Can ARIMA beat yesterday’s close?",
            "I got two different answers from the same 78 forecasts. ARIMA had a slightly lower root mean squared error, but carrying the last close forward was closer on 46 days. So I checked which days made the difference.",
        )
        heading(fig, 0.744, "Daily reduction in squared error, CNY²")
        plot(fig.add_axes([0.15, 0.484, 0.74, 0.237]), g, "gain")
        fig.text(
            0.08,
            0.437,
            "Green favours ARIMA(2,1,0). Orange favours the previous close. Each bar is one session.",
            size=9,
            color=MUTED,
        )
        heading(fig, 0.381, "What happened on 9 April?")
        a = f.loc["2025-04-09"]
        b = g.loc["2025-04-09"]
        para(
            fig,
            0.36,
            f"The close rose from CNY {a.previous:.2f} to {a.actual:.2f}. ARIMA forecast {a.selected:.2f}. Both forecasts missed most of the rise, but ARIMA came CNY {b.absolute_gain:.2f} closer. That saved {b.squared_gain:.1f} CNY² in squared error on one day, against {g.squared_gain.sum():.1f} CNY² over all 78 days.",
        )
        heading(fig, 0.237, "How much did that one day matter?")
        para(
            fig,
            0.215,
            f"I left each day out of the score in turn, keeping the forecasts fixed. Without 9 April, the RMSE advantage fell from {p.loc['previous', 'rmse'] - p.loc['selected', 'rmse']:.3f} to {b.rmse_gain_without:.4f} CNY. The full comparison includes that day. This check tells me how sensitive the result is to the choice of dates.",
        )
        pdf.savefig(fig)
        fig = page(
            2,
            "EVALUATION",
            "What was known at the time?",
            "I matched 1,160 daily closes for Cambricon and the Shanghai Composite by trading date. For the first forecast on 2 January 2025, the last available close was CNY 658.00 on 31 December 2024. The forecast was CNY 653.57. The close was CNY 645.62.",
        )
        heading(fig, 0.739, "One trading session ahead, 2 January to 30 April 2025")
        names = [
            "Previous close",
            "Price drift",
            "Lagged stock return",
            "+ lagged index return",
            "Original order (1,1,2)",
            "Selected order (2,1,0)",
        ]
        rows = [
            [
                n,
                f"{r.mae:.2f}",
                f"{r.rmse:.2f}",
                f"{r.mape_pct:.2f}%",
                f"{int(r.hits)}/{int(r.calls)}" if r.calls else "No call",
            ]
            for n, (_, r) in zip(names, p.iterrows())
        ]
        table(
            fig,
            0.697,
            ["Model", "MAE", "RMSE", "MAPE", "Direction"],
            rows,
            [0.08, 0.498, 0.63, 0.76, 0.917],
        )
        fig.text(
            0.08,
            0.467,
            "MAE and RMSE are in CNY per share. Direction counts correct calls relative to the last close.",
            size=9,
            color=MUTED,
        )
        heading(fig, 0.413, "How I chose the order")
        para(
            fig,
            0.39,
            "I fitted 16 ARIMA orders to the history before each of 2022, 2023 and 2024. I picked the lowest pooled RMSE over those 726 forecasts. I then fitted that order through December 2024 and updated its state after each new observation. The coefficients stayed fixed. The original coursework had already examined the 2025 dates, so this is a retrospective comparison.",
        )
        heading(fig, 0.237, "What changed when I added the index?")
        para(
            fig,
            0.215,
            "The two return regressions differ by one variable, the previous session’s index return. Adding it raised the number of correct directions from 36 to 39, but mean absolute error rose by CNY 0.04. The five-session block bootstrap interval for the MAE change runs from −0.31 to 0.41. I cannot separate that small change from sampling variation here.",
        )
        pdf.savefig(fig)
        fig = page(
            3,
            "UNCERTAINTY",
            "How often did the interval miss?",
            "I kept the same ARIMA forecast and changed how I estimated its uncertainty. A fixed band based on past errors covered only 36 closes. Allowing the width to change helped, even with a simple average of the last 20 squared errors.",
        )
        heading(fig, 0.746, "Actual close and scaled GARCH prediction interval, CNY")
        plot(fig.add_axes([0.15, 0.553, 0.74, 0.177]), f, "band")
        fig.text(
            0.08,
            0.511,
            "The shaded band targets 90% coverage. Nine closes fell outside it, marked in orange.",
            size=9,
            color=MUTED,
        )
        names = [
            "Fixed variance",
            "Last 20 errors",
            "EWMA",
            "GARCH in CNY",
            "Scaled GARCH",
        ]
        rows = [
            [
                n,
                f"{int(r.inside)}/78",
                f"{r.width:.1f}",
                f"{r.qlike:.2f}",
                f"{r.interval_score:.1f}",
            ]
            for n, (_, r) in zip(names, v.iterrows())
        ]
        table(
            fig,
            0.46,
            ["Variance model", "Inside", "Width", "QLIKE", "Interval score"],
            rows,
            [0.08, 0.438, 0.57, 0.703, 0.917],
        )
        fig.text(
            0.08,
            0.258,
            "Lower scores are better. Width and interval score are in CNY. Wider intervals incur a penalty.",
            size=9,
            color=MUTED,
        )
        heading(fig, 0.208, "Why scale the errors?")
        para(
            fig,
            0.186,
            "A CNY 10 miss has a different meaning at CNY 100 and CNY 700. Dividing errors by the last close moved GARCH persistence from the boundary near 1 to 0.90. That helped interpretation. It still left the 20-session average with a lower QLIKE on this sample.",
        )
        pdf.savefig(fig)
    plt.close("all")


if __name__ == "__main__":
    render()
