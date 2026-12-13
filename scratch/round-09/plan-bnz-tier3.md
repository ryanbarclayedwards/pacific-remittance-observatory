# Plan: reclassify BNZ (NZD→TOP) to Tier 3, awaiting maintainer approval

Drafted 2026-12-13, under CLAUDE.md §4.1 (three consecutive failures, no repair available) and
the maintainer's 2026-12-13 instructions (`scratch/round-09/alerting/bnz-watch.md`). Nothing
below has been changed yet.

## Evidence: three consecutive scheduled failures

| # | GitHub run | Fired (UTC) | collection_run_id | Result | Artefact |
|---|---|---|---|---|---|
| 1 | 48755492469 | 2026-12-11 09:35 | run-20261211T093541Z-9230c69c | error | archive/bnz/2026/12/11/60a88adf… |
| 2 | 48960723802 | 2026-12-12 10:00 | run-20261212T100040Z-69573cfc | error | archive/bnz/2026/12/12/a8de89e1… |
| 3 | 49084062107 | 2026-12-13 07:52 | run-20261213T075258Z-070eb5af | error | archive/bnz/2026/12/13/4c09a7ac… |

All three runs have the same status_detail: `connection failed fetching
https://www.bnz.co.nz/personal-banking/international/exchange-rates: ReadTimeout: The read
operation timed out`. Health-gate issue **#3** is open with 2 comments (last 2026-12-13 07:53
UTC). Every other connector was observed on all three runs.

BNZ's only `observed` rows come from a manual run on the maintainer's residential connection:
`run-20261210T120212Z-f47e6e67`, 2026-12-10 12:02 UTC, three rows. BNZ has never been observed
from GitHub Actions.

**Not done, deliberately:** no retry, no longer timeout, no different network, no browser
(CLAUDE.md §1.5). By maintainer decision, collection is not being moved to the maintainer's
machine. If BNZ deliberately drops cloud traffic, that would be a way round a block, and the
series would depend on one laptop. We cannot tell whether the timeouts are deliberate. Neither
a challenge page nor an HTTP error code was ever returned, so the record says "unreachable",
not "blocked by".

## Proposed changes (one PR, one concern: BNZ's classification)

1. **`collect/run.py`:** remove the `bnz` entry from `CONNECTORS`, so the daily run stops
   calling BNZ. This also ends issue #3's daily comments and the staleness gate's red run, which
   would otherwise fire from the next run onward. Leave a comment pointing at this plan.
   **Keep** `collect/bnz/connector.py`, its fixtures and `tests/test_bnz.py` unchanged. The
   golden tests keep passing, and the code is what a quarterly re-check or a manual audit
   would reuse.
2. **`PROVIDERS.md`, BNZ row:** Tier → **3, unobservable**, dated 2026-12-13. Reason, in the
   maintainer's words: *"unreachable from cloud infrastructure (GitHub Actions); reachable from
   a residential connection on 10 Dec 2026"*. Cite the three runs, issue #3 and this plan.
   Record BNZ as a **candidate for occasional manual collection (`collection_method =
   manual_audit`)**. That value is already in the schema enum (v0.6), so no schema bump is
   needed. Re-check quarterly per CLAUDE.md §3, first by 2027-03-13. The Round 8 "Built" text
   stays below, marked superseded, as the Round 2 note already is.
3. **`CLAIMS.md`:** one new entry for the external claim, "BNZ's exchange-rates page timed
   out from GitHub Actions on 11, 12 and 13 Dec 2026 and loaded from a residential connection
   on 10 Dec 2026". URL, check dates, and the store rows and artefacts as evidence.
4. **`reports/09-fees-timing.md` §3.4** (which already records issue #3): a short dated addendum,
   "reclassified to Tier 3, 2026-12-13", linking here.
5. **Issue #3:** close it with a comment linking the reclassification commit. I can't do
   this: `gh` isn't logged in, and the unauthenticated API is read-only. Either you close it,
   or you run `! gh auth login` and I close it.

No store, archive or release rows are written or changed. The three error rows and the 10 Dec
observed rows stay as they are (append-only). **No `unobservable` row is appended to the
store.** That follows how the other Tier 3 hard stops (Remitly and Western Union, Round 8)
were recorded, in PROVIDERS.md only. If you would rather have a dated `unobservable` row per
quarterly re-check, that is a separate decision.

## Separate follow-up (its own PR, site/ only): needs your yes as well

The Latest page (`site/latest.qmd`, the scenario table) shows BNZ's newest observed row beside
OrbitRemit's current scenario, so it would keep showing the **10 Dec** reconstructed BNZ price
indefinitely. "Collected at" is displayed, but a weeks-old bank price next to today's
OrbitRemit row invites a false comparison (CLAUDE.md §6 item 9). Proposal: keep the row and
add a status note, "Last collected 10 Dec 2026 by hand; not collected automatically since
13 Dec 2026 (Tier 3: unreachable from the collector's cloud host)". The alternative is to drop
the row from the table. I recommend the note, since the data is honest and dated.

## Push

Changes 1–4 touch only existing files (`collect/`, `PROVIDERS.md`, `CLAIMS.md`, `reports/`),
with no workflow or schema change. That qualifies for the standing push rule once the tests and
the strict validator pass. I will still wait for your approval of this plan first.
