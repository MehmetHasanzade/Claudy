"""FastAPI web UI: dashboard, portfolio management, report history, daily scheduler."""

import logging
import threading
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import config, engine, portfolio, universe

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)

BASE = Path(__file__).parent
app = FastAPI(title="Claudy — AI Investment Advisor")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")


def _fmt_pct(v, digits=1):
    if v is None:
        return "—"
    return f"{v * 100:+.{digits}f}%"


templates.env.filters["pct"] = _fmt_pct


def _ctx(**kw):
    return {
        "state": engine.state,
        "universe_size": len(universe.UNIVERSE),
        **kw,
    }


@app.get("/")
def dashboard(request: Request):
    report = engine.latest_report()
    return templates.TemplateResponse(request, "dashboard.html", _ctx(report=report))


@app.post("/analyze")
def analyze():
    threading.Thread(target=engine.run_analysis_background, daemon=True).start()
    return RedirectResponse("/", status_code=303)


@app.get("/portfolio")
def portfolio_page(request: Request):
    data = portfolio.load()
    report = engine.latest_report()
    prices = {}
    if report:
        for row in report.get("portfolio", []):
            prices[row["ticker"]] = row
    return templates.TemplateResponse(
        request,
        "portfolio.html",
        _ctx(holdings=data["holdings"], updated_at=data.get("updated_at"), prices=prices),
    )


@app.post("/portfolio/add")
def portfolio_add(
    ticker: str = Form(...),
    quantity: float = Form(...),
    avg_price: str = Form(""),
    notes: str = Form(""),
):
    price = float(avg_price) if avg_price.strip() else None
    portfolio.add_holding(ticker, quantity, price, notes.strip())
    return RedirectResponse("/portfolio", status_code=303)


@app.post("/portfolio/delete/{holding_id}")
def portfolio_delete(holding_id: str):
    portfolio.remove_holding(holding_id)
    return RedirectResponse("/portfolio", status_code=303)


@app.get("/reports")
def reports_page(request: Request):
    return templates.TemplateResponse(request, "reports.html", _ctx(reports=engine.list_reports()))


@app.get("/reports/{report_id}")
def report_page(request: Request, report_id: str):
    report = engine.load_report(report_id)
    return templates.TemplateResponse(request, "dashboard.html", _ctx(report=report, archived=True))


@app.get("/status")
def status():
    return {
        "running": engine.state.running,
        "started_at": str(engine.state.started_at) if engine.state.started_at else None,
        "last_error": engine.state.last_error,
    }


def _start_scheduler():
    if not config.DAILY_TIME:
        log.info("Daily scheduler disabled (ADVISOR_DAILY_TIME is empty)")
        return
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger

        hour, minute = config.DAILY_TIME.split(":")
        scheduler = BackgroundScheduler(timezone=config.TIMEZONE)
        scheduler.add_job(
            engine.run_analysis_background,
            CronTrigger(hour=int(hour), minute=int(minute)),
            id="daily-analysis",
            coalesce=True,
            max_instances=1,
        )
        scheduler.start()
        log.info("Daily analysis scheduled at %s %s", config.DAILY_TIME, config.TIMEZONE)
    except Exception:
        log.exception("Failed to start scheduler — the app still works, run analyses manually")


@app.on_event("startup")
def on_startup():
    config.ensure_dirs()
    _start_scheduler()
