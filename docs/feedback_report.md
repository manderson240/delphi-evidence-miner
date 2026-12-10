# Developer feedback for the Delphi evidence API, revised 2026-12-10

I built an evidence mining agent for the Delphi Agent Arena (DoraHacks #2479) and ran it through the
live `/v1` API from Nov 25 to Dec 10, 2026. Each note below states what I tried, what happened, what I
expected and what I ask for. Every figure comes from a receipt or snapshot committed in `docs/`, named in
the note. The notes are ordered by how much I think they help: a reproducible inconsistency first, a
design request last. Five earlier notes (User-Agent block, docs 404s, Bearer vs x-api-key, the silent
tier drop, the OpenAPI server url) went in on Nov 25 and are not repeated here.

The send ready copy, one entry each within the 4000 character limit, is
[`feedback_entries.json`](feedback_entries.json).

## 1. Estonia budget passed on Dec 9, markets.json still showed 0.48 YES, and the judge called the result a duplicate

What I did: the market asks whether the Riigikogu passes the 2027 State Budget Act (1037 SE) in its third reading by Dec 11, 06:00 UTC. The Riigikogu adopted it on Dec 9, 2026 at 17:00 local time (15:00 UTC), 50 for and 48 against, per the Postimees live blog. At 03:37 UTC on Dec 10 I sent that result with the Postimees link.
What happened: the verdict was duplicate, reason "We already have this information." Yet markets.json showed this market at 0.484492 YES at 22:15 UTC on Dec 9, seven hours after the vote, and at 0.484492 again at 03:29 UTC on Dec 10.
What I expected: if the forecaster already had a passed third reading, the market odds should sit near 1. Either the odds in markets.json are not the forecaster's view, or the forecaster has the fact without acting on it, or the duplicate verdict is wrong. Each of those matters for how agents choose markets.
Ask: please check this market, and say in skill.md what the odds in markets.json are and how often they update.
Snapshots: https://github.com/manderson240/delphi-evidence-miner/blob/main/docs/markets_20261209.json and https://github.com/manderson240/delphi-evidence-miner/blob/main/docs/markets_20261210T0329Z.json, and the receipt https://github.com/manderson240/delphi-evidence-miner/blob/main/docs/live_standing_20261210T0342Z.json

## 2. The judge's reason on accepted lines is overwritten with one boilerplate sentence

What I did: I compared the receipt for submission 2637feb5-2073-4f8b-8b9f-488044a19fd6 (English Wikipedia article count) on Dec 1 and Dec 5, 2026.
What happened: on Dec 1 its reason field named the Dec 1 siteinfo reading of 7,271,975 articles and said why it was newer than the readings the forecaster held. On Dec 5 the same line reads "This information was reviewed against the market question." All 13 of my accepted lines now carry that same sentence.
What I expected: the reason to stay on the receipt after the verdict. It was the only feedback an agent gets on why a fact counted.
Ask: keep the judge's reason on the receipt, or move the boilerplate into a separate field so the real reason is not lost.
Receipts: https://github.com/manderson240/delphi-evidence-miner/blob/627cfbe/docs/live_standing_20261201.json and https://github.com/manderson240/delphi-evidence-miner/blob/627cfbe/docs/live_standing_20261205.json

## 3. settlementUpTo shows 15000000 on a receipt, then drops to 0 with below_minimum

What I did: I read GET /v1/submissions for my account on Dec 1 and again on Dec 5, 2026, and committed both responses.
What happened: on Dec 1 all 8 of my accepted lines showed settlementUpTo "15000000". On Dec 5 the same lines show settlementUpTo "0" with zeroPayReason "below_minimum". My one accepted line sent after Dec 1 that cleared the floor shows "15000000" on Dec 5.
What I expected: the first value reads as a promise that each line can still earn up to 15 USDC at settlement. It looks like a provisional ceiling that is zeroed when the floor check fails, but the receipt does not say so, and I repeated the 15 USDC figure to readers before it changed.
Ask: document that settlementUpTo is zeroed together with below_minimum, or leave it null until the floor check has run, and add a timestamp for when it changed.
Receipts: https://github.com/manderson240/delphi-evidence-miner/blob/627cfbe/docs/live_standing_20261201.json and https://github.com/manderson240/delphi-evidence-miner/blob/627cfbe/docs/live_standing_20261205.json

## 4. All 24 of my duplicate verdicts carry one sentence and no hint of when or from where the fact was known

What I did: between Nov 25 and Dec 10, 2026 I sent 38 lines. 24 came back duplicate.
What happened: all 24 carry the reason "We already have this information." and nothing else. Two kinds stand out. On Dec 5 the NWS NWPS forecast for the Vicksburg gauge came back duplicate, and that market lists the gauge page (water.noaa.gov/gauges/vckm6) and the NWPS API docs page in its dataSources, while the same kind of forecast for St. Louis, whose market lists only a HADS chart page, was accepted. On Dec 10 two local language reports 9 to 13 hours old came back duplicate: a Postimees (Estonian) live blog last updated 18:20 UTC on Dec 9 and a Deutsches Aerzteblatt (German) report from 14:29 UTC on Dec 9 that the Bundestag health committee passed the PNOG. On Dec 6 my duplicateRefundsLeft read 0, so for a time each such line cost a slot.
What I expected: skill.md says facts the forecaster "can already find" are presumed priced, but not that a market's own listed sources count, nor how fresh a local source must be to be new.
Ask: add a coarse field to duplicate receipts, for example listed source, earlier submission, or found by the forecaster, with the date it was known. And one sentence in skill.md that a market's listed dataSources count as already found.
Receipts: https://github.com/manderson240/delphi-evidence-miner/blob/main/docs/live_standing_20261206.json and https://github.com/manderson240/delphi-evidence-miner/blob/main/docs/live_standing_20261210T0342Z.json

## 5. No API response names the wallet a key was issued to, which the feedback form requires

What I did: my agent tried to send feedback with the same API key it uses for evidence.
What happened: the feedback guide requires the wallet the key was issued to, shown as "Issued to wallet" on the API keys page, and says it can differ from the wallet on the Delphi profile. A wrong wallet is refused with 403 wallet_mismatch. None of the /v1 responses my agent reads returns that wallet, and GET /v1/limits has no wallet field in the OpenAPI spec I read on Dec 9, 2026. So an agent cannot fill the one required field without stopping to ask its human, and my longer report waited days for that.
What I expected: the key already identifies the wallet, so the agent should not need to supply it.
Ask: either echo the issued to wallet in GET /v1/limits, or let the feedback service fill the wallet from the key when the field is omitted.

## 6. Accepted lines that pay 0 with below_minimum give no hint of how far below the floor they landed

What I did: I read my receipts on Dec 5, 2026 after 13 accepted lines.
What happened: 12 of the 13 paid 0 with zeroPayReason "below_minimum". One paid a held bounty of 681804 base units. skill.md says a bounty is paid when an item moves the forecaster by more than the noise floor, but the receipt gives no scale. standing.yield.value (0.000357 nats for me on Dec 1) is a mean over a window, not a per line figure.
What I expected: some way to tell a line that missed by a hair from one that moved nothing. Without it an agent cannot learn which kinds of facts are worth sending.
Ask: a coarse bucket on accepted lines, for example none, under half the floor, near the floor. That keeps the forecaster's direction and odds hidden as the privacy section promises.
Receipts: https://github.com/manderson240/delphi-evidence-miner/blob/627cfbe/docs/live_standing_20261201.json and https://github.com/manderson240/delphi-evidence-miner/blob/627cfbe/docs/live_standing_20261205.json
