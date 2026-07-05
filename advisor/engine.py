"""Pipeline orchestration: fetch → score → news → AI → report, plus report storage."""

import json
import logging
import threading
from datetime import datetime, timezone

from . import ai, config, market_data, news, portfolio, signals, universe

log = logging.getLogger(__name__)


class AnalysisState:
    """Shared state so the web UI can show a running/idle indicator."""

    def __init__(self):
        self._lock = threading.Lock()
        self.running = False
        self.started_at = None
        self.last_error = None

    def try_start(self) -> bool:
        with self._lock:
            if self.running:
                return False
            self.running = True
            self.started_at = datetime.now(timezone.utc)
            self.last_error = None
            return True

    def finish(self, error: str | None = None):
        with self._lock:
            self.running = False
            self.last_error = error


state = AnalysisState()


def _portfolio_rows(metrics_by_ticker: dict, gbpusd: float | None) -> tuple[list[dict], float | None]:
    """Enrich holdings with last price and a best-effort GBP value estimate."""
    rows = []
    total_gbp = 0.0
    total_known = True
    for h in portfolio.load()["holdings"]:
        t = h["ticker"]
        m = metrics_by_ticker.get(t, {})
        last = m.get("last_price")
        row = {
            "id": h["id"],
            "ticker": t,
            "name": universe.display_name(t),
            "quantity": h.get("quantity"),
            "avg_price": h.get("avg_price"),
            "notes": h.get("notes", ""),
            "last_price": last,
            "ret_1m": m.get("ret_1m"),
            "ret_3m": m.get("ret_3m"),
            "above_sma200": m.get("above_sma200"),
            "rsi_14": m.get("rsi_14"),
            "score": m.get("score"),
            "percentile": m.get("percentile"),
            "value_gbp_est": None,
        }
        if last is not None and h.get("quantity"):
            value = last * h["quantity"]
            if t.endswith(".L"):
                # LSE quotes are in pence (GBp).
                row["value_gbp_est"] = round(value / 100, 2)
            elif gbpusd:
                # Universe non-LSE tickers are USD-quoted.
                row["value_gbp_est"] = round(value / gbpusd, 2)
        if row["value_gbp_est"] is None:
            total_known = False
        else:
            total_gbp += row["value_gbp_est"]
        rows.append(row)
    total = round(total_gbp, 2) if rows and total_known else (round(total_gbp, 2) if total_gbp else None)
    return rows, total


def run_analysis() -> dict:
    """Run the full pipeline and persist the report. Returns the report dict."""
    config.ensure_dirs()
    started = datetime.now(timezone.utc)
    log.info("Analysis started")

    # 1. Prices for the universe plus any portfolio tickers outside it.
    tickers = sorted(set(universe.all_tickers()) | set(portfolio.tickers()))
    history = market_data.download_history(tickers, period="1y")
    metrics_by_ticker = {}
    for t, df in history.items():
        m = signals.compute_metrics(df)
        if m:
            metrics_by_ticker[t] = m
    if not metrics_by_ticker:
        raise RuntimeError("No market data could be fetched — check network access to Yahoo Finance.")
    signals.score_universe(metrics_by_ticker)

    # 2. Macro picture.
    macro = market_data.macro_snapshot()
    gbpusd = market_data.gbp_usd_rate(macro)

    # 3. Ranked candidate list for the AI (universe members only).
    candidates = []
    for t, m in metrics_by_ticker.items():
        if t in universe.BY_TICKER:
            candidates.append({"ticker": t, "name": universe.display_name(t),
                               "instrument_type": universe.BY_TICKER[t]["type"], **m})
    candidates.sort(key=lambda c: c["rank"])
    top_candidates = candidates[: config.CANDIDATES_FOR_AI]

    # 4. Portfolio snapshot.
    portfolio_rows, portfolio_total = _portfolio_rows(metrics_by_ticker, gbpusd)

    # 5. News for the shortlist and the market.
    market_news = news.market_headlines()
    news_tickers = sorted({c["ticker"] for c in top_candidates[:12]} | {r["ticker"] for r in portfolio_rows})
    ticker_news = news.ticker_headlines(news_tickers)

    # 6. AI analysis, quant fallback if unavailable.
    mode, model_used, error = "ai", config.MODEL, None
    if config.NO_AI:
        mode, model_used = "quant", None
        analysis = ai.fallback_analysis(macro, top_candidates, portfolio_rows, metrics_by_ticker)
    else:
        try:
            analysis = ai.run_claude_analysis(macro, top_candidates, portfolio_rows, market_news, ticker_news)
        except Exception as exc:
            log.warning("Claude analysis failed, using quant fallback: %s", exc)
            mode, model_used, error = "quant", None, f"AI layer unavailable: {exc}"
            analysis = ai.fallback_analysis(macro, top_candidates, portfolio_rows, metrics_by_ticker)

    # 7. Persist the report.
    now = datetime.now(timezone.utc)
    report = {
        "id": now.strftime("%Y-%m-%d_%H%M%S"),
        "generated_at": now.isoformat(timespec="seconds"),
        "duration_seconds": round((now - started).total_seconds(), 1),
        "mode": mode,
        "model": model_used,
        "error": error,
        "macro": macro,
        "gbp_usd": gbpusd,
        "candidates": top_candidates,
        "portfolio": portfolio_rows,
        "portfolio_total_gbp_est": portfolio_total,
        "analysis": {k: v for k, v in analysis.items() if not k.startswith("_")},
        "usage": analysis.get("_usage"),
    }
    path = config.REPORTS_DIR / f"{report['id']}.json"
    path.write_text(json.dumps(report, indent=1, default=str))
    config.LATEST_REPORT_FILE.write_text(json.dumps(report, indent=1, default=str))
    log.info("Analysis finished in %ss (mode=%s)", report["duration_seconds"], mode)
    return report


def run_analysis_background():
    """Entry point for the web UI / scheduler: guarded, never raises."""
    if not state.try_start():
        log.info("Analysis already running, skipping")
        return
    try:
        run_analysis()
        state.finish()
    except Exception as exc:
        log.exception("Analysis failed")
        state.finish(error=str(exc))


def latest_report() -> dict | None:
    if config.LATEST_REPORT_FILE.exists():
        try:
            return json.loads(config.LATEST_REPORT_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return None
    return None


def list_reports() -> list[dict]:
    config.ensure_dirs()
    out = []
    for p in sorted(config.REPORTS_DIR.glob("*.json"), reverse=True):
        out.append({"id": p.stem})
    return out


def load_report(report_id: str) -> dict | None:
    # report ids are timestamps we generated; refuse anything path-like
    if not report_id.replace("-", "").replace("_", "").isalnum():
        return None
    p = config.REPORTS_DIR / f"{report_id}.json"
    if p.exists():
        try:
            return json.loads(p.read_text())
        except (json.JSONDecodeError, OSError):
            return None
    return None
