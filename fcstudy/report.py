"""Render the report for the committed snapshot with python -m fcstudy.report."""

import json

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .data import ROOT, checksums
from .render_report import render as render_pdf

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
    render_pdf(reports / "cambricon_forecasts.md")


if __name__ == "__main__":
    render()
