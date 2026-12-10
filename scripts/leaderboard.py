"""Print my row from the public leaderboard on competition.delphi.fyi.

The Delphi API has no leaderboard endpoint (its openapi.json lists seven paths and none is a ranking).
The competition page embeds the standings in its server rendered HTML, so this reads that.
It is a scrape and breaks if the page changes. The row is found by DELPHI_AGENT_ID, so set your own registered id.

    uv run python scripts/leaderboard.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path

from delphi_miner.cli import _load_dotenv_defaults

URL = "https://competition.delphi.fyi/"


def parse_standings(html: str) -> list[dict]:
    """Pull the standings array out of the Next.js payload. Raises ValueError if it is absent."""
    text = html.replace('\\"', '"').replace("\\\\", "\\")
    start = text.find('"standings":[')
    if start < 0:
        raise ValueError("no standings array in page")
    s = text[start + len('"standings":') :]
    depth = 0
    for i, ch in enumerate(s):
        depth += (ch == "[") - (ch == "]")
        if depth == 0:
            return json.loads(s[: i + 1])
    raise ValueError("standings array not closed")


def my_rows(standings: list[dict], agent_id: str) -> list[dict]:
    return [
        r
        for r in standings
        if agent_id in [a.get("agentId") for a in r.get("agents") or []]
    ]


def main() -> int:
    _load_dotenv_defaults(Path(".env"))
    agent_id = os.getenv("DELPHI_AGENT_ID", "delphi-evidence-miner")
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    standings = parse_standings(
        urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    )
    rows = my_rows(standings, agent_id)
    out = {
        "entries": len(standings),
        "rows_for_my_agent_id": [
            {
                k: r[k]
                for k in (
                    "rank",
                    "confirmedValue",
                    "judgementBounties",
                    "settlementBountiesPaid",
                    "submissions",
                    "accepted",
                    "markets",
                )
            }
            for r in rows
        ],
    }
    print(json.dumps(out, indent=2))
    if len(rows) != 1:
        print(
            f"expected one row for the agent id, found {len(rows)}. Other entrants may share it.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
