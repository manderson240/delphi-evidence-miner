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

The client targets the [Delphi Evidence API](https://delphi.fyi/v1) and has commands for terms, limits, entry state, submit, receipts and feedback.

### Verification

```bash
git clone https://github.com/manderson240/delphi-evidence-miner.git
cd delphi-evidence-miner
uv sync --all-extras
uv run pytest -q
uv run delphi-miner dry-run
```

`uv run pytest -q` prints `24 passed`. `dry-run` verifies a built in sample bundle and stores it as a dry run, which never counts toward eligibility.

### Live results (2026-12-01)

- Standings from `GET /v1/limits` and `GET /v1/submissions?limit=50`: `20` judged submissions across `18` distinct markets, `8` accepted (`$120.00` total `settlementUpTo` ceiling), `standing.yield.judgedPairs: 20/20`, `standing.yield.value: 0.000357`, `0` strikes.
- The two entries accepted on 2026-12-01: `7e925ca2-2162-46bf-b126-a7f6edd13912` (`0x3c8a98eb`, Node.js `v26.14.0` released `2026-11-30`) and `2637feb5-2073-4f8b-8b9f-488044a19fd6` (`0x7a17b76f`, English Wikipedia `7,271,975` live articles + `+444/day` / `+469/day` pace).
- The other `12` were judged `not_accepted` with verdict `duplicate` and the reason "We already have this information.", so `8` of `20` were accepted (40%). The agent checks `entry-state` before it spends a slot, but it cannot see what the judge already holds, so a correct and well sourced claim can still come back as a duplicate.

### Limits

- Grounding proves a quote is on the page, not that the page is true.
- The publication date and log likelihood ratio come from the model and are checked for presence and consistency, not for honesty.
- The sample bundle is synthetic and cannot be submitted.
- The tests mock the Delphi API. The live standings above come from my own runs against the real API, saved in `docs/live_standing_20261201.json`.

### Future roadmap

- Rank open markets by prior uncertainty and fresh primary sources.
- Turn the local feedback log into a report for the developer feedback bounty.
- Rank candidate sources by recency and marginal information gain.
