"""Read the original snapshots without requiring network access or an API key."""

from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STOCK = "cambrian_stock_data_origin.csv"
INDEX = "000001.SH.csv"


def checksums(root=ROOT):
    # Make checks independent of Git's Windows line-ending conversion.
    return {
        name: sha256((root / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for name in (STOCK, INDEX)
    }


def _ordered(df, date, fmt, cols):
    df = df.rename(columns=cols)
    df.index = pd.to_datetime(df[date].astype(str), format=fmt)
    df.index.name = "date"
    if df.empty or df.index.has_duplicates or df.index.hasnans:
        raise ValueError("Expected one row per trading date")
    ohlc = df[["open", "high", "low", "close"]].astype(float)
    if not np.isfinite(ohlc.values).all() or (ohlc <= 0).any().any():
        raise ValueError("Prices must be finite and positive")
    if (
        (ohlc.high < ohlc[["close", "open"]].max(axis=1))
        | (ohlc.low > ohlc[["close", "open"]].min(axis=1))
    ).any():
        raise ValueError("Inconsistent OHLC range")
    return df.sort_index()


def load(root=ROOT):
    stock = _ordered(pd.read_csv(root / STOCK), "trade_date", "%Y%m%d", {})
    index = _ordered(
        pd.read_csv(root / INDEX, thousands=","),
        "日期",
        "%Y-%m-%d",
        {"开盘": "open", "收盘": "close", "高": "high", "低": "low"},
    )
    if not stock.ts_code.eq("688256.SH").all() or stock.ts_code.isna().any():
        raise ValueError("Unexpected stock code")
    if not stock.index.equals(index.index):
        raise ValueError("Stock and index calendars do not match")
    if not np.allclose(
        stock.close.iloc[:-1], stock.pre_close.iloc[1:], rtol=0, atol=1e-6
    ):
        raise ValueError("Check missing dates or corporate actions before continuing")
    pct = stock.close.pct_change().iloc[1:] * 100
    if not np.allclose(pct, stock.pct_chg.iloc[1:], atol=0.000051, rtol=0):
        raise ValueError("Reported returns disagree with closing prices")
    return pd.DataFrame({"close": stock.close, "market": index.close})
