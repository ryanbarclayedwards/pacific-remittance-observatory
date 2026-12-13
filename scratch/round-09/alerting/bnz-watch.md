# BNZ consecutive-failure watch (maintainer instruction 2026-12-12)

Source: store/observations/2026-12.csv at origin/main 19c1543 ("collect: 2026-12-12").

| # | GitHub run | collection_run_id | BNZ result | status_detail | health-gate issue |
|---|---|---|---|---|---|
| 1 | 48755492469 (2026-12-11 09:35 UTC) | run-20261211T093541Z-9230c69c | error | connection failed fetching https://www.bnz.co.nz/personal-banking/international/exchange-rates: ReadTimeout: The read operation timed out | #3 |
| 2 | 48960723802 (2026-12-12 10:00 UTC) | run-20261212T100040Z-69573cfc | error | same ReadTimeout on the same URL | #3 (open, 1 comment, updated 2026-12-12T10:01:28Z) |
| 3 | (next scheduled run) | | | | |

## Maintainer decision, 2026-12-13 (for when the third run lands)

If the third scheduled run also times out, draft for approval (do not apply unasked):
- Tier 3, reason: "unreachable from cloud infrastructure (GitHub Actions); reachable from a
  residential connection on 10 Dec 2026".
- Do NOT move collection to the maintainer's own machine. If BNZ deliberately drops cloud
  traffic, moving the collector would be a way round a block (CLAUDE.md §1.5), and the series
  would depend on one laptop.
- Record BNZ as a candidate for occasional manual collection, `collection_method =
  manual_audit`. That value already exists in the schema enum (v0.6), so no schema bump is
  needed for it.
- Close issue #3 once reclassified.

Note: the staleness gate (`collect/report_failures.py`, newest observed > 3 days) will turn the
collect run red for `bnz` from any run after 2026-12-13 12:02 UTC. BNZ's last observed row is the
local run at 2026-12-10 12:02 UTC. That is the gate working as designed.

## Run 3, judged 2026-12-13

| 3 | 49084062107 (2026-12-13 07:52 UTC) | run-20261213T075258Z-070eb5af | error | same ReadTimeout on the same URL | #3 (open, 2 comments, updated 2026-12-13T07:53:43Z) |

Three consecutive failures. Not retried, no timeout raised, nothing worked around. Tier 3 plan
drafted for approval: `scratch/round-09/plan-bnz-tier3.md`. Watch ended.
