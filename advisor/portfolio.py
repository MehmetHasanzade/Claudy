"""Portfolio storage — a plain JSON file the user edits through the web UI."""

import json
import threading
import uuid
from datetime import datetime, timezone

from . import config

_lock = threading.Lock()

_EMPTY = {"holdings": [], "updated_at": None}


def load() -> dict:
    config.ensure_dirs()
    if not config.PORTFOLIO_FILE.exists():
        return dict(_EMPTY)
    try:
        return json.loads(config.PORTFOLIO_FILE.read_text())
    except (json.JSONDecodeError, OSError):
        return dict(_EMPTY)


def _save(data: dict) -> None:
    config.ensure_dirs()
    data["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    config.PORTFOLIO_FILE.write_text(json.dumps(data, indent=2))


def add_holding(ticker: str, quantity: float, avg_price: float | None, notes: str = "") -> dict:
    ticker = ticker.strip().upper()
    with _lock:
        data = load()
        # Merge into an existing line for the same ticker rather than duplicating it.
        for h in data["holdings"]:
            if h["ticker"] == ticker:
                old_qty = h.get("quantity") or 0
                new_qty = old_qty + quantity
                if avg_price is not None and h.get("avg_price") and new_qty > 0:
                    h["avg_price"] = round(
                        (h["avg_price"] * old_qty + avg_price * quantity) / new_qty, 4
                    )
                elif avg_price is not None:
                    h["avg_price"] = avg_price
                h["quantity"] = round(new_qty, 6)
                if notes:
                    h["notes"] = notes
                _save(data)
                return h
        holding = {
            "id": uuid.uuid4().hex[:8],
            "ticker": ticker,
            "quantity": quantity,
            "avg_price": avg_price,
            "notes": notes,
            "added_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        data["holdings"].append(holding)
        _save(data)
        return holding


def update_holding(holding_id: str, quantity: float, avg_price: float | None, notes: str) -> bool:
    with _lock:
        data = load()
        for h in data["holdings"]:
            if h["id"] == holding_id:
                h["quantity"] = quantity
                h["avg_price"] = avg_price
                h["notes"] = notes
                _save(data)
                return True
        return False


def remove_holding(holding_id: str) -> bool:
    with _lock:
        data = load()
        before = len(data["holdings"])
        data["holdings"] = [h for h in data["holdings"] if h["id"] != holding_id]
        if len(data["holdings"]) != before:
            _save(data)
            return True
        return False


def tickers() -> list[str]:
    return [h["ticker"] for h in load()["holdings"]]
