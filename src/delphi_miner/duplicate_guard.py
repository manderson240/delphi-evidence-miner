"""Refuse a submission locally when the organizer is likely to call it a duplicate.

The Delphi API never returns what a market already holds, so the check uses only
what it does return: the entry state (slots left), the market's listed data sources
from markets.json, and my own earlier submissions on that market from GET /submissions.
It cannot see evidence other entrants sent. Duplicates are refunded, but the
`duplicateRefundsLeft` allowance in /v1/limits is small, so each one still costs.
"""

from __future__ import annotations

import re
from typing import Any, Iterable
from urllib.parse import parse_qsl, urlencode, urlsplit

NOTE_OVERLAP_LIMIT = 0.5
_TRACKING = ("utm_", "fbclid", "gclid")
_QUOTE_RE = re.compile(r'Quote:\s*"([^"]+)"')
_WORD_RE = re.compile(r"[a-z0-9]{4,}")


def normalize_url(url: str) -> str:
    """Lowercase host, drop www, fragment, tracking params and trailing slash."""
    parts = urlsplit(url.strip())
    host = parts.netloc.lower().removeprefix("www.")
    query = urlencode(
        sorted((k, v) for k, v in parse_qsl(parts.query) if not k.lower().startswith(_TRACKING))
    )
    path = parts.path.rstrip("/")
    return f"{host}{path}?{query}" if query else f"{host}{path}"


def _words(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.lower()))


def note_overlap(a: str, b: str) -> float:
    """Jaccard overlap of the words of four or more letters."""
    wa, wb = _words(a), _words(b)
    return len(wa & wb) / len(wa | wb) if wa and wb else 0.0


def _quotes(note: str) -> set[str]:
    return {" ".join(q.lower().split()) for q in _QUOTE_RE.findall(note)}


def duplicate_reasons(
    *,
    market: str,
    note: str,
    links: Iterable[str],
    entry_state: dict[str, Any],
    prior: Iterable[dict[str, Any]],
    listed_sources: Iterable[str] = (),
    allow_listed_source: bool = False,
) -> list[str]:
    """Return the reasons to refuse. An empty list means nothing local says duplicate."""
    reasons: list[str] = []
    if entry_state.get("canSubmit") is False:
        reasons.append(f"entry_state:{entry_state.get('reason')}")
    if entry_state.get("remainingOnMarket") == 0:
        reasons.append("no_slots_left_on_market")

    new_urls = {normalize_url(u) for u in links}
    if not allow_listed_source:
        for src in listed_sources:
            if normalize_url(src) in new_urls:
                reasons.append(f"listed_data_source:{src}")

    new_quotes = _quotes(note)
    market_l = market.lower()
    for item in prior:
        addrs = {str(m.get("marketAddress", "")).lower() for m in item.get("markets") or []}
        if addrs and market_l not in addrs:
            continue
        for u in item.get("links") or []:
            if normalize_url(u) in new_urls:
                reasons.append(f"url_already_submitted_here:{u}")
        old_note = str(item.get("note") or "")
        if new_quotes & _quotes(old_note):
            reasons.append("quote_already_submitted_here")
        sim = note_overlap(note, old_note)
        if sim >= NOTE_OVERLAP_LIMIT:
            reasons.append(f"note_overlaps_prior:{sim:.2f}")
    return list(dict.fromkeys(reasons))


def precheck(
    client: Any,
    *,
    market: str,
    note: str,
    links: list[str],
    entry_state: dict[str, Any],
    allow_listed_source: bool = False,
) -> list[str]:
    """Fetch my prior submissions and the market's listed sources, then run duplicate_reasons."""
    listed: list[str] = []
    for m in client.list_markets():
        if str(m.get("address") or m.get("id") or "").lower() == market.lower():
            listed = list(m.get("dataSources") or [])
            break
    return duplicate_reasons(
        market=market,
        note=note,
        links=links,
        entry_state=entry_state,
        prior=client.list_submissions(market_id=market),
        listed_sources=listed,
        allow_listed_source=allow_listed_source,
    )
