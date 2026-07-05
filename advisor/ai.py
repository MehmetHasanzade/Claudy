"""The AI analysis layer — Claude reads the quant data, news, macro picture and the
user's portfolio, and returns a structured recommendation set.

If no Anthropic API key is configured (or the call fails), the engine falls back to
a quant-only report built in `fallback_analysis`.
"""

import json
import logging

from . import config

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a senior portfolio strategist advising a UK-based retail investor who trades
exclusively through Trading 212 (Invest/ISA). You combine top-down macro analysis with
bottom-up momentum, trend and news evidence, the way a disciplined professional
multi-asset PM would.

Hard constraints:
- Only recommend instruments from the candidate list provided (all are confirmed
  available on Trading 212 UK). For fund exposure prefer the LSE-listed UCITS ETFs
  in the list — UK retail cannot buy US-domiciled ETFs.
- Recommend exactly 5 top picks, ranked by your assessment of probability-weighted
  upside over the suggested horizon. Diversify: never 5 picks from one sector/theme
  unless the evidence is overwhelming, and say so if it is.
- For every pick give a concrete suggested holding horizon (e.g. "3-6 months",
  "12+ months") and the conditions under which the thesis breaks.
- Review every current holding and assign an action: hold, add, trim, sell or watch,
  with a short evidence-based rationale. Respect position context (avg price, size).
- Weigh the quant metrics seriously (composite score blends 1/3/6-month momentum,
  trend vs 50/200-day averages, volatility penalty, RSI). Override them only with a
  stated reason (news, macro regime, crowding, mean-reversion risk).
- Be direct about uncertainty. No invented numbers: only use figures present in the
  data provided. If news headlines conflict with momentum, say which you trust and why.
- You are not a regulated financial adviser and the user knows this; keep the
  closing_notes to actionable process guidance (position sizing, review triggers),
  not legal boilerplate.
"""

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "market_overview": {
            "type": "string",
            "description": "3-6 sentence read of the current macro/market regime and what it favours.",
        },
        "top_picks": {
            "type": "array",
            "description": "Exactly 5 picks, strongest first.",
            "items": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string"},
                    "name": {"type": "string"},
                    "conviction": {"type": "string", "enum": ["high", "medium", "low"]},
                    "suggested_horizon": {"type": "string"},
                    "thesis": {"type": "string"},
                    "key_risks": {"type": "string"},
                    "exit_trigger": {"type": "string", "description": "What would invalidate the thesis."},
                },
                "required": ["ticker", "name", "conviction", "suggested_horizon", "thesis", "key_risks", "exit_trigger"],
                "additionalProperties": False,
            },
        },
        "portfolio_actions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string"},
                    "action": {"type": "string", "enum": ["hold", "add", "trim", "sell", "watch"]},
                    "rationale": {"type": "string"},
                },
                "required": ["ticker", "action", "rationale"],
                "additionalProperties": False,
            },
        },
        "watchlist": {
            "type": "array",
            "description": "Up to 5 tickers worth monitoring but not buying yet, with no commentary.",
            "items": {"type": "string"},
        },
        "closing_notes": {"type": "string"},
    },
    "required": ["market_overview", "top_picks", "portfolio_actions", "watchlist", "closing_notes"],
    "additionalProperties": False,
}


def _pct(v):
    return f"{v * 100:+.1f}%" if isinstance(v, (int, float)) else "n/a"


def build_user_payload(macro, candidates, portfolio_rows, market_news, ticker_news) -> str:
    payload = {
        "macro_indicators": macro,
        "candidates_ranked_by_quant_score": candidates,
        "current_portfolio": portfolio_rows,
        "market_headlines": market_news,
        "headlines_by_ticker": ticker_news,
    }
    return (
        "Here is today's data snapshot as JSON. Produce your daily recommendation set.\n\n"
        + json.dumps(payload, indent=1, default=str)
    )


def run_claude_analysis(macro, candidates, portfolio_rows, market_news, ticker_news) -> dict:
    """Call Claude with structured output. Raises on any failure — caller handles fallback."""
    import anthropic

    client = anthropic.Anthropic()
    user_content = build_user_payload(macro, candidates, portfolio_rows, market_news, ticker_news)

    with client.messages.stream(
        model=config.MODEL,
        max_tokens=16000,
        thinking={"type": "adaptive"},
        output_config={
            "effort": "high",
            "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA},
        },
        system=[{
            "type": "text",
            "text": SYSTEM_PROMPT,
            "cache_control": {"type": "ephemeral"},
        }],
        messages=[{"role": "user", "content": user_content}],
    ) as stream:
        message = stream.get_final_message()

    if message.stop_reason == "refusal":
        raise RuntimeError("Model refused the analysis request")
    text = next((b.text for b in message.content if b.type == "text"), None)
    if not text:
        raise RuntimeError(f"No text block in response (stop_reason={message.stop_reason})")
    analysis = json.loads(text)
    analysis["_usage"] = {
        "input_tokens": message.usage.input_tokens,
        "output_tokens": message.usage.output_tokens,
    }
    return analysis


def fallback_analysis(macro, candidates, portfolio_rows, metrics_by_ticker) -> dict:
    """Quant-only report used when the Claude API is unavailable."""
    picks = []
    for c in candidates[:5]:
        m = c
        trend_bits = []
        if m.get("above_sma200"):
            trend_bits.append("above its 200-day average")
        if m.get("golden_trend"):
            trend_bits.append("50-day above 200-day (uptrend)")
        trend = ", ".join(trend_bits) or "mixed trend signals"
        picks.append({
            "ticker": c["ticker"],
            "name": c.get("name", c["ticker"]),
            "conviction": "medium",
            "suggested_horizon": "3-6 months (momentum-based)",
            "thesis": (
                f"Ranked #{m.get('rank')} of the universe by quant composite score. "
                f"Returns: 1m {_pct(m.get('ret_1m'))}, 3m {_pct(m.get('ret_3m'))}, "
                f"6m {_pct(m.get('ret_6m'))}; {trend}."
            ),
            "key_risks": (
                f"Annualised volatility {_pct(m.get('vol_annualized'))}; "
                f"RSI(14) {m.get('rsi_14', 'n/a')}. Momentum strategies underperform at regime turns."
            ),
            "exit_trigger": "Close below its 200-day moving average, or score dropping out of the top quartile.",
        })

    actions = []
    for row in portfolio_rows:
        m = metrics_by_ticker.get(row["ticker"], {})
        pctile = m.get("percentile")
        if pctile is None:
            actions.append({"ticker": row["ticker"], "action": "watch",
                            "rationale": "No sufficient price history in this run — review manually."})
        elif pctile >= 60 and m.get("above_sma200"):
            actions.append({"ticker": row["ticker"], "action": "hold",
                            "rationale": f"Strong quant standing ({pctile}th percentile) and above its 200-day average."})
        elif pctile <= 25 and m.get("above_sma200") is False:
            actions.append({"ticker": row["ticker"], "action": "trim",
                            "rationale": f"Weak quant standing ({pctile}th percentile) and below its 200-day average."})
        else:
            actions.append({"ticker": row["ticker"], "action": "hold",
                            "rationale": f"Middling quant standing ({pctile}th percentile); no strong signal either way."})

    vix = next((r for r in macro if r["ticker"] == "^VIX"), None)
    overview = "Quant-only report (Claude API not configured or unavailable). "
    if vix:
        overview += f"VIX at {vix['level']} ({_pct((vix.get('chg_1m_pct') or 0) / 100)} on the month). "
    overview += "Rankings reflect 1/3/6-month momentum, trend versus 50/200-day averages, and a volatility penalty."

    return {
        "market_overview": overview,
        "top_picks": picks,
        "portfolio_actions": actions,
        "watchlist": [c["ticker"] for c in candidates[5:10]],
        "closing_notes": (
            "Set ANTHROPIC_API_KEY to enable the full AI analysis (macro + news reasoning). "
            "Quant rankings alone are a screen, not a recommendation."
        ),
    }
