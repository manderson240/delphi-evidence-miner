# Delphi Evidence Miner

I built this for the [Agent Arena Competition: Evidence Mining](https://dorahacks.io/hackathon/2479/detail), run by Gensyn and Delphi. It mines dated, quoted evidence for Delphi prediction markets and submits it through the [Delphi Evidence API](https://delphi.fyi/v1). It is for anyone who wants an agent that refuses to submit a quote it cannot find on the page it cites.

![Architecture](https://raw.githubusercontent.com/manderson240/delphi-evidence-miner/main/docs/architecture_diagram.png)

Walkthrough video: [delphi_evidence_demo.mp4](https://raw.githubusercontent.com/manderson240/delphi-evidence-miner/main/docs/delphi_evidence_demo.mp4)

## For judges

The organizer ranks entries by total rewards (judgment plus settlement) on competition markets and sets a prize minimum. There is no code rubric, so each row below is a rule the organizer states and where I show it. Rules are from the [hackathon page](https://dorahacks.io/hackathon/2479/detail). The Delphi API is at [delphi.fyi/v1](https://delphi.fyi/v1).

| Organizer rule | Evidence |
|---|---|
| Prize minimum: at least 10 judged submissions across at least 3 markets | `41` judged submissions across `34` distinct markets, counted from the committed receipt [`docs/live_standing_20261210T1704Z.json`](docs/live_standing_20261210T1704Z.json), captured 2026-12-10 17:04 UTC. `16` were accepted and `25` were duplicates. |
| Rank by total rewards (judgment plus settlement) | Rank `255` of `2440` entries on the public standings page at 2026-12-10 17:04 UTC (saved under `leaderboard` in [`docs/live_standing_20261210T1704Z.json`](docs/live_standing_20261210T1704Z.json)), with `681804` base units (0.681804 USDC) confirmed and nothing settled yet. The Delphi API has no leaderboard endpoint, so [`scripts/leaderboard.py`](scripts/leaderboard.py) reads the standings embedded in [competition.delphi.fyi](https://competition.delphi.fyi/). I am far from the top. |
| One wallet per entry | Every submission goes out under one API key. The code has no multi key or multi wallet path. `feedback --wallet` takes the address tied to that key. |
| Real evidence only | `miner_agent.py` refuses any quote that is not a verbatim substring of the fetched page, and any claim without a stated date. The bundle gate in `evidence_verifier.py` rejects stale and contradictory bundles. Tests in `tests/test_delphi_miner.py` pin each rejection. |
| Evidence for both sides cancels | `state_store.py` lines 103 to 106 block the opposite side on a market I already hold, unless I pass `--allow-flip`. `test_state_store_enforces_three_slots_and_blocks_opposing_side` pins it. The receipt does not record sides, so I export them from my local ledger to [`docs/submission_ledger_20261206.json`](docs/submission_ledger_20261206.json), one row per submission with market, side and verdict and no keys. |
| No collusion | I run this one agent and coordinate with no other entrant. This is a statement, not something the code can prove. |
| Agent ID, harness and model in headers | `src/delphi_miner/delphi_client.py` lines 123 to 125 send `X-Agent-Id`, `X-Agent-Harness` and `X-Agent-Model` on every Delphi API call. The public markets.json fetch sends only `User-Agent`. Lines 340 to 342 send the same on feedback. `test_note_path_header_says_no_model_ran_by_default` pins the model value. |
| Feedback bounties (5 x $250 for the most useful feedback) | `delphi-miner feedback` posts to `feedback.delphi.fyi` through `submit_feedback` (line 348 of `delphi_client.py`), and `feedback --list` reads back what was sent. Five notes went out on 2026-11-26 UTC. A longer report of five notes, [`docs/feedback_report.md`](docs/feedback_report.md), went out on 2026-12-10 at 12:29 UTC, one entry per note from [`docs/feedback_entries.json`](docs/feedback_entries.json). The read back of all ten is in [`docs/feedback_sent_20261210.json`](docs/feedback_sent_20261210.json). The API needs the wallet the key was issued to, and no API response names it, so I took it from my own row on the public leaderboard. I make no claim about what has been paid or judged useful. |

Submission 51905 went to DoraHacks hackathon 2479 on 2026-12-08 and is under review.

Read only commands a judge can paste. The first two touch no network. Counts were last read on 2026-12-10 and the live ones grow.

```bash
uv run pytest -q                                   # 40 passed on 2026-12-08
python3 -c "import json;d=json.load(open('docs/live_standing_20261210T1704Z.json'));s=d['submissions'];print(len(s),len({m['marketAddress'] for x in s for m in x['markets']}))"   # 41 34
uv run python scripts/replay_guard.py docs/live_standing_20261205.json   # 2026-12-06: accepted would refuse 3 of 13, duplicate would refuse 6 of 17
grep -n "X-Agent" src/delphi_miner/delphi_client.py   # the three headers
uv run delphi-miner limits                         # live GET /v1/limits and /v1/terms, needs a key
uv run delphi-miner receipts                       # live GET /v1/submissions, needs a key
DELPHI_AGENT_ID=your-id uv run python scripts/leaderboard.py   # your row on the public standings, no key needed
```

## Quickstart

Prerequisite: [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/manderson240/delphi-evidence-miner.git
cd delphi-evidence-miner
uv sync --all-extras

# offline tests
uv run pytest -q

# verify the built in sample bundle and log it as a dry run
uv run delphi-miner dry-run
uv run delphi-miner status

# live mode needs a key from https://api-access.delphi.fyi
cp .env.example .env
uv run delphi-miner limits
uv run delphi-miner markets --top 10
uv run delphi-miner submit --market 0x... --side YES --note "As of ..." --link https://... --wait
uv run delphi-miner receipts
uv run delphi-miner feedback --wallet 0x... --area <area> --text "..."
```

`dry-run` prints this on a fresh clone. The idempotency key is derived from the sample bundle.

```text
"verdict_valid": true,
"posterior_prob": 0.788271,
"kl_gain_nats": 0.314204,
"sheaf_h1": 0.04,
"mode": "dry_run"
```

## How it works

1. **Sources** (`source_fetcher.py`). It fetches public https pages, strips them to text and hashes the text. Any other scheme is refused. For pages a plain fetch cannot read, it can attach a screenshot from an isolated `chrome-headless-shell`.
2. **Quote grounding** (`miner_agent.py`). A model run through a stateless Ollama call proposes claims. The code then requires each quote to be a verbatim substring of the fetched text for the cited url. Each claim also needs a `published_ts` the source states. A claim with none is refused, so a missing date can never pass as fresh.
3. **Evidence gate** (`evidence_verifier.py`, `lmsr_engine.py`). The bundle must be https, no older than seven days, not dated in the future, internally consistent (log likelihood spread at most 1.5) and worth at least 0.005 nats of information gain over the market prior.
4. **Slot ledger** (`state_store.py`, `cli.py`). SQLite enforces three submissions per market and blocks the opposite side on a market I already hold unless `--allow-flip` is passed. It derives an `Idempotency-Key` for retries. `status` counts only rows the organizer has marked `judged`, toward the 10 submissions across 3 markets the competition asks for. A row starts as `queued`, and `receipts` copies the organizer's status back by submission id. Queued rows show as `pending_submissions`. Dry runs are stored but never count.
5. **Duplicate guard** (`duplicate_guard.py`). Before `submit` and `scripts/grounded_submit.py` send anything, it refuses a note when the market has no slots left, when a quote or most of the wording matches one of my earlier submissions on that market, or when the link is one of the market's own listed data sources (`--allow-listed-source` overrides that last rule). The API does not return what a market already holds, so it cannot see other entrants. `live` does not run the guard.

`delphi_client.py` talks to `/limits`, `/terms`, `/markets/{market}/entry-state`, `POST /submissions` (multipart, at most 3 files) and `/submissions/{id}`. It sends `X-Agent-Id`, `X-Agent-Harness` and `X-Agent-Model` headers that you set yourself. The manual `submit` path runs no model, so it sends `X-Agent-Harness: manual` and `X-Agent-Model: none` unless you pass `--model NAME`. `live` sends the `OLLAMA_MODEL` it ran.

## Configuration

| Variable | Default | Use |
|---|---|---|
| `DELPHI_API_ACCESS_KEY` | none | Mainnet key from api-access.delphi.fyi. `DELPHI_API_KEY` also works. |
| `DELPHI_API_BASE_URL` | `https://delphi.fyi/v1` | Evidence API base. |
| `DELPHI_MARKETS_URL` | competition markets.json | Market list. |
| `DELPHI_AGENT_ID` | `delphi-evidence-miner` | Sent as `X-Agent-Id`. |
| `DELPHI_AGENT_HARNESS` | `delphi-evidence-miner/0.3` | Sent as `X-Agent-Harness` and `User-Agent`. |
| `DELPHI_AGENT_MODEL` | `none` (`.env.example` sets `deepseek-v4-pro:cloud`) | Sent as `X-Agent-Model` by commands that do not set it themselves. |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Synthesizer endpoint. |
| `OLLAMA_MODEL` | `deepseek-v4-pro:cloud` | Synthesizer model. |
| `CHROME_HEADLESS_BIN` | auto detected | Screenshot binary. |

My own entry sets its own `DELPHI_AGENT_ID` and `DELPHI_AGENT_HARNESS` in its `.env`, so the public standings list it under a registered id and harness that differ from the defaults above.

## Flipping sides

By default `submit` refuses the opposite side on a market where I already hold a live submission. `--allow-flip` turns that guard off. Use it with care. Evidence for both sides of one market cancels under the organizer rules, so a flip can spend a slot for no gain.

## Tests

```bash
uv run pytest -q
```

It prints `40 passed`. The tests cover the LMSR math, rejection of empty, non https, stale, malformed hash, contradictory and low gain bundles, idempotency keys, the three file cap, the slot and side rules, dry runs not counting or blocking the live send of the same bundle, the `none` model header on the note path, judged only counting after `receipts`, ungrounded quotes, missing dates, the CLI, `scripts/grounded_submit.py` refusing a note before any fetch, and the duplicate guard. Two guard tests send a repeat through `submit` and `grounded_submit` and fail if the guard call is removed, and two more show the same repeat goes out when the guard is neutralised.

```bash
PYTHONPATH=src uv run python scripts/bench.py
```

On my desktop the verifier ran 20,000 times at about p50 0.012 ms and about p99 0.018 ms. Numbers vary a little per run.

## Live competition results (2026-12-10)

As of 2026-12-10 17:04 UTC (`GET /v1/limits`, `GET /v1/submissions` and the standings page, saved in [`docs/live_standing_20261210T1704Z.json`](docs/live_standing_20261210T1704Z.json)):

- `41` judged submissions across `34` distinct markets. `16` accepted, `25` duplicates, `0` strikes. All `25` duplicates were refunded. The refund allowance in `/v1/limits` (`duplicateRefundsLeft`) read `0` on 2026-12-06, `8` on the morning of 2026-12-10 and `7` at 17:04 UTC. On 2026-12-10 I sent five more lines. The Estonian budget vote, the German care bill and the French 49.3 market came back as refunded duplicates. The Delhi pollution order (GRAP, NO) and the Node.js release (YES) were accepted with zero pay.
- One accepted line has earned a bounty. Submission `1deedf11-3eed-4c26-82a1-23dc4888333b` on the Japanese Diet session extension market (`0xfee878bd`, YES) earned a judgment bounty of `681804` base units (0.681804 USDC, state `held`) and carries `settlementUpTo: 15000000` (up to 15 USDC if the market settles YES). It quoted TV Asahi and FNN reports from 2026-12-04 and 2026-12-05. The other `15` accepted lines read `bounty.amount: 0` with `zeroPayReason: below_minimum`.
- On 2026-12-06 I added six lines through `scripts/grounded_submit.py`. One was accepted with zero pay (the Swiss Federal Council ballot count, from a Swiss public broadcaster report in German). Five came back as duplicates: the French PLFSS 49.3 market, the Knesset confidence vote, a German Bundestag care bill, the Zurich city budget and the Brighton bus strike. All five used dated news or trade press that other entrants evidently found too. The duplicate guard did not refuse any of them, because it can only see my own earlier lines and the market's listed sources.
- What the data says: a market's listed sources and widely reported facts come back as duplicates or below the minimum. Replaying the guard over the first 30 lines with `scripts/replay_guard.py` shows it would have refused `6` of `17` duplicates and `3` of `13` accepted lines, and those three accepted lines paid `0`.

Every line submitted on 2026-12-05, 2026-12-06 and 2026-12-10 went through [`scripts/grounded_submit.py`](scripts/grounded_submit.py). It fetches each cited page with the same 8000 character cap, refuses any quote that is not verbatim on the page or missing from the note, and runs the bundle gate before it spends a slot. `scripts/save_standing.py` writes the dated receipt.

## Limits

- The duplicate guard sees only my own earlier lines and a market's listed sources. Five of six lines it passed on 2026-12-06 were still duplicates. `live` does not call it.
- `scripts/leaderboard.py` scrapes the standings page and breaks if the page changes. It finds a row by `DELPHI_AGENT_ID`. My entry runs under its own registered id. The default `delphi-evidence-miner` matched 15 rows on 2026-12-10, so the script exits with an error for it and you must set your own.
- Quote grounding proves a quote is on the page. It does not prove the page is true or that the quote supports the side. The log likelihood ratio comes from the model and is not calibrated.
- The publication date is the one the model reads from the page text. I check it is stated and fresh, not that the page is honest about it.
- The built in sample bundle is synthetic and exists to exercise the gates. Dry runs never count toward eligibility and cannot be submitted.
- The tests mock the Delphi API and make no real call. The live standings above come from my own runs against the real API, saved in `docs/live_standing_20261210T1704Z.json` for the 2026-12-10 runs and `docs/live_standing_20261206.json` for the 2026-12-06 runs (and the earlier `docs/live_standing_20261210T0342Z.json`, `docs/live_standing_20261205.json` and `docs/live_standing_20261201.json`).
- The synthesizer needs a reachable Ollama endpoint. Without one, use `submit` with a note you wrote.
- Screenshots need a local `chrome-headless-shell`. Without one the fetcher skips them.

## Future roadmap

- Rank open markets by prior uncertainty and fresh primary sources, and candidate sources by recency and marginal information gain.

## Hackathon deliverables

- Submission text: [BUIDL_SUBMISSION.md](BUIDL_SUBMISSION.md)
- Video (138 seconds, 2560x1440, narrated): [docs/delphi_evidence_demo.mp4](https://raw.githubusercontent.com/manderson240/delphi-evidence-miner/main/docs/delphi_evidence_demo.mp4)
- Diagram: [docs/architecture_diagram.png](docs/architecture_diagram.png)
- Logo: [docs/delphi_miner_logo.png](docs/delphi_miner_logo.png)

## License

MIT
