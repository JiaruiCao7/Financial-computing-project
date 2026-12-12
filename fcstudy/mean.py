"""Model selection on chronological folds and one-step forecasts in price units."""

import warnings
from itertools import product

import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA

ORIGINAL = (1, 1, 2)
FOLDS = (2022, 2023, 2024)


def fit_arima(prices, order):
    # A linear time trend in levels allows drift after first differencing.
    return ARIMA(np.asarray(prices, dtype=float), order=order, trend="t").fit(
        method_kwargs={"maxiter": 200}
    )


def one_step(fit, observed):
    """The filter predicts y[t] before incorporating y[t]. No smoothing or refits."""
    return np.asarray(fit.extend(np.asarray(observed, dtype=float)).fittedvalues)


def select(prices, orders=None):
    """Accept only candidates that converged in every development fold."""
    if prices.index.max().year > max(FOLDS):
        raise ValueError("Selection may only see the development sample")
    if orders is None:
        orders = [(p, 1, q) for p, q in product(range(4), repeat=2)]
    rows = []
    for order in orders:
        p, d, q = order
        for year in FOLDS:
            train = prices[prices.index.year < year]
            valid = prices[prices.index.year == year]
            if train.empty or valid.empty:
                raise ValueError("Incomplete fold")
            row = dict(
                p=p,
                d=d,
                q=q,
                year=year,
                n=len(valid),
                last_train=train.index[-1].date(),
                first_target=valid.index[0].date(),
                converged=False,
            )
            with warnings.catch_warnings(record=True) as messages:
                warnings.simplefilter("always")
                try:
                    fitted = fit_arima(train, order)
                    pred = one_step(fitted, valid)
                    row.update(
                        converged=bool(
                            fitted.mle_retvals["converged"] and np.isfinite(pred).all()
                        ),
                        aic=fitted.aic,
                        bic=fitted.bic,
                        rmse=np.sqrt(np.mean((pred - valid.to_numpy()) ** 2)),
                    )
                except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
                    row["error"] = str(exc)
            row["warnings"] = " | ".join(sorted({str(msg.message) for msg in messages}))
            rows.append(row)
    folds = pd.DataFrame(rows)
    if not folds.converged.any():
        raise RuntimeError("No successful fits")
    folds["points_squared"] = folds.n * folds.rmse**2
    scores = (
        folds.groupby(["p", "d", "q"])
        .agg(
            eligible=("converged", "all"), sse=("points_squared", "sum"), n=("n", "sum")
        )
        .reset_index()
    )
    scores["pooled_rmse"] = np.sqrt(scores.sse / scores.n).where(scores.eligible)
    scores = scores.sort_values(["pooled_rmse", "p", "q"]).drop(columns="sse")
    if not scores.eligible.any():
        raise RuntimeError("No order passed all folds")
    winner = tuple(int(scores.iloc[0][k]) for k in ("p", "d", "q"))
    return winner, folds.drop(columns="points_squared"), scores


def lag_forecast(frame, cut, market):
    """OLS on simple returns. At origin t-1 only lagged information is available."""
    r = frame.pct_change(fill_method=None)
    cols = ["close", "market"] if market else ["close"]
    x = r[cols].shift(1).assign(intercept=1.0)
    beta = np.linalg.lstsq(x.iloc[2:cut], r.close.iloc[2:cut], rcond=None)[0]
    return frame.close.shift().iloc[cut:].to_numpy() * (
        1 + x.iloc[cut:].to_numpy() @ beta
    )


def predict(frame, cut, order):
    dev = frame.close.iloc[:cut]
    test = frame.close.iloc[cut:]
    out = pd.DataFrame(index=test.index)
    out["origin"] = frame.index[cut - 1 : -1]
    out["actual"] = test
    out["previous"] = frame.close.shift().iloc[cut:]
    out["drift"] = out.previous + dev.diff().mean()
    out["own_lag"] = lag_forecast(frame, cut, False)
    out["market_lag"] = lag_forecast(frame, cut, True)
    for name, spec in [("original", ORIGINAL), ("selected", order)]:
        fit = fit_arima(dev, spec)
        if not fit.mle_retvals["converged"]:
            raise RuntimeError(f"Final fit failed for {spec}")
        out[name] = one_step(fit, test)
    return out, fit
