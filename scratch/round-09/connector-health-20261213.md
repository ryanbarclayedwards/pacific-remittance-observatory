# Connector health, 10–12 December 2026

Written 2026-12-12 20:55 UTC (2026-12-13 local) after `git pull` to `19c1543` ("collect: 2026-12-12").
Sources:
- `store/observations/2026-12.csv` at `19c1543`
- GitHub API run list `scratch/round-09/github-api/collect-runs-20261212T205247Z.json` (with `.headers`, `.sha256`)
- issue list `scratch/round-09/alerting/issues-20261212T204842Z.json` (with `.headers`, `.sha256`)

## Bottom line

- **BNZ: two timeouts in a row, not three.** Both scheduled runs since 11 December hit a
  ReadTimeout on BNZ. No third scheduled run has happened yet, so the CLAUDE.md §4.1 threshold is
  not met and no Tier 3 draft has been written. The next run is nominally 2026-12-13 19:00 UTC.
- **Every other connector observed on every run**, with the same row counts each time.
- **On the pulled tree, tests and the validator pass**: `pytest` 135 passed, exit 0 (Python
  3.12.14). `python -m normalise.validate --strict` checked 6,357 rows, all valid, exit 0.
- **GitHub marks every collect run `success`**, including the two where BNZ errored. The health
  gate reported BNZ through issue #3 rather than by failing the run.

## Scheduled runs since the last baseline

| GitHub run | Fired (UTC) | collection_run_id | Head |
|---|---|---|---|
| 48501143834 | 2026-12-10 08:04 | run-20261210T080425Z-dd5bd35d | f37b14c |
| 48755492469 | 2026-12-11 09:35 | run-20261211T093541Z-9230c69c | 9ccb160 |
| 48960723802 | 2026-12-12 10:00 | run-20261212T100040Z-69573cfc | defc847 |

The other 10 December collection_run_ids in the store (12:02–12:07 and 21:31 UTC) do not match
any GitHub `collect` run. They are manual or local runs from Round 8/9 work.

## Per connector

Each cell shows availability_status and row count for that run.

| Connector | Tier / method | 10 Dec 08:04 (sched.) | 11 Dec (sched.) | 12 Dec (sched.) | Verdict |
|---|---|---|---|---|---|
| `bnz` (NZD→TOP) | 1, `published_tariff` | not yet in the scheduled run | **error ×1** | **error ×1** | **Red: 2 in a row** |
| `orbitremit` (AUD→TOP) | 2, `public_quote` | observed ×8 | observed ×9 | observed ×9 | Green |
| `orbitremit.aud_fjd` | 2, `public_quote` | not yet built | observed ×8 | observed ×8 | Green |
| `orbitremit.nzd_top` | 2, `public_quote` | not yet built | observed ×9 | observed ×9 | Green |
| `benchmarks.nrbt` (TON) | benchmark | observed ×2 | observed ×2 | observed ×2 | Green, see note |
| `benchmarks.rbf` (FJI) | benchmark | not in that run (first collected 10 Dec 11:57, manual) | observed ×2 | observed ×2 | Green; the 12 Dec value is the 11 Dec rate (Saturday) |

`collect/anz_nz/` is an empty folder: it has no connector and isn't in `CONNECTORS`.

### BNZ in detail

- Both error rows have the same status_detail: `connection failed fetching
  https://www.bnz.co.nz/personal-banking/international/exchange-rates: ReadTimeout: The read
  operation timed out`. Each run wrote one error row (TON, 200) in place of the three amounts
  it observes when it succeeds. Each error row has its archived artefact under
  `archive/bnz/2026/12/{11,12}/`.
- Health-gate issue **#3** ("[collector] bnz: error") is still open. It was opened 2026-12-11
  09:36 UTC, and run 48960723802 added one comment to it (updated 2026-12-12 10:01 UTC).
- **BNZ has never succeeded on GitHub Actions.** Its only `observed` rows come from the local
  run `run-20261210T120212Z-f47e6e67`: three rows, rate 1.2295, source effective time
  2026-12-11T00:57+13:00. The two scheduled timeouts are its only two attempts from Actions.
  The failure may therefore be specific to the Actions runner network rather than a change at
  BNZ. This is unverified and a hypothesis only. Even if confirmed, it would not justify a
  workaround (CLAUDE.md §1.5). It would bear on the *reason* written into any Tier 3 record:
  "times out from the collection environment" rather than "page gone".

### Benchmark notes (not faults)

- **NRBT, 12 Dec:** the source date is 2026-12-11 and the values are identical to 11 Dec. 12
  December is a Saturday in Tonga, and NRBT published nothing new. That is expected, and the
  benchmark row records it honestly.
- **RBF: CORRECTED 2026-12-13, the first version of this note was wrong.** It said the values
  were identical since 10 Dec and carried no source date. Both claims are false:
  - The source date is stored in `provider_quote_timestamp`, and in status_detail as "for
    11 December 2026". `source_last_updated` is null by the connector's design, not a gap.
  - The values moved. The 10 Dec 11:57 UTC fetch shows the "10 December 2026" rate (AUD 0.6551
    per FJD). Every later fetch shows "11 December 2026" (AUD 0.658), with all six currencies
    changed. My table filtered out the 11:57 run and labelled the 10 Dec 21:31 UTC fetch,
    which already carried the 11 December rate, as a "10 Dec" value.
  - The 12 Dec (Saturday) fetch and a fresh fetch on 13 Dec (Sunday) still show 11 December.
    That is the weekend, not a stuck page or a stuck connector. Evidence:
    `scratch/round-09/rbf-freshness.txt` and `scratch/round-09/triage/rbf-freshness/`.

## Other things noticed

- **Schedule drift.** The cron is `0 19 * * *` (19:00 UTC). Scheduled runs this month fired
  anywhere from 00:47 to 20:04 UTC, and the last three at 08:04–10:00 UTC, about 13–15 hours
  late. GitHub's scheduling is best-effort (CLAIMS G2). This matters for Round 9's time
  matching, because the hour a run fires decides which benchmark day it is paired with.
- **Open issues #1 and #2** are the 2026-12-10 alert self-test fixtures (a forced `orbitremit`
  error and a forced zero-row run, run 48491436685), not real faults. You can close them. I
  haven't, because I have no write access through the unauthenticated API.
- Outage O1 (`docs/collection-outages.csv`, 2026-10-03 to 2026-12-08) ended. Every scheduled
  run since 10 December has written rows.

## What happens next

- If BNZ errors on the next scheduled run, that makes 3 in a row. I then draft the Tier 3
  reclassification plan for your approval: availability_status, reason and date, the
  PROVIDERS.md row, and a reference to issue #3. I change nothing until you approve.
- If BNZ is observed, the streak is broken and issue #3 can be closed with a link to that run.
