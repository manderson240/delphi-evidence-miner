"""Save a dated receipt of my standing: limits, terms, every submission and my leaderboard row.

    uv run python scripts/save_standing.py docs/live_standing_20261206.json

Needs a key in .env. The agent id, harness, model, entry name and wallet are left out of the file.
"""

from __future__ import annotations

import json
import runpy
import sys
import time
import urllib.request
from pathlib import Path

from delphi_miner.cli import _load_dotenv_defaults
from delphi_miner.delphi_client import DelphiClient

LEADERBOARD = runpy.run_path(str(Path(__file__).with_name("leaderboard.py")))


def main() -> int:
    _load_dotenv_defaults(Path(".env"))
    client = DelphiClient()
    limits, terms = client.get_limits(), client.get_terms()
    subs = client.list_submissions()
    judged = [s for s in subs if s.get("status") == "judged"]
    verdicts = [m["verdict"] for s in judged for m in s["markets"]]
    paid = sum(float((m.get("bounty") or {}).get("amount") or 0) for s in subs for m in s["markets"])
    settle = sum(float(m.get("settlementUpTo") or 0) for s in subs for m in s["markets"])

    html = urllib.request.urlopen(
        urllib.request.Request(LEADERBOARD["URL"], headers={"User-Agent": "Mozilla/5.0"}), timeout=30
    ).read().decode("utf-8")
    standings = LEADERBOARD["parse_standings"](html)
    mine = LEADERBOARD["my_rows"](standings, client.agent_id)
    row = (
        {k: mine[0][k] for k in ("rank", "confirmedValue", "judgementBounties", "settlementBountiesPaid", "submissions", "accepted", "markets")}
        if len(mine) == 1
        else None
    )
    out = {
        "captured_utc": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()),
        "source": "GET /v1/limits, /v1/terms and /v1/submissions, plus the standings on competition.delphi.fyi read by scripts/leaderboard.py. Agent id, harness, model, entry name and wallet removed.",
        "summary": {
            "submissions": len(subs),
            "judged": len(judged),
            "distinct_markets_judged": len({m["marketAddress"] for s in judged for m in s["markets"]}),
            "accepted": verdicts.count("accepted"),
            "duplicate": verdicts.count("duplicate"),
            "paid_bounty_base_units": paid,
            "settlementUpTo_total_base_units": settle,
        },
        "leaderboard": {"entries": len(standings), "my_row": row},
        "standing": limits.get("standing"),
        "limits": {k: limits.get(k) for k in ("submitsPerHour", "submissionsPerMarket", "duplicateRefundsLeft")},
        "terms": {"version": terms.get("version"), "acceptedAt": terms.get("acceptedAt")},
        "submissions": [{k: s.get(k) for k in ("id", "createdAt", "note", "links", "files", "status", "markets")} for s in subs],
    }
    Path(sys.argv[1]).write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out["summary"] | {"leaderboard": out["leaderboard"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
