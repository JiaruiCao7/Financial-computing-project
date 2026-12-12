"""Paired scoring with yesterday's observed close as the directional reference."""

import warnings

import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tools.sm_exceptions import InterpolationWarning
from statsmodels.tsa.stattools import adfuller, kpss

from .variance import METHODS

MODELS = ("previous", "drift", "own_lag", "market_lag", "original", "selected")


def scores(forecasts):
    rows = []
    actual = forecasts.actual
    realised = np.sign(actual - forecasts.previous)
    for name in MODELS:
        pred = forecasts[name]
        err = pred - actual
        calls = np.sign(pred - forecasts.previous)
        called = calls != 0
        hits = (calls == realised) & called
        rows.append(
            dict(
                model=name,
                n=len(err),
                mae=err.abs().mean(),
                rmse=np.sqrt(np.mean(err**2)),
                mape_pct=100 * (err / actual).abs().mean(),
                calls=called.sum(),
                hits=hits.sum(),
                accuracy=hits.sum() / called.sum() if called.any() else np.nan,
            )
        )
    return pd.DataFrame(rows)


def block_interval(difference, block, reps=5000, seed=688256):
    """Paired circular block bootstrap of the mean loss difference."""
    x = np.asarray(difference)
    n = len(x)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, (reps, (n + block - 1) // block))
    indices = (starts[:, :, None] + np.arange(block)) % n
    means = x[indices.reshape(reps, -1)[:, :n]].mean(axis=1)
    return np.quantile(means, [0.025, 0.975])


def comparisons(pred, v):
    rows = []

    def record(metric, method, reference, delta):
        for block in (3, 5, 10):
            low, high = block_interval(delta, block)
            rows.append(
                dict(
                    metric=metric,
                    method=method,
                    reference=reference,
                    delta=delta.mean(),
                    block=block,
                    low=low,
                    high=high,
                )
            )

    for name, reference in [
        ("selected", "previous"),
        ("original", "previous"),
        ("market_lag", "own_lag"),
    ]:
        record(
            "MAE",
            name,
            reference,
            (pred[name] - pred.actual).abs() - (pred[reference] - pred.actual).abs(),
        )
    err2 = (pred.actual - pred.selected) ** 2
    loss = {k: np.log(v[k]) + err2 / v[k] for k in METHODS}
    for name in ("garch", "scaled_garch"):
        for other in ("constant", "rolling20", "ewma"):
            record("QLIKE", name, other, loss[name] - loss[other])
    return pd.DataFrame(rows)


def diagnostics(train, fit, order):
    rows = []
    for name, x in [
        ("close", train),
        ("change", train.diff().dropna()),
        ("return", train.pct_change().dropna()),
    ]:
        adf = adfuller(x, regression="c", autolag="AIC", result_object=False)
        with warnings.catch_warnings(record=True) as alerts:
            warnings.simplefilter("always", InterpolationWarning)
            kp = kpss(x, regression="c", nlags="auto")
        rows.append(
            dict(
                series=name,
                adf_stat=adf[0],
                adf_p=adf[1],
                adf_lags=adf[2],
                kpss_stat=kp[0],
                kpss_p=kp[1],
                kpss_lags=kp[2],
                kpss_bound=(">=" if kp[1] == 0.1 else "<=") if alerts else "=",
            )
        )
    e = np.asarray(fit.resid)[1:]
    df = order[0] + order[2]
    checks = []
    for lag in [10, 20]:
        checks.append(
            dict(
                lag=lag,
                ljung_box_p=acorr_ljungbox(e, lags=[lag], model_df=df).lb_pvalue.iloc[
                    0
                ],
                squared_ljung_box_p=acorr_ljungbox(e**2, lags=[lag]).lb_pvalue.iloc[0],
                arch_lm_p=het_arch(e, nlags=lag, ddof=df, result_object=False)[1],
            )
        )
    return pd.DataFrame(rows), pd.DataFrame(checks)


def influence(pred):
    """Leave one loss out at a time. Never alter the history of later forecasts."""
    prev = (pred.previous - pred.actual).abs()
    model = (pred.selected - pred.actual).abs()

    def without(sq):
        return np.sqrt((sq.sum() - sq) / (len(sq) - 1))

    return pd.DataFrame(
        dict(
            absolute_gain=prev - model,
            squared_gain=prev**2 - model**2,
            rmse_gain_without=without(prev**2) - without(model**2),
        ),
        index=pred.index,
    )
