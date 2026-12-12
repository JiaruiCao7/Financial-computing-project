import json
import shutil

import numpy as np
import pandas as pd
import pytest

from fcstudy.data import INDEX, ROOT, STOCK, checksums, load
from fcstudy.evaluate import block_interval, influence, scores
from fcstudy.mean import fit_arima, one_step, predict, select
from fcstudy.run import run
from fcstudy.variance import score_intervals, variance_paths


@pytest.fixture(scope="module")
def frame():
    return load()


@pytest.fixture(scope="module")
def fitted(frame):
    return predict(frame, 1082, (2, 1, 0))


def test_snapshots(frame):
    assert (
        checksums() == json.loads((ROOT / "results/fit.json").read_text())["sha256_lf"]
    )
    assert len(frame) == 1160 and frame.index.is_monotonic_increasing
    assert not frame.isna().any().any()


@pytest.mark.parametrize(
    "fault", ["duplicate", "missing_index", "invalid_price", "wrong_previous"]
)
def test_reject_bad_data(tmp_path, fault):
    s = pd.read_csv(ROOT / STOCK)
    m = pd.read_csv(ROOT / INDEX)
    if fault == "duplicate":
        s.loc[1, "trade_date"] = s.loc[0, "trade_date"]
    if fault == "missing_index":
        m = m.iloc[1:]
    if fault == "invalid_price":
        s.loc[5, "close"] = -1
    if fault == "wrong_previous":
        s.loc[3, "pre_close"] += 5
    s.to_csv(tmp_path / STOCK, index=False)
    m.to_csv(tmp_path / INDEX, index=False)
    with pytest.raises(ValueError):
        load(tmp_path)


def test_forbid_selection_on_test(frame):
    with pytest.raises(ValueError, match="development"):
        select(frame.close)


def test_first_day_and_origins(frame, fitted):
    f, fit = fitted
    assert len(f) == 78 and f.index[0] == pd.Timestamp("2025-01-02")
    assert f.origin.iloc[0] == pd.Timestamp("2024-12-31")
    assert (f.origin < f.index).all()
    np.testing.assert_array_equal(f.previous, frame.close.iloc[1081:-1])
    assert f.selected.iloc[0] == pytest.approx(fit.forecast(1)[0])


@pytest.mark.parametrize("order", [(2, 1, 0), (1, 1, 2)])
def test_filter_matches_sequential_forecasts(frame, order):
    price = frame.close.to_numpy()
    fit = fit_arima(price[:1082], order)
    expected = one_step(fit, price[1082:1090])
    for actual, pred in zip(price[1082:1090], expected):
        assert pred == pytest.approx(fit.forecast(1)[0], abs=1e-6)
        fit = fit.append([actual], refit=False)


def test_change_target_and_future(frame, fitted):
    before, fit = fitted
    modified = frame.copy()
    modified.iloc[1090:] *= 1.15
    after, other = predict(modified, 1082, (2, 1, 0))
    pd.testing.assert_frame_equal(
        before.iloc[:9].drop(columns="actual"), after.iloc[:9].drop(columns="actual")
    )
    a, _ = variance_paths(frame.close.iloc[:1082], fit, before)
    b, _ = variance_paths(frame.close.iloc[:1082], other, after)
    pd.testing.assert_frame_equal(a.iloc[:9], b.iloc[:9])
    assert a.garch.iloc[9] != b.garch.iloc[9]


def test_garch_and_bands(frame, fitted):
    pred, fit = fitted
    v, p = variance_paths(frame.close.iloc[:1082], fit, pred)
    raw = p["garch"]
    first_error = pred.actual.iloc[0] - pred.selected.iloc[0]
    assert v.garch.iloc[1] == pytest.approx(
        raw["omega"] + raw["alpha"] * first_error**2 + raw["beta"] * v.garch.iloc[0]
    )
    assert v.rolling20.iloc[0] == pytest.approx(np.mean(fit.resid[-20:] ** 2))
    score, bounds = score_intervals(pred, v)
    for k in v:
        lo, hi = bounds[k + "_lower"], bounds[k + "_upper"]
        np.testing.assert_allclose((lo + hi) / 2, pred.selected)
        assert (hi > lo).all()
        assert (
            pred.actual.between(lo, hi).sum()
            == score.set_index("method").loc[k, "inside"]
        )


def test_direction_uses_previous_close(fitted):
    p = fitted[0].iloc[:2].copy()
    p["previous"] = [100.0, 110.0]
    p["actual"] = [110.0, 108.0]
    p["selected"] = [101.0, 109.0]
    s = scores(p).set_index("model")
    assert s.loc["selected", "hits"] == 2
    assert np.isnan(s.loc["previous", "accuracy"])


def test_block_and_influence(fitted):
    np.testing.assert_allclose(block_interval(np.ones(78), 5), [1, 1])
    f = fitted[0]
    drop = f.iloc[1:]
    s = scores(drop).set_index("model")
    assert influence(f).rmse_gain_without.iloc[0] == pytest.approx(
        s.loc["previous", "rmse"] - s.loc["selected", "rmse"]
    )


def test_reproduce(tmp_path):
    for path in [STOCK, INDEX]:
        shutil.copyfile(ROOT / path, tmp_path / path)
    daily, point, intervals, paired = run(tmp_path)
    folds = pd.read_csv(tmp_path / "results/folds.csv")
    assert len(folds) == 48 and (folds.last_train < folds.first_target).all()
    assert folds.year.max() == 2024
    assert len(daily) == 78
    for name, current in [
        ("point", point),
        ("intervals", intervals),
        ("paired", paired),
    ]:
        ref = pd.read_csv(ROOT / f"results/{name}.csv")
        pd.testing.assert_frame_equal(
            current, ref, check_dtype=False, rtol=0.001, atol=0.001
        )
