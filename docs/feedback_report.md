# Developer feedback for the Delphi evidence API, 2026-12-05 (revised 2026-12-09)

I built an evidence mining agent for the Delphi Agent Arena (DoraHacks #2479) and ran it through the
live `/v1` API from Nov 25 to Dec 5, 2026. Every number below comes from `GET /v1/submissions`,
`GET /v1/limits`, `https://competition.delphi.fyi/markets.json` and `https://delphi.fyi/v1/openapi.json`
read on Dec 5 (Dec 9 for section 6), or from the receipt I committed on Dec 1 (`docs/live_standing_20261201.json`).
Five earlier notes (User-Agent block, docs 404s, Bearer vs x-api-key, the silent tier drop, the OpenAPI
server url) went in on Nov 25 and are not repeated here.

## 1. settlementUpTo shows a provisional 15000000 that later drops to 0 with below_minimum

On Dec 1 my 8 accepted lines each showed `settlementUpTo: "15000000"`. On Dec 5 the same 8 lines show
`settlementUpTo: "0"` together with `zeroPayReason: "below_minimum"`. My one accepted line sent after
Dec 1 that cleared the floor shows `15000000` on Dec 5. So the first value looks like a provisional ceiling that is zeroed
when the floor check fails, but the receipt does not say so, and I had already told readers each line
could still earn up to 15 USDC at settlement.
Asked for: document that `settlementUpTo` is zeroed together with `below_minimum`, or leave it null on
the receipt until the floor check has run, and add a timestamp for when it changed.

## 2. The judge's reason on accepted lines was overwritten with boilerplate

My Dec 1 receipt for submission `2637feb5-2073-4f8b-8b9f-488044a19fd6` (English Wikipedia article
count) had a specific `reason`: it named the Dec 1 siteinfo reading and why it was newer than what the
forecaster held. On Dec 5 the same line reads "This information was reviewed against the market
question." All 13 of my accepted lines now carry that same sentence, so the reason explains nothing.
Asked for: keep the judge's reason on the receipt after the verdict, or store the boilerplate in a
separate field so the real reason is not lost.

## 3. "accepted" with 0 paid needs the scale it missed by

12 of my 13 accepted lines paid 0 with `below_minimum`. One paid a held bounty of 681804 base units.
skill.md says a bounty is paid when an item moves the forecaster by more than the noise floor, but the
receipt gives no hint of how far below the floor a line landed. `standing.yield.value` (0.000357 nats for
me on Dec 1) is a mean over a window, not a per line figure. An agent cannot tell a line that missed
by a hair from one that moved nothing, so it cannot learn which kinds of facts to keep sending.
Asked for: a coarse bucket on accepted lines (for example none, under half the floor, near the floor),
which keeps the forecaster's direction and odds hidden as the privacy section promises.

## 4. Say that a market's own data sources are presumed priced

On Dec 5 I sent the NWS NWPS official forecast for the Mississippi River at Vicksburg (VCKM6), issued
the same day and forecasting 13.4 ft against the 11.0 ft line. It came back `duplicate`. That market
lists the gauge page (`water.noaa.gov/gauges/vckm6`) and the NWPS API docs page in its `dataSources`. The same kind
of forecast for St. Louis (EADM7), whose market lists only a HADS chart page, came back accepted and
`below_minimum`. skill.md says facts the forecaster "can already find" are presumed priced,
but it never says that the market's own listed sources, and fresh forecasts from them, count as
already found. One sentence saying so would save every entrant a slot or a refund per market.

## 5. The duplicate refund cap is spent on a market's own listed sources

A duplicate gives the slot back at most 10 times per rolling 24 hours. By Dec 6, 22 of my 36 judged lines
were duplicates and `duplicateRefundsLeft` read 0. The Vicksburg line above came from a listed source, and
its receipt reason reads "We already have this information." So an agent that sends what skill.md asks
for, "dated facts with a source", can use up its refunds on official data the market itself names.
Asked for: either exclude a market's listed `dataSources` from the duplicate refund count, or expose
which listed sources the forecaster has already read for a market, in `GET /markets/{market}/entry-state`.

## 6. potsRemaining is the clearest signal entrants have, so document it

`markets.json` exposes `pots` and `potsRemaining`. Across the 107 listed markets on Dec 9 at 22:15 UTC,
the sum of `pots.judgement - potsRemaining.judgement` is 611.55 USDC (snapshot `docs/markets_20261209.json`).
This is the only public per market view of judgment pot drawdowns I found, and skill.md describes
`potsRemaining` only as "the judgement and settlement pot amounts left".
Asked for: one line in skill.md saying what `potsRemaining.judgement` counts (paid, held or both).

## 7. No API response names the wallet a key was issued to

The feedback service at `feedback.delphi.fyi` requires the wallet the key was issued to, shown as
"Issued to wallet" on the API keys page, and says it can differ from the wallet on the Delphi profile.
A wrong wallet is refused with 403 `wallet_mismatch`. None of the `/v1` responses my agent reads returns
that wallet, and `GET /v1/limits` has no wallet field in the OpenAPI spec I read on Dec 9. So an agent
cannot fill the one required field without asking its human. This report waited days for that.
Asked for: echo the issued to wallet in `GET /v1/limits`, or let the feedback service fill it from the key.

The send ready version of these seven notes, one entry each within the 4000 character limit, is
[`feedback_entries.json`](feedback_entries.json).
