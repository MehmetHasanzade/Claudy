"""News headlines from free RSS feeds. Best effort — failures never break a run.

Parsed with the standard library (xml.etree) to avoid fragile RSS dependencies.
Handles both RSS 2.0 (<item>) and Atom (<entry>) feeds.
"""

import logging
import xml.etree.ElementTree as ET

import requests

log = logging.getLogger(__name__)

MARKET_FEEDS = [
    ("BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("CNBC Markets", "https://www.cnbc.com/id/100003114/device/rss/rss.html"),
    ("Yahoo Finance", "https://finance.yahoo.com/news/rssindex"),
]

TICKER_FEED = "https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}&region=US&lang=en-US"

_ATOM = "{http://www.w3.org/2005/Atom}"


def _text(node, *tags) -> str:
    for tag in tags:
        el = node.find(tag)
        if el is not None and el.text:
            return el.text.strip()
    return ""


def _parse(url: str, limit: int) -> list[dict]:
    try:
        resp = requests.get(url, timeout=12, headers={"User-Agent": "Mozilla/5.0 (advisor)"})
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
        nodes = root.findall(".//item") or root.findall(f".//{_ATOM}entry")
        items = []
        for node in nodes[:limit]:
            title = _text(node, "title", f"{_ATOM}title")
            if not title:
                continue
            link = _text(node, "link")
            if not link:
                link_el = node.find(f"{_ATOM}link")
                link = link_el.get("href", "") if link_el is not None else ""
            items.append({
                "title": title,
                "published": _text(node, "pubDate", f"{_ATOM}updated"),
                "link": link,
            })
        return items
    except Exception as exc:  # network, parse, anything — headlines are optional
        log.warning("RSS fetch failed for %s: %s", url, exc)
        return []


def market_headlines(limit_per_feed: int = 6) -> list[dict]:
    headlines = []
    for source, url in MARKET_FEEDS:
        for item in _parse(url, limit_per_feed):
            item["source"] = source
            headlines.append(item)
    return headlines


def ticker_headlines(tickers: list[str], limit_per_ticker: int = 4) -> dict[str, list[dict]]:
    out = {}
    for t in tickers:
        items = _parse(TICKER_FEED.format(ticker=t), limit_per_ticker)
        if items:
            out[t] = items
    return out
