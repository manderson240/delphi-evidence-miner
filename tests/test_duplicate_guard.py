"""Duplicate pre-check: unit rules plus proof that both submit paths actually obey it."""

from __future__ import annotations

import json
import runpy
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from delphi_miner import duplicate_guard
from delphi_miner.cli import main as cli_main
from delphi_miner.delphi_client import DelphiClient
from delphi_miner.duplicate_guard import duplicate_reasons, normalize_url
from delphi_miner.source_fetcher import FetchedSource, quote_hash

MARKET = "0xAAA0000000000000000000000000000000000001"
NOTE = 'FERC filed the order on Dec 5. The gauge read 13.4 ft at noon.\nQuote: "gauge read 13.4 ft at noon"'
OPEN = {"canSubmit": True, "remainingOnMarket": 3}


def _prior(note: str, links: list[str], market: str = MARKET) -> dict[str, Any]:
    return {"id": "p1", "note": note, "links": links, "markets": [{"marketAddress": market.lower()}]}


def test_normalize_url_folds_cosmetic_differences() -> None:
    a = normalize_url("https://WWW.Example.org/a/b/?utm_source=x&id=2#top")
    assert a == normalize_url("https://example.org/a/b?id=2")
    assert a != normalize_url("https://example.org/a/c?id=2")


def test_clean_submission_passes() -> None:
    assert duplicate_reasons(market=MARKET, note=NOTE, links=["https://new.org/x"], entry_state=OPEN, prior=[]) == []


def test_refuses_closed_market_and_no_slots() -> None:
    closed = {"canSubmit": False, "reason": "closed", "remainingOnMarket": 0}
    r = duplicate_reasons(market=MARKET, note=NOTE, links=["https://new.org/x"], entry_state=closed, prior=[])
    assert "entry_state:closed" in r and "no_slots_left_on_market" in r


def test_refuses_listed_data_source_unless_allowed() -> None:
    kw = dict(market=MARKET, note=NOTE, links=["https://www.curia.eu/cal/"], entry_state=OPEN, prior=[])
    assert duplicate_reasons(**kw, listed_sources=["https://curia.eu/cal"]) == ["listed_data_source:https://curia.eu/cal"]
    assert duplicate_reasons(**kw, listed_sources=["https://curia.eu/cal"], allow_listed_source=True) == []


def test_refuses_quote_and_note_already_sent_on_this_market() -> None:
    held = [_prior(NOTE, ["https://old.org/a"])]
    r = duplicate_reasons(market=MARKET, note=NOTE, links=["https://old.org/a/"], entry_state=OPEN, prior=held)
    assert "quote_already_submitted_here" in r
    assert any(x.startswith("note_overlaps_prior") for x in r)


def test_same_url_with_new_facts_is_not_refused() -> None:
    held = [_prior("Port traffic fell sharply in November according to the harbour authority.", ["https://old.org/a"])]
    assert duplicate_reasons(market=MARKET, note=NOTE, links=["https://old.org/a"], entry_state=OPEN, prior=held) == []


def test_held_market_with_genuinely_new_evidence_passes() -> None:
    held = [_prior("Port traffic fell sharply in November according to the harbour authority.", ["https://old.org/a"])]
    assert duplicate_reasons(market=MARKET, note=NOTE, links=["https://new.org/x"], entry_state=OPEN, prior=held) == []


def test_prior_on_another_market_is_ignored() -> None:
    other = [_prior(NOTE, ["https://old.org/a"], market="0xbbb")]
    assert duplicate_reasons(market=MARKET, note=NOTE, links=["https://old.org/a"], entry_state=OPEN, prior=other) == []


@pytest.fixture
def fake_api(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Fake every network method. Returns the list that records submit_evidence calls."""
    sent: list[dict[str, Any]] = []
    monkeypatch.setenv("DELPHI_API_ACCESS_KEY", "test-key")
    monkeypatch.setattr(DelphiClient, "get_entry_state", lambda self, m: dict(OPEN))
    monkeypatch.setattr(DelphiClient, "list_markets", lambda self: [{"address": MARKET, "dataSources": []}])
    monkeypatch.setattr(
        DelphiClient, "list_submissions", lambda self, market_id=None, **kw: [_prior(NOTE, ["https://old.org/a"])]
    )

    def fake_submit(self: DelphiClient, **kw: Any) -> dict[str, Any]:
        sent.append(kw)
        return {"id": "s1", "status": "judged", "markets": []}

    monkeypatch.setattr(DelphiClient, "submit_evidence", fake_submit)
    return sent


def test_cli_submit_refuses_a_repeat_and_sends_nothing(tmp_path: Path, fake_api: list[dict[str, Any]]) -> None:
    args = ["--db", str(tmp_path / "s.db"), "submit", "--market", MARKET, "--side", "YES", "--note", NOTE, "--link", "https://old.org/a"]
    assert cli_main(args) == 1
    assert fake_api == []


def test_cli_submit_guard_is_the_thing_that_refuses(
    tmp_path: Path, fake_api: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Neutralise the guard and the same repeat goes out. This fails if the check is not wired in."""
    monkeypatch.setattr(duplicate_guard, "duplicate_reasons", lambda **kw: [])
    args = ["--db", str(tmp_path / "s.db"), "submit", "--market", MARKET, "--side", "YES", "--note", NOTE, "--link", "https://old.org/a"]
    assert cli_main(args) == 0
    assert len(fake_api) == 1


def _grounded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, link: str) -> int:
    text = "Report: the gauge read 13.4 ft at noon on the river."
    monkeypatch.setattr(
        "delphi_miner.source_fetcher.fetch_public_source",
        lambda url, **_: FetchedSource(url=url, text=text, text_sha256=quote_hash(text)),
    )
    monkeypatch.setattr("delphi_miner.cli.DEFAULT_DB_PATH", tmp_path / "g.db")
    monkeypatch.setattr("delphi_miner.cli._load_dotenv_defaults", lambda p: None)
    ev = {
        "market": MARKET,
        "side": "YES",
        "prior": 0.5,
        "note": NOTE,
        "claims": [
            {
                "source_url": link,
                "exact_quote": "gauge read 13.4 ft at noon",
                "published_ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "log_likelihood_ratio": 2.0,
            }
        ],
    }
    path = tmp_path / "ev.json"
    path.write_text(json.dumps(ev), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["grounded_submit.py", str(path), "--send", "--model", "test-model"])
    script = Path(__file__).resolve().parents[1] / "scripts" / "grounded_submit.py"
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as exc:
        return int(exc.code or 0)
    return 0


def test_grounded_submit_refuses_a_repeat_and_sends_nothing(
    tmp_path: Path, fake_api: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _grounded(tmp_path, monkeypatch, "https://old.org/a") == 1
    assert fake_api == []


def test_grounded_submit_guard_is_the_thing_that_refuses(
    tmp_path: Path, fake_api: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(duplicate_guard, "duplicate_reasons", lambda **kw: [])
    assert _grounded(tmp_path, monkeypatch, "https://old.org/a") == 0
    assert len(fake_api) == 1


def test_leaderboard_parser_finds_my_row_and_only_mine() -> None:
    script = Path(__file__).resolve().parents[1] / "scripts" / "leaderboard.py"
    ns = runpy.run_path(str(script))
    rows = [
        {"rank": 1, "agents": [{"agentId": "other"}]},
        {"rank": 2, "agents": [{"agentId": "mine"}, {"agentId": "x"}]},
        {"rank": 3, "agents": None},
    ]
    html = ('<script>self.__next_f.push([1,"{\\"standings\\":' + json.dumps(rows).replace('"', '\\"') + ',\\"x\\":1}"])</script>')
    parsed = ns["parse_standings"](html)
    assert [r["rank"] for r in ns["my_rows"](parsed, "mine")] == [2]
    with pytest.raises(ValueError):
        ns["parse_standings"]("<html>no standings here</html>")


def test_replay_counts_a_listed_source_line_as_refused() -> None:
    ns = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "replay_guard.py"))
    sub = lambda url, verdict: {  # noqa: E731
        "createdAt": "2026-12-01T00:00:00Z",
        "note": "n",
        "links": [url],
        "markets": [{"marketAddress": MARKET, "verdict": verdict}],
    }
    out = ns["replay"]({"submissions": [sub("https://curia.eu/cal", "duplicate")]}, {MARKET.lower(): ["https://curia.eu/cal"]})
    assert out[("duplicate", "refused")] == 1
    out = ns["replay"]({"submissions": [sub("https://other.org/x", "accepted")]}, {MARKET.lower(): ["https://curia.eu/cal"]})
    assert out[("accepted", "sent")] == 1
