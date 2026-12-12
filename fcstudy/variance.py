"""Conditional variance around a common, fixed price forecast."""

import numpy as np
import pandas as pd
from arch import arch_model
from scipy.stats import norm

METHODS = ("constant", "rolling20", "ewma", "garch", "scaled_garch")
Z = norm.ppf(0.95)


def garch_path(train, errors):
    fit = arch_model(
        train, mean="Zero", vol="GARCH", p=1, q=1, dist="normal", rescale=False
    ).fit(disp="off")
    if fit.convergence_flag != 0:
        raise RuntimeError("GARCH optimisation failed")
    omega, alpha, beta = fit.params.to_numpy()
    # Start with the actual final training state, even at high persistence.
    h = fit.conditional_volatility[-1] ** 2
    last = train[-1]
    path = []
    for e in errors:
        h = omega + alpha * last**2 + beta * h
        path.append(h)
        last = e
    np.testing.assert_allclose(
        path[0], fit.forecast(horizon=1).variance.iloc[-1, 0], rtol=1e-7
    )
    return np.array(path), dict(
        omega=omega, alpha=alpha, beta=beta, persistence=alpha + beta
    )


def variance_paths(train_prices, fit, forecasts):
    # Drop the first diffuse initialisation residual.
    train = np.asarray(fit.resid)[1:]
    errors = (forecasts.actual - forecasts.selected).to_numpy()
    prior = forecasts.previous.to_numpy()
    out = pd.DataFrame(index=forecasts.index)
    out["constant"] = np.mean(train**2)
    history = pd.Series(np.r_[train, errors] ** 2)
    out["rolling20"] = history.shift().rolling(20).mean().to_numpy()[len(train) :]
    out["ewma"] = (
        history.shift().ewm(alpha=0.06, adjust=False).mean().to_numpy()[len(train) :]
    )
    out["garch"], raw = garch_path(train, errors)
    # Convert back to CNY squared using the price known at the forecast origin.
    path, scaled = garch_path(
        100 * train / np.asarray(train_prices)[:-1], 100 * errors / prior
    )
    out["scaled_garch"] = path * (prior / 100) ** 2
    if not np.isfinite(out.values).all() or (out <= 0).any().any():
        raise ValueError("Invalid variance forecast")
    return out, {"garch": raw, "scaled_garch": scaled}


def score_intervals(forecasts, variances):
    err = (forecasts.actual - forecasts.selected).to_numpy()
    rows = []
    bounds = pd.DataFrame(index=forecasts.index)
    for name in METHODS:
        h = variances[name].to_numpy()
        half = Z * np.sqrt(h)
        bounds[name + "_lower"] = forecasts.selected - half
        bounds[name + "_upper"] = forecasts.selected + half
        inside = np.abs(err) <= half
        score = 2 * half + 20 * np.maximum(np.abs(err) - half, 0)
        rows.append(
            dict(
                method=name,
                qlike=np.mean(np.log(h) + err**2 / h),
                inside=inside.sum(),
                n=len(h),
                coverage=inside.mean(),
                width=np.mean(2 * half),
                interval_score=score.mean(),
            )
        )
    return pd.DataFrame(rows), bounds
