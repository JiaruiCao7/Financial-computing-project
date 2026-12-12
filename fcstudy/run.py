"""Rebuild the analysis offline with python -m fcstudy.run."""

import json
from pathlib import Path

import pandas as pd

from .data import ROOT, checksums, load
from .evaluate import comparisons, diagnostics, influence, scores
from .mean import predict, select
from .variance import score_intervals, variance_paths


def run(root=ROOT):
    data = load(root)
    train = data.close.loc[:"2024-12-31"]
    cut = len(train)
    if cut == len(data):
        raise ValueError("Missing evaluation period")
    order, folds, ranking = select(train)
    pred, fit = predict(data, cut, order)
    variance, params = variance_paths(train, fit, pred)
    intervals, bounds = score_intervals(pred, variance)
    tests, checks = diagnostics(train, fit, order)
    daily = pred.join(variance.add_suffix("_variance")).join(bounds)
    point = scores(pred)
    paired = comparisons(pred, variance)
    monthly = pd.concat(
        [
            scores(g).assign(month=str(month))
            for month, g in pred.groupby(pred.index.to_period("M"))
        ],
        ignore_index=True,
    )
    out = Path(root) / "results"
    out.mkdir(exist_ok=True)
    for name, df in {
        "folds": folds,
        "selection": ranking,
        "forecasts": daily.reset_index(),
        "point": point,
        "intervals": intervals,
        "stationarity": tests,
        "residuals": checks,
        "paired": paired,
        "monthly": monthly,
        "influence": influence(pred).reset_index(),
    }.items():
        df.to_csv(out / f"{name}.csv", index=False, float_format="%.12g")
    meta = {
        "sha256_lf": checksums(root),
        "development_n": cut,
        "evaluation_n": len(pred),
        "selected_order": order,
        "mean_parameters": dict(zip(fit.param_names, fit.params)),
        "variance_parameters": params,
    }
    (out / "fit.json").write_text(
        json.dumps(meta, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(f"ARIMA{order} selected before {pred.index[0].date()}")
    print(point.to_string(index=False))
    print(intervals.to_string(index=False))
    return daily, point, intervals, paired


if __name__ == "__main__":
    run()
