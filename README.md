# Claudy — AI Investment Advisor & Portfolio Monitor

Claudy is a self-hosted research tool for a UK investor using **Trading 212**. Every day it does
what a professional investor would: reads the macro picture, scans prices and momentum across a
universe of Trading 212-tradeable instruments, pulls in news headlines, reviews **your portfolio**,
and produces a report with:

- **Top 5 highest-probability ideas**, each with conviction, a suggested holding horizon, the
  thesis, key risks and an explicit exit trigger
- **Per-holding actions** for your portfolio: hold / add / trim / sell / watch, with rationale
- A macro/market overview and a quant leaderboard for transparency

The heavy reasoning is done by **Claude** (Anthropic API). Without an API key the tool still works
in quant-only mode (momentum/trend rankings with template rationale).

> ⚠️ **Not financial advice.** This is a research and education tool. You make your own decisions
> and execute trades yourself on Trading 212.

## How it works

```
Yahoo Finance prices (1y daily)      RSS news (BBC, CNBC, Yahoo)
        │                                     │
        ▼                                     ▼
 Quant engine ──► composite score      headlines per ticker + market
 (1/3/6m momentum, 50/200-day trend,          │
  volatility penalty, RSI)                    │
        │                                     │
        └────────────┬────────────────────────┘
                     ▼
        Claude (claude-opus-4-8) — macro + news + quant + your portfolio
                     │
                     ▼
        Structured daily report (JSON + web dashboard)
```

The universe (~70 instruments in `advisor/universe.py`) contains US large caps, FTSE stocks, and
**LSE-listed UCITS ETFs** — the funds UK retail investors can actually buy on Trading 212 (US-domiciled
ETFs are unavailable under PRIIPs rules). Edit the file to add anything else Trading 212 offers;
any Yahoo Finance ticker works. Your portfolio tickers are always priced even if outside the universe.

## Setup

Requires Python 3.10+.

```bash
git clone https://github.com/MehmetHasanzade/Claudy.git
cd Claudy
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Enable the AI layer (get a key at https://platform.claude.com)
export ANTHROPIC_API_KEY=sk-ant-...
```

## Run

```bash
python -m advisor serve          # web UI at http://127.0.0.1:8000
```

Then in the browser:

1. **Portfolio** → add each holding you have on Trading 212 (ticker in Yahoo format: `AAPL`,
   `VUAG.L`, `SHEL.L`…, quantity, optional average price). Update it whenever you trade.
2. Hit **Run analysis now**. The first run takes a few minutes (downloads a year of history for
   the whole universe, fetches news, then runs the AI analysis).
3. Read the report on the **Dashboard**; older reports are under **History**.

While the server is running, an analysis is scheduled **every day at 06:45 Europe/London** so a
fresh report is waiting for you each morning. One-off runs also work headless (cron-friendly):

```bash
python -m advisor analyze
```

## Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | Enables the Claude analysis layer |
| `ADVISOR_MODEL` | `claude-opus-4-8` | Claude model for analysis |
| `ADVISOR_DAILY_TIME` | `06:45` | Daily run time (`HH:MM`); empty string disables the scheduler |
| `ADVISOR_TIMEZONE` | `Europe/London` | Timezone for the schedule |
| `ADVISOR_CANDIDATES` | `25` | Top-N quant candidates handed to the AI |
| `ADVISOR_NO_AI` | — | Set to `1` to force quant-only reports |
| `ADVISOR_DATA_DIR` | `./data` | Where portfolio + reports are stored |

## Data & storage

Everything lives in `./data` (gitignored): `portfolio.json` (your holdings),
`reports/*.json` (full history of every analysis), `latest.json`. All data stays on your machine;
the only external calls are Yahoo Finance, the RSS feeds, and the Anthropic API.

## Extending

- **Universe** — add/remove instruments in `advisor/universe.py`.
- **Signals** — scoring weights live in `advisor/signals.py` (`score_universe`).
- **Advisor persona** — the system prompt in `advisor/ai.py` controls risk appetite, style,
  diversification rules. Tune it to your preferences (e.g. "I am maximally risk-tolerant" or
  "prefer dividend payers").
- **Trading 212 API** — T212 has a read-only equity API; auto-importing the portfolio from it is a
  natural next step (`advisor/portfolio.py` is the integration point).
