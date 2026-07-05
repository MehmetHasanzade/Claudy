"""The investable universe the tool scans every day.

Everything here is tradeable on Trading 212 UK. Funds are LSE-listed UCITS ETFs
(UK retail investors cannot buy US-domiciled ETFs under PRIIPs rules), stocks are
a mix of US large caps and FTSE names. Extend freely — the pipeline picks up any
Yahoo Finance ticker added here.
"""

UNIVERSE = [
    # --- LSE-listed UCITS ETFs (quoted in GBp unless noted) ---
    {"ticker": "VUAG.L", "name": "Vanguard S&P 500 (Acc)", "type": "etf", "region": "US"},
    {"ticker": "VWRP.L", "name": "Vanguard FTSE All-World (Acc)", "type": "etf", "region": "Global"},
    {"ticker": "EQQQ.L", "name": "Invesco Nasdaq-100", "type": "etf", "region": "US"},
    {"ticker": "ISF.L",  "name": "iShares Core FTSE 100", "type": "etf", "region": "UK"},
    {"ticker": "VMID.L", "name": "Vanguard FTSE 250", "type": "etf", "region": "UK"},
    {"ticker": "IITU.L", "name": "iShares S&P 500 IT Sector", "type": "etf", "region": "US"},
    {"ticker": "SGLN.L", "name": "iShares Physical Gold", "type": "etf", "region": "Global"},
    {"ticker": "EMIM.L", "name": "iShares Core EM IMI", "type": "etf", "region": "EM"},
    {"ticker": "VAGP.L", "name": "Vanguard Global Aggregate Bond (GBP hedged)", "type": "etf", "region": "Global"},
    {"ticker": "INRG.L", "name": "iShares Global Clean Energy", "type": "etf", "region": "Global"},
    {"ticker": "VHYL.L", "name": "Vanguard All-World High Dividend Yield", "type": "etf", "region": "Global"},
    {"ticker": "IWDG.L", "name": "iShares Core MSCI World (GBP hedged)", "type": "etf", "region": "Global"},

    # --- UK stocks / investment trusts (LSE, GBp) ---
    {"ticker": "SHEL.L", "name": "Shell", "type": "stock", "region": "UK"},
    {"ticker": "AZN.L",  "name": "AstraZeneca", "type": "stock", "region": "UK"},
    {"ticker": "HSBA.L", "name": "HSBC", "type": "stock", "region": "UK"},
    {"ticker": "ULVR.L", "name": "Unilever", "type": "stock", "region": "UK"},
    {"ticker": "BP.L",   "name": "BP", "type": "stock", "region": "UK"},
    {"ticker": "GSK.L",  "name": "GSK", "type": "stock", "region": "UK"},
    {"ticker": "RIO.L",  "name": "Rio Tinto", "type": "stock", "region": "UK"},
    {"ticker": "REL.L",  "name": "RELX", "type": "stock", "region": "UK"},
    {"ticker": "LSEG.L", "name": "London Stock Exchange Group", "type": "stock", "region": "UK"},
    {"ticker": "BARC.L", "name": "Barclays", "type": "stock", "region": "UK"},
    {"ticker": "LLOY.L", "name": "Lloyds Banking Group", "type": "stock", "region": "UK"},
    {"ticker": "BATS.L", "name": "British American Tobacco", "type": "stock", "region": "UK"},
    {"ticker": "DGE.L",  "name": "Diageo", "type": "stock", "region": "UK"},
    {"ticker": "NG.L",   "name": "National Grid", "type": "stock", "region": "UK"},
    {"ticker": "RR.L",   "name": "Rolls-Royce", "type": "stock", "region": "UK"},
    {"ticker": "BA.L",   "name": "BAE Systems", "type": "stock", "region": "UK"},
    {"ticker": "SMT.L",  "name": "Scottish Mortgage Investment Trust", "type": "trust", "region": "Global"},

    # --- US stocks (USD) ---
    {"ticker": "AAPL",  "name": "Apple", "type": "stock", "region": "US"},
    {"ticker": "MSFT",  "name": "Microsoft", "type": "stock", "region": "US"},
    {"ticker": "NVDA",  "name": "NVIDIA", "type": "stock", "region": "US"},
    {"ticker": "GOOGL", "name": "Alphabet", "type": "stock", "region": "US"},
    {"ticker": "AMZN",  "name": "Amazon", "type": "stock", "region": "US"},
    {"ticker": "META",  "name": "Meta Platforms", "type": "stock", "region": "US"},
    {"ticker": "TSLA",  "name": "Tesla", "type": "stock", "region": "US"},
    {"ticker": "AVGO",  "name": "Broadcom", "type": "stock", "region": "US"},
    {"ticker": "BRK-B", "name": "Berkshire Hathaway B", "type": "stock", "region": "US"},
    {"ticker": "JPM",   "name": "JPMorgan Chase", "type": "stock", "region": "US"},
    {"ticker": "V",     "name": "Visa", "type": "stock", "region": "US"},
    {"ticker": "MA",    "name": "Mastercard", "type": "stock", "region": "US"},
    {"ticker": "UNH",   "name": "UnitedHealth", "type": "stock", "region": "US"},
    {"ticker": "LLY",   "name": "Eli Lilly", "type": "stock", "region": "US"},
    {"ticker": "JNJ",   "name": "Johnson & Johnson", "type": "stock", "region": "US"},
    {"ticker": "XOM",   "name": "Exxon Mobil", "type": "stock", "region": "US"},
    {"ticker": "COST",  "name": "Costco", "type": "stock", "region": "US"},
    {"ticker": "WMT",   "name": "Walmart", "type": "stock", "region": "US"},
    {"ticker": "PG",    "name": "Procter & Gamble", "type": "stock", "region": "US"},
    {"ticker": "HD",    "name": "Home Depot", "type": "stock", "region": "US"},
    {"ticker": "NFLX",  "name": "Netflix", "type": "stock", "region": "US"},
    {"ticker": "AMD",   "name": "AMD", "type": "stock", "region": "US"},
    {"ticker": "CRM",   "name": "Salesforce", "type": "stock", "region": "US"},
    {"ticker": "ORCL",  "name": "Oracle", "type": "stock", "region": "US"},
    {"ticker": "ADBE",  "name": "Adobe", "type": "stock", "region": "US"},
    {"ticker": "PLTR",  "name": "Palantir", "type": "stock", "region": "US"},
    {"ticker": "QCOM",  "name": "Qualcomm", "type": "stock", "region": "US"},
    {"ticker": "CAT",   "name": "Caterpillar", "type": "stock", "region": "US"},
    {"ticker": "DIS",   "name": "Disney", "type": "stock", "region": "US"},
    {"ticker": "KO",    "name": "Coca-Cola", "type": "stock", "region": "US"},
    {"ticker": "PEP",   "name": "PepsiCo", "type": "stock", "region": "US"},
    {"ticker": "MCD",   "name": "McDonald's", "type": "stock", "region": "US"},
    {"ticker": "NKE",   "name": "Nike", "type": "stock", "region": "US"},
    {"ticker": "BA",    "name": "Boeing", "type": "stock", "region": "US"},
]

BY_TICKER = {row["ticker"]: row for row in UNIVERSE}


def all_tickers() -> list[str]:
    return [row["ticker"] for row in UNIVERSE]


def display_name(ticker: str) -> str:
    row = BY_TICKER.get(ticker)
    return row["name"] if row else ticker
