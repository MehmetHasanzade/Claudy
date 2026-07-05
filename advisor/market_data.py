"""Market data via Yahoo Finance (yfinance). Free, no API key required."""

import logging

import pandas as pd
import yfinance as yf

log = logging.getLogger(__name__)

MACRO_TICKERS = [
    ("S&P 500", "^GSPC"),
    ("Nasdaq 100", "^NDX"),
    ("FTSE 100", "^FTSE"),
    ("VIX (volatility)", "^VIX"),
    ("US 10Y yield", "^TNX"),
    ("GBP/USD", "GBPUSD=X"),
    ("Brent crude", "BZ=F"),
    ("Gold", "GC=F"),
    ("Bitcoin", "BTC-USD"),
]


def download_history(tickers: list[str], period: str = "1y") -> dict[str, pd.DataFrame]:
    """Download daily OHLCV history for many tickers. Returns {ticker: DataFrame}."""
    tickers = sorted(set(tickers))
    if not tickers:
        return {}
    raw = yf.download(
        tickers,
        period=period,
        interval="1d",
        group_by="ticker",
        auto_adjust=True,
        threads=True,
        progress=False,
    )
    out: dict[str, pd.DataFrame] = {}
    if raw is None or raw.empty:
        log.warning("yfinance returned no data for %d tickers", len(tickers))
        return out
    if isinstance(raw.columns, pd.MultiIndex):
        for t in tickers:
            if t in raw.columns.get_level_values(0):
                df = raw[t].dropna(how="all")
                if not df.empty:
                    out[t] = df
    else:
        # Single-ticker download returns flat columns.
        df = raw.dropna(how="all")
        if not df.empty:
            out[tickers[0]] = df
    missing = set(tickers) - set(out)
    if missing:
        log.warning("No price history for: %s", ", ".join(sorted(missing)))
    return out


def _pct(new: float, old: float) -> float | None:
    if old in (None, 0) or pd.isna(old) or pd.isna(new):
        return None
    return round((new / old - 1) * 100, 2)


def macro_snapshot() -> list[dict]:
    """Latest level + 1-day and ~1-month change for macro indicators."""
    hist = download_history([t for _, t in MACRO_TICKERS], period="3mo")
    rows = []
    for label, ticker in MACRO_TICKERS:
        df = hist.get(ticker)
        if df is None or "Close" not in df or df["Close"].dropna().empty:
            continue
        close = df["Close"].dropna()
        last = float(close.iloc[-1])
        chg_1d = _pct(last, float(close.iloc[-2])) if len(close) >= 2 else None
        chg_1m = _pct(last, float(close.iloc[-22])) if len(close) >= 22 else None
        rows.append({
            "label": label,
            "ticker": ticker,
            "level": round(last, 2),
            "chg_1d_pct": chg_1d,
            "chg_1m_pct": chg_1m,
        })
    return rows


def gbp_usd_rate(macro: list[dict]) -> float | None:
    for row in macro:
        if row["ticker"] == "GBPUSD=X":
            return row["level"]
    return None
