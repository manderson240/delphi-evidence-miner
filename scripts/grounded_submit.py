"""Grounded submit: refuse any note whose quotes are not verbatim in the fetched sources.

Usage:
    uv run python scripts/grounded_submit.py evidence.json          # check only
    uv run python scripts/grounded_submit.py evidence.json --send --model NAME   # check, submit, wait

evidence.json:
    {"market": "0x...", "side": "YES", "prior": 0.5, "note": "...",
     "claims": [{"source_url": "https://...", "exact_quote": "...",
                 "published_ts": "2026-12-05T16:53:00Z", "log_likelihood_ratio": 2.0}]}

Each claim URL is fetched now with the same 8000 character cap the judge applies, every quote must be
a verbatim substring of that text and must also appear in the note, and the bundle must pass
verify_and_score_evidence (https, dated within 7 days, no contradiction, KL gain above the floor).
The links sent are the claim URLs, so the note plus links stay within the 3 item cap.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from delphi_miner.cli import DEFAULT_DB_PATH, _load_dotenv_defaults
from delphi_miner.delphi_client import (
    MAX_ITEMS_PER_SUBMISSION,
    DelphiClient,
    compute_evidence_idempotency_key,
)
from delphi_miner import duplicate_guard
from delphi_miner.miner_agent import build_verified_proposal
from delphi_miner.source_fetcher import fetch_public_source, quote_hash
from delphi_miner.state_store import StateStore


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("evidence", type=Path)
    ap.add_argument("--send", action="store_true")
    ap.add_argument(
        "--model",
        default=None,
        help="X-Agent-Model: the model that wrote the note (required with --send)",
    )
    ap.add_argument(
        "--allow-listed-source",
        action="store_true",
        help="let a link that is one of the market's own listed data sources through the duplicate check",
    )
    args = ap.parse_args()
    if args.send and not args.model:
        ap.error(
            "--send needs --model, so the X-Agent-Model header names who wrote the note"
        )

    ev = json.loads(args.evidence.read_text(encoding="utf-8"))
    market, side, note = ev["market"], ev["side"].upper(), ev["note"].strip()
    urls = list(dict.fromkeys(c["source_url"] for c in ev["claims"]))
    if 1 + len(urls) > MAX_ITEMS_PER_SUBMISSION:
        print(
            f"refused: {1 + len(urls)} items exceeds the cap of {MAX_ITEMS_PER_SUBMISSION}",
            file=sys.stderr,
        )
        return 1
    for c in ev["claims"]:
        if c["exact_quote"].strip() not in note:
            print(
                f"refused: quote missing from note: {c['exact_quote'][:80]!r}",
                file=sys.stderr,
            )
            return 1

    sources = [fetch_public_source(u) for u in urls]
    try:
        proposal = build_verified_proposal(
            market_id=market,
            prior_prob=float(ev["prior"]),
            proposal_json={"side": side, "claims": ev["claims"]},
            sources=sources,
        )
    except ValueError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    report = {
        "market": market,
        "side": side,
        "valid": proposal.verdict.valid,
        "violations": proposal.verdict.violations,
        "kl_gain_nats": proposal.verdict.kl_gain_nats,
        "note_chars": len(note),
        "links": urls,
    }
    print(json.dumps(report, indent=2))
    if not proposal.verdict.valid or not args.send:
        return 0 if proposal.verdict.valid else 1

    _load_dotenv_defaults(Path(".env"))
    store = StateStore(DEFAULT_DB_PATH)
    try:
        idem = compute_evidence_idempotency_key(market, note, urls)
        allowed, reason = store.can_submit(market, side, idempotency_key=idem)
        if not allowed:
            print(f"refused: {reason}", file=sys.stderr)
            return 1
        client = DelphiClient(agent_model=args.model)
        entry = client.get_entry_state(market)
        if not entry.get("canSubmit"):
            print(f"refused: entry_state {entry.get('reason')}", file=sys.stderr)
            return 1
        reasons = duplicate_guard.precheck(
            client,
            market=market,
            note=note,
            links=urls,
            entry_state=entry,
            allow_listed_source=args.allow_listed_source,
        )
        if reasons:
            print(f"refused: likely duplicate {reasons}", file=sys.stderr)
            return 1
        resp = client.submit_evidence(
            market_address=market, note=note, links=urls, idempotency_key=idem
        )
        if resp.get("id") and resp.get("status") in ("queued", "judging"):
            resp = client.wait_for_submission(str(resp["id"]), timeout_seconds=600)
        store.record_submission(
            idempotency_key=idem,
            market_id=market,
            side=side,
            status=str(resp.get("status", "queued")),
            submission_id=str(resp.get("id", "")) or None,
            kl_gain_nats=proposal.verdict.kl_gain_nats,
            posterior_prob=proposal.verdict.posterior_prob,
            receipt_sha256=quote_hash(json.dumps(resp, sort_keys=True)),
        )
        print(
            json.dumps({k: resp.get(k) for k in ("id", "status", "markets")}, indent=2)
        )
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
