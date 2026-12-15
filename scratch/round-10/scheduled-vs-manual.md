# Scheduled vs manual run, for the Round 10 connectors

Written 2026-12-15 (about 08:10 UTC). Rows: `scratch/round-10/scheduled-vs-manual-rows.txt`.
Run list: `scratch/round-10/github-api/collect-runs-20261215T080541Z.json`.

| GitHub run | Event | Fired (UTC) | Head | Result | collection_run_id |
|---|---|---|---|---|---|
| 49096948294 | workflow_dispatch (maintainer) | 2026-12-13 10:12:54 | fd605a7 | success | run-20261213T101317Z-5ab9cf3c |
| 49244574770 | schedule | 2026-12-14 08:29:15 | bcd5a15 | success | run-20261214T082938Z-0a51fa21 |

Both ran the same connector code: `wise.*` 0.1.0 and `anz_au` 0.1.0. The Wise locale change
(0.1.1) had not been pushed.

**They agree.** In both runs every connector was `observed`: anz_au 6 rows, wise.aud_fjd 1,
wise.nzd_top 1, and all the earlier connectors (OrbitRemit 9 + 8 + 9, NRBT 2, RBF 2). **ANZ was
reachable from GitHub Actions on a scheduled run as well as on the manual one.** CLAIMS I10 is
updated, and its ANZ result is no longer provisional.

| Connector | Corridor, amount | Manual (Sun 13 Dec) | Scheduled (Mon 14 Dec) |
|---|---|---|---|
| anz_au | AUD→FJD, 1,000 | 1,461.80 (ttsel 1.4618; feed effective 10 Dec 19:30 UTC) | 1,469.40 (1.4694; feed effective 13 Dec 19:30 UTC) |
| anz_au | AUD→TOP, 1,000 | 1,546.90 (1.5469) | 1,547.10 (1.5471) |
| wise.aud_fjd | AUD→FJD, 1,000 | 1,436.15, fee 53.21, rate 1.51686 | 1,438.99, fee 47.50, rate 1.51075 |
| wise.nzd_top | NZD→TOP, 1,000 | 1,226.01, fee 57.97, rate 1.30146 | 1,222.52, fee 60.88, rate 1.30177 |

Observations, without interpretation:

- ANZ's feed moved from Friday's rate to Monday's, as its effective dates say. The 200 and 500
  rows scale exactly.
- **Wise's fee moved by more than its rate from day to day:** AUD→FJD fell by 5.71 and NZD→TOP
  rose by 2.91. Two data points. Wise's page doesn't say what its fee depends on.
- Wise's `dateCollected` again equals the fetch time to the second (report 10 §6.5).
- Float representation again: `309.41999999999996` (anz_au AUD→TOP 200). It's faithful, and is
  displayed rounded.

**My error, for the record:** the background watcher meant to report this run never did. It
used the system Python 3.8, which failed TLS certificate verification on every poll (30
`CERTIFICATE_VERIFY_FAILED` lines, on stderr only), so it waited silently. The run had landed
at 08:29 UTC on 14 December and was found by a manual check on 15 December. A future watcher
uses the project's Python and is tested with one poll before it's left running.
