"""Central configuration. Everything overridable via environment variables."""

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("ADVISOR_DATA_DIR", REPO_ROOT / "data"))
REPORTS_DIR = DATA_DIR / "reports"
PORTFOLIO_FILE = DATA_DIR / "portfolio.json"
LATEST_REPORT_FILE = DATA_DIR / "latest.json"

# Claude model used for the analysis layer.
MODEL = os.environ.get("ADVISOR_MODEL", "claude-opus-4-8")

# How many top-scored candidates are handed to the AI layer.
CANDIDATES_FOR_AI = int(os.environ.get("ADVISOR_CANDIDATES", "25"))

# Daily analysis time (24h "HH:MM", Europe/London). Empty string disables the scheduler.
DAILY_TIME = os.environ.get("ADVISOR_DAILY_TIME", "06:45")
TIMEZONE = os.environ.get("ADVISOR_TIMEZONE", "Europe/London")

# Set ADVISOR_NO_AI=1 to force quant-only reports (no Claude API calls).
NO_AI = os.environ.get("ADVISOR_NO_AI", "") not in ("", "0", "false", "False")


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
