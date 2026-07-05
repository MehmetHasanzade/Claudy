"""Quantitative signals: momentum, trend, volatility, RSI, drawdown → composite score."""

import math

import numpy as np
import pandas as pd


def _ret(close: pd.Series, days: int) -> float | None:
    if len(close) <= days:
        return None
    old = float(close.iloc[-(days + 1)])
    if old == 0 or math.isnan(old):
        return None
    return float(close.iloc[-1]) / old - 1


def _rsi(close: pd.Series, period: int = 14) -> float | None:
    if len(close) < period + 1:
        return None
    delta = close.diff().dropna()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    last_gain, last_loss = float(gain.iloc[-1]), float(loss.iloc[-1])
    if math.isnan(last_gain) or math.isnan(last_loss):
        return None
    if last_loss == 0:
        return 100.0
    rs = last_gain / last_loss
    return round(100 - 100 / (1 + rs), 1)


def compute_metrics(df: pd.DataFrame) -> dict | None:
    """Per-instrument metrics from a daily OHLCV frame. None if history is too thin."""
    if df is None or "Close" not in df:
        return None
    close = df["Close"].dropna()
    if len(close) < 60:
        return None
    last = float(close.iloc[-1])
    sma50 = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else None
    sma200 = float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else None
    daily = close.pct_change().dropna().tail(60)
    vol = float(daily.std() * math.sqrt(252)) if len(daily) >= 20 else None
    high_52w = float(close.tail(252).max())
    return {
        "last_price": round(last, 4),
        "ret_1m": _ret(close, 21),
        "ret_3m": _ret(close, 63),
        "ret_6m": _ret(close, 126),
        "vol_annualized": round(vol, 4) if vol is not None else None,
        "rsi_14": _rsi(close),
        "above_sma50": (last > sma50) if sma50 else None,
        "above_sma200": (last > sma200) if sma200 else None,
        "golden_trend": (sma50 > sma200) if (sma50 and sma200) else None,
        "drawdown_from_52w_high": round(last / high_52w - 1, 4) if high_52w else None,
    }


def _zscores(values: list[float | None]) -> list[float]:
    arr = np.array([np.nan if v is None else v for v in values], dtype=float)
    mean = np.nanmean(arr)
    std = np.nanstd(arr)
    if not np.isfinite(std) or std == 0:
        return [0.0] * len(values)
    z = (arr - mean) / std
    z = np.clip(np.nan_to_num(z, nan=0.0), -3, 3)
    return z.tolist()


def score_universe(metrics_by_ticker: dict[str, dict]) -> dict[str, dict]:
    """Attach a composite score (higher = stronger) and percentile to each ticker's metrics."""
    tickers = list(metrics_by_ticker)
    if not tickers:
        return {}
    z1 = _zscores([metrics_by_ticker[t]["ret_1m"] for t in tickers])
    z3 = _zscores([metrics_by_ticker[t]["ret_3m"] for t in tickers])
    z6 = _zscores([metrics_by_ticker[t]["ret_6m"] for t in tickers])
    zv = _zscores([metrics_by_ticker[t]["vol_annualized"] for t in tickers])

    scores = {}
    for i, t in enumerate(tickers):
        m = metrics_by_ticker[t]
        score = 0.2 * z1[i] + 0.4 * z3[i] + 0.4 * z6[i]
        if m.get("above_sma200"):
            score += 0.30
        if m.get("above_sma50"):
            score += 0.20
        if m.get("golden_trend"):
            score += 0.20
        score -= 0.25 * zv[i]
        rsi = m.get("rsi_14")
        if rsi is not None and rsi > 80:
            score -= 0.30  # overbought penalty
        scores[t] = score

    ranked = sorted(scores, key=scores.get, reverse=True)
    n = len(ranked)
    for rank, t in enumerate(ranked, start=1):
        m = metrics_by_ticker[t]
        m["score"] = round(scores[t], 3)
        m["rank"] = rank
        m["percentile"] = round(100 * (n - rank) / max(n - 1, 1))
    return metrics_by_ticker
