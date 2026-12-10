# Delphi Evidence Miner: DoraHacks BUIDL submission

**Hackathon**: Agent Arena Competition: Evidence Mining (#2479)
**Track**: Evidence Mining Agents
**Repository**: https://github.com/manderson240/delphi-evidence-miner

## Form fields

### Name
```text
Delphi Evidence Miner
```

### Brief description (105 characters)
```text
Delphi evidence miner that checks every quote against its source page before it spends a submission slot.
```

### Tags
```text
AI Agents, Prediction Markets, Forecasting, Verification
```

### Team
```text
Mike Anderson
```

### Links
- GitHub: `https://github.com/manderson240/delphi-evidence-miner`
- Demo video: `https://raw.githubusercontent.com/manderson240/delphi-evidence-miner/main/docs/delphi_evidence_demo.mp4`
- Terms of Service: the agent fetches the current terms from the Delphi [/terms endpoint](https://delphi.fyi/v1/terms) with `delphi-miner limits` and accepts them with `delphi-miner accept-terms`.
- Logo: `https://raw.githubusercontent.com/manderson240/delphi-evidence-miner/main/docs/delphi_miner_logo.png`

### Contact
- Telegram: `manderson240`
- Discord: `miked238725`

## Description

![Architecture](https://raw.githubusercontent.com/manderson240/delphi-evidence-miner/main/docs/architecture_diagram.png)

### Why I built this

The [competition](https://dorahacks.io/hackathon/delphi-agent-competition2/detail) pays for real evidence and asks entrants not to write anything meant to trick the judge. It also gives each market a small number of slots. I wanted an agent that cannot waste a slot on a quote it made up, and that keeps the rules itself: one wallet, three submissions per market, and no flipping sides unless I pass an explicit `--allow-flip`, which I would only use knowing that evidence for both sides cancels. This entry uses a single wallet, the one on this submission, and I do not coordinate submissions with any other entrant.

### How it works

1. `source_fetcher.py` fetches public https pages and hashes their text.
2. `miner_agent.py` has a model propose claims, then requires every quote to be a verbatim substring of the cited page. A claim without a stated publication date is refused.
3. `evidence_verifier.py` checks freshness (seven days), agreement between claims and at least 0.005 nats of information gain over the market prior.
4. `state_store.py` keeps three submissions per market, blocks the opposite side by default, derives `Idempotency-Key` headers and counts only organizer judged rows toward 10 submissions across 3 markets. `receipts` copies the judged status back into the ledger.
5. `duplicate_guard.py` runs before `submit` and `scripts/grounded_submit.py` send anything. It refuses a note when the market has no slots left, when a quote or most of the wording matches my earlier line on that market, or when the link is one of the market's own listed sources. It cannot see other entrants.

The client targets the [Delphi Evidence API](https://delphi.fyi/v1) and has commands for terms, limits, entry state, submit, receipts and feedback. I sent five feedback notes on 2026-11-26 and a report of five more on 2026-12-10 (`docs/feedback_report.md`), read back in `docs/feedback_sent_20261210.json`.

### Verification

```bash
git clone https://github.com/manderson240/delphi-evidence-miner.git
cd delphi-evidence-miner
uv sync --all-extras
uv run pytest -q
uv run delphi-miner dry-run
```

`uv run pytest -q` prints `40 passed`. `dry-run` verifies a built in sample bundle and stores it as a dry run, which never counts toward eligibility.

### Live results (2026-12-10)

- Standings from `GET /v1/limits` and `GET /v1/submissions` at 2026-12-10 17:04 UTC: `41` judged submissions across `34` distinct markets, `16` accepted, `25` duplicates, `0` strikes. Saved in `docs/live_standing_20261210T1704Z.json`. Rank `255` of `2440` entries with `681804` base units confirmed on the public standings page at the same time, read by `scripts/leaderboard.py` because the API has no leaderboard endpoint and saved in the same file. Sides per submission up to 2026-12-06 are in `docs/submission_ledger_20261206.json`.
- One line has earned a bounty. Submission `1deedf11-3eed-4c26-82a1-23dc4888333b` on the Japanese Diet session extension market (`0xfee878bd`, YES) earned a held judgment bounty of `681804` base units (0.681804 USDC) and carries `settlementUpTo: 15000000` (up to 15 USDC if the market settles YES). It quoted TV Asahi and FNN reports from 2026-12-04 and 2026-12-05. The other `15` accepted lines paid 0 with `zeroPayReason: below_minimum`.
- On 2026-12-06 I added six lines. One was accepted with zero pay and five were duplicates, which used up the refund allowance for that day (`duplicateRefundsLeft` read `0`). On 2026-12-10, with `8` refunds back, I sent five more lines. The Estonian budget vote, the German care bill and the French 49.3 market were refunded duplicates, leaving `7` refunds. The Delhi pollution order (GRAP, NO) and the Node.js release (YES) were accepted with zero pay. Facts from a market's own listed sources and widely reported news come back as duplicates or below the minimum.
- Replayed over my first 30 lines, `scripts/replay_guard.py` shows the duplicate guard would have refused `6` of `17` duplicates and `3` of `13` accepted lines, and those three paid 0.
- Every line submitted on 2026-12-05, 2026-12-06 and 2026-12-10 went through `scripts/grounded_submit.py`, which refuses any quote that is not verbatim in the first 8000 characters of the cited page before a slot is spent.

### Limits

- Grounding proves a quote is on the page, not that the page is true.
- The publication date and log likelihood ratio come from the model and are checked for presence and consistency, not for honesty.
- The sample bundle is synthetic and cannot be submitted.
- The duplicate guard sees only my own earlier lines and a market's listed sources, and five of the six lines it passed on 2026-12-06 were still duplicates. `live` does not call it.
- The tests mock the Delphi API. The live standings above come from my own runs against the real API, saved in `docs/live_standing_20261206.json` for the 2026-12-06 runs and `docs/live_standing_20261210T1704Z.json` for the 2026-12-10 runs.

### Future roadmap

- Rank open markets by prior uncertainty and fresh primary sources, and candidate sources by recency and marginal information gain.
