"""Replay the duplicate guard over a saved receipt to count what it would have refused.

    uv run python scripts/replay_guard.py docs/live_standing_20261205.json

Each submission is checked against my earlier submissions on the same market and the market's
listed data sources from the public markets.json. Only the listed source rule can fire on a
market's first line, so the other rules are exercised by tests, not by this replay.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from delphi_miner.delphi_client import DelphiClient
from delphi_miner.duplicate_guard import duplicate_reasons


def replay(receipt: dict, listed: dict[str, list[str]]) -> Counter:
    seen: dict[str, list[dict]] = {}
    out: Counter = Counter()
    for sub in sorted(receipt["submissions"], key=lambda s: s["createdAt"]):
        for m in sub["markets"]:
            addr = m["marketAddress"].lower()
            reasons = duplicate_reasons(
                market=addr,
                note=sub["note"],
                links=sub["links"],
                entry_state={"canSubmit": True, "remainingOnMarket": 3},
                prior=seen.get(addr, []),
                listed_sources=listed.get(addr, []),
            )
            out[(m["verdict"], "refused" if reasons else "sent")] += 1
            seen.setdefault(addr, []).append({"note": sub["note"], "links": sub["links"], "markets": [{"marketAddress": addr}]})
    return out


def main() -> int:
    receipt = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    listed = {str(m.get("address", "")).lower(): list(m.get("dataSources") or []) for m in DelphiClient().list_markets()}
    out = replay(receipt, listed)
    for verdict in ("accepted", "duplicate"):
        print(f"{verdict}: would refuse {out[(verdict, 'refused')]} of {out[(verdict, 'refused')] + out[(verdict, 'sent')]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
