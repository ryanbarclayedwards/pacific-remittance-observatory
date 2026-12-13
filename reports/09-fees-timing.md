# Round 9 — OrbitRemit's fee, benchmark matching by time, NRBT dates, and a validator that cannot pass silently

**Date:** 2026-12-10 to 2026-12-12 (UTC; 2026-12-11 to 2026-12-12 in Australia and New Zealand)
**Scope:** (1) find OrbitRemit's fee on its own public site and record what it says; (2)
match each quote to the latest benchmark published at or before it, instead of by UTC date;
(3) store NRBT's "Last Updated" as a real timestamp, and make the validator enforce the
format and fail loudly if any check it is meant to run cannot run; also rebuild `.venv` on
Python 3.12, run the full suite before every commit, and report the first scheduled run of
Round 8's three new connectors.
**Explicitly out of scope:** deploying the site; pushing or merging until you decided §5.1; new providers or
corridors; a returning-customer price for OrbitRemit unless its pages support it (they do
not, §3.1).

This report follows `docs/REPORTING.md` and assumes no memory of the session. All work is on
a local branch, **`round-09`**. It was merged into `main` and pushed on your instruction
(§5.1).

---

## 2. What I did

1. **Baseline.** System `python3` and the project's `.venv` were both Python 3.8.3. The suite
   cannot run on 3.8 (`tests/test_bnz.py` imports `zoneinfo`, which needs 3.9+; §6.1). CI uses
   3.12. In a temporary 3.12 venv built from `requirements.txt`, the suite passed 107 tests and
   `validate --strict` found 6,265 valid rows.
2. **OrbitRemit fee research** (§3.1). Evidence fetches went through `scratch/round-09/fetch.py`,
   which is Round 8's triage helper with a new output path: robots.txt first, one plain GET
   with the collector's honest User-Agent, no cookies, no retries, at least 3 s between
   requests to one host. That made 9 requests. Bodies, headers and sha256 are in
   `scratch/round-09/triage/orbitremit/`, the log is `scratch/round-09/triage/log.tsv`, and the
   extracted sentences are in `scratch/round-09/orbitremit-fee-statements.txt` and
   `orbitremit-rate-wording.txt`. I reported the findings and a plan, and stopped. You
   approved option A with labelled scenarios, plus time matching ("first sighting, capped at
   end of local day") and the NRBT/validator plan.
3. **`.venv` rebuilt on Python 3.12.14** from `requirements.txt`. The old 3.8 package list is
   saved in the session scratchpad only.
4. **Your check on the returning-customer reading** (§3.1). The pages do not support it, so
   per your instruction that scenario is not built, and Latest prices says why.
5. **Item 3** (`15b1645`): the validator enforces date-time and refuses to run if it cannot;
   NRBT 0.2.0 stores ISO dates; METHODOLOGY v0.10.
6. **Item 2** (`0d05e07`): time-based benchmark matching; METHODOLOGY v0.11; recomputed (§3.2).
7. **Item 1** (`e8b4564`, `85e0579`): schema v0.6 fee-statement fields; the three OrbitRemit
   connectors archive the country page each run; `normalise/reference/scenarios.py`; Latest
   prices section; METHODOLOGY v0.12.
8. **A local collection run** (`eb5748f`), `run-20261210T213106Z-eb8be98a`, 21:31 UTC: NRBT,
   RBF and the three OrbitRemit connectors, 30 rows, all observed (§3.3). The site was
   rendered and all five pages were checked in headless Chrome against a local server, with
   no OJS errors (§3.5).
9. Before each of the five commits: full suite (pytest's own exit status checked) and
   `validate --strict`. Counts: 119 → 126 → 135 → 135 → (data commit: validate only, plus
   the suite on the same code).
10. **Scheduled run** watched through the public GitHub API (§3.4). It ran at 09:35 UTC on
    11 December and committed `65f9746`. I fast-forwarded local `main` to it and ran the
    suite (135 passed) and `validate --strict` (6,326 rows valid) on that head.

---

## 3. Findings

### 3.1 OrbitRemit's fee (all fetched 2026-12-10, 21:03–21:04 UTC)

| Page | HTTP | sha256 (12) | What it says, verbatim |
|---|---|---|---|
| `/tonga` FAQ, "How much does it cost to send money to Tonga?" | 200 | d37e06ab1a17 | "Sending TOP from Australia or New Zealand with OrbitRemit costs just $4 per transaction, and transfers over $10,000 are fee-free. All fees and the exchange rate are shown upfront before you confirm, so there are no surprises." |
| `/fiji` FAQ, same question | 200 | de971833cdcc | The same with "$1 per transaction". |
| `/tonga`, `/fiji`, home page: footnote | 200 | as above | "First transfer is fee-free: The fee-free promotion is valid on your first transfer only and applies when you pay via bank transfer or PayID. Subsequent transfers may attract a fee depending on destination, payment method and transfer amount." |
| Home page (`/pricing` redirects here), FAQ "What are the fees?" | 200 | acbd78df3a62 | "Your first transfer is fee-free. After that, fees start from $0 depending on the destination and payment method." |
| `/legal/terms-of-use` ("last updated on 17 September 2026") | 200 | 58d182a24f5d | "We charge a Transfer fee for each Transfer. You can see our current fees on our Pricing page on our website." and "New customers are eligible for $0 transfer fees on their first transaction." |
| `/fees` | 404 | 8ed68406f121 | (no such page) |
| `/legal/campaigns/promo-rates` | 200 | 0100d5b1145f | "We will display an Effective Rate for transfers above the Promo Rate Cap." "The Effective Rate will be the blended average of the Promo Rate (applied to the first $500 AUD/NZD) and the Standard Rate (applied to the remaining amount) at the time of the transfer." "Existing customers are not eligible for this promotion." "Amounts sent in excess of the Promo Rate Cap will be sent at the FX Rate applicable to the service selected by you at the time of your transaction." |
| Converter pages (archived 2026-12-10) | 200 | `archive/orbitremit/2026/12/10/` | "The promotional rates displayed above apply to new customers only." "The promotional rate is only applied to the first $500.00." |
| `support.orbitremit.com/hc/en-us` (help centre) | **403** | e4f9ed689a93 | A bot challenge: "Enable JavaScript and cookies to continue". **Hard stop: not retried, no workaround.** |

Robots.txt for `www.orbitremit.com` allows every path fetched. It disallows only `/api/`,
`/amplifier` and three promo landing paths.

**Your check: does the page say the standard rate applies to returning customers? No.**
Above the cap, the table does not show the standard rate. The promo terms say it shows "an
Effective Rate", a blend of the promotional rate (first $500) and the standard rate (the
rest), and the converter says the displayed rates "apply to new customers only". No page
states what rate a returning customer gets. The terms say only that the part above the cap
is converted at "OrbitRemit's standard exchange rate", and elsewhere "at the FX Rate
applicable to the service selected by you", which suggests the rate may vary by delivery
method. So, following your instruction, **the returning-customer scenario is not built**,
and Latest prices says why. The new-customer scenario is built (§4.4).

The fee wording also leaves open which currency "$4" is in and which payment methods it
covers. The country pages' structured data carries `dateModified: 2026-12-10`, which is
probably the site's build date, not a fee effective date (§9).

**A finding for §5.2:** the blend rule does hold arithmetically. If received(A) = 500 × promo
+ (A − 500) × S, then S = (received(A) − received(500)) / (A − 500). On the 21:31 UTC run this
gives the same S at every above-cap amount, to about five significant figures:

| Corridor | Promo rate (A=500) | S at 1,000 | S at 5,000 | S at 10,000 |
|---|---|---|---|---|
| AUD→TOP | 1.562340 | 1.487940 | 1.487940 | 1.487940 |
| NZD→TOP | 1.286360 | 1.225120 | 1.225111 | 1.225111 |
| AUD→FJD | 1.512900 | 1.479680 | 1.479689 | — |

Evidence: `scratch/round-09/implied-standard-rate.txt`. **This is not used anywhere.** It is
recorded as an analysis note only (CLAIMS I8, maintainer decision 2026-12-11), with nothing on
the site.

### 3.2 Benchmark matching by time: how many figures change

| | Old rule (UTC date of `collected_at`) | New rule (METHODOLOGY v0.11) |
|---|---|---|
| Provider rows | 1,476 | 1,476 |
| Computed | 1,191 | 1,191 |
| `fee_unknown` | 285 | 285 |
| Matched by date / by time | n/a | 1,188 / 3 |

**0 of 1,191 cost figures change in value.** No status changes.

- **The 1,188 rows from the 2023 audit** are on date matching by your decision. Their
  `collected_at` is always `T00:00:00+00:00`, a date rather than an instant.
- **BNZ's 3 rows** (collected 12:02 UTC on 10 December) still match NRBT's 10 December rate
  and still cost **8.5252%**. They are now flagged `benchmark_is_carried_forward = true`,
  `benchmark_age_days = 1`. That is correct under the new rule: 12:02 UTC is 01:02 on
  11 December in Tonga, so the rate is the previous day's. The rate counts as available from
  `2026-12-10T08:04:25Z`, its first sighting.
- **Sensitivity, not the rule:** had the audit's midnight-UTC dates been read as instants, 768
  of 1,188 figures would have moved, by a mean of 0.36 pp and at most 1.09 pp.

Evidence: `scratch/round-09/cost-compare.txt`, `cost-old-utc-date.csv`, `cost-new-time.csv`.

The 26 new-customer scenario rows (§3.3) are computed only under the new rule. The Tonga rows
are matched to NRBT's 10 December rate at age 1: at 10:31 on 11 December Tonga time, NRBT's
page still said "10 December 2026". The Fiji rows are matched to RBF's 11 December rate,
first seen seconds earlier in the same run.

**Two defects in the old lookup, found while building the new one:**

1. **It filed live NRBT rates under the UTC date we collected them, not the bank's stated
   date.** In 14 of 56 live rows they differ. Example: the rate NRBT dated 11 September,
   collected at 21:14 UTC on 12 September, was treated as the 12 September rate, so a
   weekend carry-forward was never flagged. The old rule is kept unchanged (as
   `--match utc-date`) so Round 4's published figures stay pinned. The new rule keys every
   rate by the publisher's own date.
2. **The NRBT historical backfill holds two different rates for one date** on 2019-11-28 and
   2021-08-09, in both currencies, all from one archived file. NZD MID 0.6704 and 0.6707 on
   2019-11-28; 0.6306 and 0.6284 on 2021-08-09. The old lookup silently kept the last in file
   order. The new one gives no benchmark for a quote that resolves to either date. No quote
   does today. CLAIMS H6.

### 3.3 Local run `run-20261210T213106Z-eb8be98a` (2026-12-10, 21:31 UTC)

| Connector | Version | Rows | Key values |
|---|---|---|---|
| `benchmarks.nrbt` | 0.2.0 | 2 | 1.344086 TOP/NZD, 1.615248 TOP/AUD; `source_last_updated` = `2026-12-10T00:00:00+13:00` (page: "10 December 2026") |
| `benchmarks.rbf` | 0.1.0 | 2 | 1.519757 FJD/AUD, 1.251251 FJD/NZD, dated 2026-12-11 |
| `orbitremit` (AUD→TOP) | 0.3.0 | 9 | A$500 → T$781.17; A$1,000 → T$1,525.14; fee null; statement "$4 per transaction" |
| `orbitremit.nzd_top` | 0.2.0 | 9 | NZ$500 → T$643.18; NZ$1,000 → T$1,255.74; fee null; statement "$4" |
| `orbitremit.aud_fjd` | 0.2.0 | 8 | A$500 → FJ$756.45; A$1,000 → FJ$1,496.29; fee null; statement "$1" |

All 30 rows are observed. The archived country pages have the same sha256 as the 21:03 UTC
evidence fetch, so the pages were unchanged. The month file gained the four v0.6 columns
through `collect.store`'s header migration: the 42 existing rows are identical in every
existing column (checked by parsing, since git treats the CSV as binary). Full table:
`scratch/round-09/run1-rows.txt`.

**New-customer first-transfer scenario** (derived, not stored; fee 0, bank transfer or PayID):

| Corridor | A$/NZ$ 500 (promotional) | 1,000 (blend) | 5,000 (blend) | 10,000 (blend) |
|---|---|---|---|---|
| AUD→TOP (NRBT, 1 day old) | 3.28% | 5.58% | 7.42% | 7.65% |
| NZD→TOP (NRBT, 1 day old) | 4.29% | 6.57% | 8.40% | 8.62% |
| AUD→FJD (RBF, same day) | 0.45% | 1.54% | 2.42% | — |

For comparison, BNZ NZD→TOP (reconstructed, fee 0, any customer) is 8.53% at NZ$200, 500
and 1,000. **This compares a once-only promotional price with an ordinary bank price.** It
says nothing about what OrbitRemit's returning customers pay, which cannot be computed
(§3.1). The site shows it this way: labelled, beside BNZ, not as a ranking. Evidence:
`scratch/round-09/scenarios-run1.csv`.

### 3.4 First scheduled run of Round 8's connectors

**It ran and committed: three of the four new connectors observed, BNZ failed with a read
timeout.** Run `48755492469` (`collect.yml`, event `schedule`) was created
2026-12-11T09:35:18Z on `9ccb160`, the head pushed under §5.1, and finished `success` at
09:36:28Z. Its collector commit is `65f9746` ("collect: 2026-12-11"), collection run
`run-20261211T093541Z-9230c69c`. This run used Round 8's connectors *and* this round's
changes for the first time on the schedule. Evidence: three unauthenticated GitHub API
requests (2026-12-10 21:03 and 21:30 UTC, 2026-12-12 00:45 UTC) saved with headers and
sha256 under `scratch/round-09/github-api/`; row dump in
`scratch/round-09/sched-run-20261211.txt`.

| Connector | Version | Rows | Result |
|---|---|---|---|
| `benchmarks.nrbt` | 0.2.0 | 2 | observed; `source_last_updated` = `2026-12-11T00:00:00+13:00` (page: "11 December 2026"). This is the first scheduled ISO value, and it passes the new format gate |
| `benchmarks.rbf` | 0.1.0 | 2 | observed; 1.519757 FJD/AUD, 1.251251 FJD/NZD, dated 2026-12-11 |
| `orbitremit` (AUD→TOP) | 0.3.0 | 9 | observed; A$500 → T$783.97, A$1,000 → T$1,530.61; fee null; Tonga statement attached |
| `orbitremit.nzd_top` | 0.2.0 | 9 | observed; NZ$500 → T$647.88, NZ$1,000 → T$1,264.91; fee null; Tonga statement attached |
| `orbitremit.aud_fjd` | 0.2.0 | 8 | observed; A$500 → FJ$757.21, A$1,000 → FJ$1,497.80; fee null; Fiji statement attached |
| `bnz` | 0.1.0 | 1 | **`error`**: "connection failed fetching https://www.bnz.co.nz/personal-banking/international/exchange-rates: ReadTimeout: The read operation timed out". The failure record is archived (`archive/bnz/2026/12/11/60a88adf….json.gz`, `status_code` 0, empty body). No price, no fee: `amount_received` and `fee` are null |

Checks, all on `main` at `65f9746`:

- The 72 rows already in `store/observations/2026-12.csv` are identical (checked by
  parsing), and the columns are unchanged. The run appended 31 rows.
- Full suite: **135 passed** (pytest exit 0). `validate --strict`: **6,326 rows valid**
  (exit 0), so every new row resolves to an archived file and passes the date-time gate.
- Both country pages were archived again. The fee sentences are word-for-word the same as
  on 10 December, but the page bytes differ (Tonga sha256 `94a9bf73ff61…` vs
  `d37e06ab1a17…`), so the hash alone cannot show "unchanged". The pages appear to be
  rebuilt daily (cf. `dateModified`, §9).
- Recomputed with the reference code: **1,191 computed** costs (unchanged: the new
  OrbitRemit rows are `fee_unknown` by design), 311 `fee_unknown`, 1 `not_observed` (the
  BNZ error).

**New-customer first-transfer scenario on the scheduled rows** (derived, not stored; fee 0,
bank transfer or PayID; every benchmark matched by time, same day, not carried forward):

| Corridor | 500 (promotional) | 1,000 (blend) | 5,000 (blend) | 10,000 (blend) |
|---|---|---|---|---|
| AUD→TOP (NRBT, same day) | 2.08% | 4.41% | 6.28% | 6.51% |
| NZD→TOP (NRBT, same day) | 2.92% | 5.23% | 7.08% | 7.31% |
| AUD→FJD (RBF, same day) | 0.35% | 1.44% | 2.32% | — |

The Tonga figures are 1.14–1.37 points lower than in §3.3's local run. The local run
matched NRBT's 10 December rate (one day old); this run matched the 11 December rate, 0.87%
lower in TOP per AUD and 0.69% lower in TOP per NZD. Re-pricing this run's quotes against the
10 December rate splits the change. **The benchmark day accounts for 0.81–0.85 points on
AUD→TOP and 0.64–0.67 on NZD→TOP. OrbitRemit's own rate accounts for 0.33–0.35 and
0.67–0.70.** So on AUD→TOP most of the fall is the benchmark, and on NZD→TOP about half.
The benchmark-day part alone is larger than Round 4's 0.44-point gap between benchmark
sources. On your instruction this is recorded in METHODOLOGY §2.3 (v0.13), CLAIMS I9 and
on the Over time page. One day's movement is not a trend. Evidence:
`scratch/round-09/scenarios-sched-20261211.csv`,
`scratch/round-09/benchmark-day-decomposition.txt`.

**The health gate alerted as designed.** It opened issue **#3**, "[collector] bnz: error",
at 2026-12-11T09:36:25Z, and the job stayed green (a single connector error does not turn the
run red). Every step of job `collect` succeeded. Evidence: the issue list and the run's job
steps, fetched unauthenticated on 2026-12-12 and saved with headers and sha256 under
`scratch/round-09/alerting/`. I missed this in the first version of this section.

**BNZ: one failure, not yet a pattern.** BNZ's only earlier rows are from Round 8's local
run (10 December 12:02 UTC, from this machine), so this was its first run from a GitHub
runner. One timeout does not show why it failed: BNZ could have been slow, or it could be
refusing or stalling requests from data-centre addresses. I have not retried it, and I have
not tested the cause. Under CLAUDE.md §4.1 the three-strike rule starts here. If the next two
scheduled runs also fail, BNZ should be reclassified to Tier 3 with an issue. I would not
raise the timeout, add retries or change anything else before a second failure (§10).

**Today's run (12 December UTC) has not happened yet.** At 00:45 UTC on 12 December the
latest `collect.yml` run was still `48755492469`. This report covers runs up to that point.

**Addendum, 2026-12-13: BNZ reclassified to Tier 3.** The next two scheduled runs failed the
same way: `48960723802` (12 December, 10:00 UTC) and `49084062107` (13 December, 07:52 UTC).
Both were ReadTimeouts on the exchange-rates page, so that is three failures in a row, and
issue #3. Nothing was retried, no timeout was raised, and collection was not moved to another
network. The maintainer approved reclassification on 2026-12-13 as *unreachable from cloud
infrastructure (GitHub Actions); reachable from a residential connection on 10 Dec 2026*,
with BNZ kept as a candidate for occasional manual collection (`manual_audit`). `bnz` is
removed from `collect/run.py`'s registry; its code and golden tests stay. BNZ was the only
bank collected automatically, so this is one data point that banks may be unobservable from a
cloud collector, not a measured pattern (PROVIDERS.md, "Banks from a cloud collector"; CLAIMS
I10). Plan and evidence: `scratch/round-09/plan-bnz-tier3.md`,
`scratch/round-09/alerting/bnz-watch.md`.

### 3.5 Site

- **Latest prices** has a new section, "OrbitRemit's fee". It shows each country page's
  statement verbatim, with its URL and collection time, and explains in plain words why
  OrbitRemit's total cost is not shown and why there is no returning-customer price (quoting
  the promo terms). It then shows the scenario table for each corridor, with BNZ's rows
  beside it on NZ→Tonga.
- In the main table, OrbitRemit's fee cell reads "Not applied: see OrbitRemit's fee", and its
  cost cell reads "Not computed: the stated fee is for a different customer than this rate".
  Rows from before this round, which have no statement, still read "Not stated by source".
- Benchmark ages display as whole days ("1", not "1.0").
- The Data and Over time pages describe time matching. The NRBT benchmark date column shows
  the date part of the new ISO values.
- Not deployed; `site.yml` stays manual.

### 3.6 Validator

Before this round, the schema's four `"format": "date-time"` fields were never checked.
jsonschema checks a format only if it is given a format checker and the format's optional
package is installed (`rfc3339-validator` for date-time), and neither was the case. In the 3.12 venv,
`FormatChecker().conforms("10 December 2026", "date-time")` returned `True`. Now:

- Before reading any row, the validator requires every format the schema uses to have a
  registered checker **and** to pass a self-test: known-good values accepted, known-bad
  values ("10 December 2026", "2026-12-10", a timestamp without an offset) rejected.
  Otherwise it prints `VALIDATOR CANNOT RUN: …` and exits 2, whatever the flags.
- `rfc3339-validator==0.1.4` and its dependency `six==1.17.0` are pinned.
- Connector tests validate with the same checker.
- 54 stored values fail the format: every live NRBT row from connector 0.1.0, 2026-09-09 to
  2026-12-10. They are kept and exempted by exact (observation ID, field, stored value) in
  `normalise/format_exemptions.csv`. An exemption that matches nothing is itself an error
  (CLAIMS H5).

---

## 4. Decisions I made

1. **Date-only timestamps are stored at 00:00 in the source's own zone** (NRBT:
   `+13:00`), documented as a storage convention that carries no time information
   (METHODOLOGY §4, v0.10). The time-matching code reads the date only, never that midnight.
   Reversible going forward; rows already written keep it.
2. **"Date-only" quotes are named by connector** (`DATE_ONLY_CONNECTORS =
   {"manual_audit.2023_import"}`), not inferred from a midnight timestamp. A real quote at
   00:00 UTC must not be mistaken for a date. Reversible.
3. **Carry-forward under time matching** means "the matched rate's stated date is earlier
   than the quote's own date in the publisher's zone". So a weekday quote made before that
   day's rate is published is flagged, with its age (as BNZ's now are), not only weekends and
   holidays. CLAUDE.md §1.1's exception was written for weekends and holidays. I read "the
   source publishes none for that date [yet]" as within it, because the flag is never
   dropped. Reversible: a one-line change in `_resolve_at` (§9).
4. **Two different rates for one stated date give no benchmark.** The time path refuses
   rather than picking one or falling back to an older date (that would be a silent
   substitute). Reversible.
5. **The scenario covers every OrbitRemit amount**, not only those up to $500. Above $500 the
   published figure is the blend a new customer actually gets on a first transfer, and it is
   labelled "Blend: promotional rate on the first $500, standard rate on the rest". Your
   brief said "promotional rate". I read it as "the new-customer rate as published". If you
   meant up to $500 only, the change is one filter. Reversible.
6. **The scenario re-reads its evidence from the archive** (country page and converter page)
   instead of trusting the stored `fee_statement` text, so it remains a pure function of
   archived artefacts (CLAUDE.md §1.2). If an archived page lacks the fee-free sentence, no
   scenario is produced. Reversible.
7. **`fee_source_url`/`fee_raw_payload_*` were not reused.** Schema v0.5 defines them as null
   whenever `fee` is null. Four new trailing fields (v0.6) keep that meaning intact.
   Additive; not reversible without another schema version.
8. **Country-page fetch failures never block the rates.** The statement is null with the
   reason in `status_detail`. The page is fetched only when the converter produced prices:
   one extra request per corridor per run, and two to `/tonga` because two connectors use it.
9. **A local collection run was made** so the site and scenario could be checked on real
   rows. It appends through the normal collector, as in Rounds 6–8.
10. **The connectors' `methodology_version`** is "0.12" for the three OrbitRemit connectors.
    NRBT is left at "0.2", which matches what earlier rounds did for unrelated changes. This
    could be read differently (§9).

## 5. Decisions I did not make

1. **[DECIDED 2026-12-11: merge and push. Done.** At 21:51 UTC `origin/main` had nothing new,
   because the scheduled run had not committed. `main` was fast-forwarded to `round-09` (no
   merge commit and no rows to reconcile), the full suite passed (135) on that head,
   `validate --strict` found 6,295 rows valid, and `main` was pushed: `d3043af..9ccb160`.
   **Consequence:** the next scheduled run checks out this code, so §3.4 tests Round 8's
   connectors *and* this round's changes together.**]** **Push and merge.** Branch `round-09`
   had five commits on `main`'s `d3043af`. The scheduled
   collector commits to `main` daily, and it and my local run both append to
   `store/observations/2026-12.csv`, so the merge needs the Round 8 treatment: keep every row
   of both, in collection order, with the header migration applied. Options: (a) I merge and
   push when you say so; (b) you do it. **Recommendation: (a), after you have read this.**
   Not done because pushing is outward-facing.
2. **[DECIDED 2026-12-11: not published.** You decided not to publish a returning-customer
   price, because BNZ's reconstruction differs in kind: both of its inputs are published. The
   recovered rate and the method are recorded as an analysis note only (CLAIMS I8), with
   nothing on the site. What I put to you is kept below.**]** **A returning-customer scenario
   from the implied standard rate.** §3.1 shows the
   promo terms' blend rule recovers one standard rate per corridor, consistent to about five
   significant figures. A "returning customer" scenario could then be reconstructed as S plus
   $4 (or $1). That rests on two readings the pages do not state: that a returning customer
   gets "OrbitRemit's standard exchange rate" (implied by "Existing customers are not
   eligible for this promotion", but the terms also say the rate depends on "the service
   selected"); and that "$4" is in the sending currency. Options: (a) do not build (current);
   (b) build it labelled **reconstructed**, with both readings stated on the site, as BNZ's
   prices are reconstructed. **Recommendation: (b) is defensible but your call.** It would be
   the most relevant OrbitRemit price, and the arithmetic is exact. The risk is presenting a
   price no OrbitRemit page actually states.
3. **The CLAIMS H6 duplicates** (two NRBT rates for one date). Options: re-parse the archived
   file and record what it actually holds for those dates (a QA task); leave as is. No
   current quote is affected. **Recommendation:** check the archived file in a QA round.
4. **CLAUDE.md §1.1's carry-forward wording** (decision 4.3). Options: amend it to say a
   benchmark from an earlier day may be used whenever no later one had been published at
   the quote's moment, always flagged; or restrict flagging to weekends and holidays.
   **Recommendation:** amend CLAUDE.md; your file, so not touched.
5. **Wise and ANZ Australia** (Round 8's "next round") were not started; out of scope.

## 6. Errors and anomalies

1. Test collection on Python 3.8 (both system `python3` and the old `.venv`):

   ```
   ERROR collecting tests/test_bnz.py
   ImportError while importing test module '/Users/ryanbedwards/pacific-remittance-observatory/tests/test_bnz.py'.
   E   ModuleNotFoundError: No module named 'zoneinfo'
   ```

   I ran 3.8 first by mistake. The suite has been run on 3.12 since.
2. **The full suite caught a miss before the first commit.** `collect/run.py`'s registry still
   declared NRBT 0.1.0:

   ```
   E       AssertionError: assert '0.1.0' == '0.2.0'
   FAILED tests/test_run.py::test_registry_metadata_matches_connector_constants[benchmarks.nrbt]
   ```

   Fixed before committing.
3. **My own `&&` chain stopped a commit.** `git diff --cached … | grep -c "^-[^-]"` printed
   `0` and exited 1, so the following `git commit` of the data never ran. Round 8's pipeline
   mistake had the opposite effect: a commit went in with a failing test. Nothing wrong was
   committed this time. I verified the store change by parsing instead and committed
   separately.
4. My own test file had two bugs on its first run: rows built after the store directory had
   been patched, and a monkeypatched `FormatChecker` that called itself. Fixed before any
   commit.
5. OrbitRemit help centre: `HTTP 403`, body includes `Enable JavaScript and cookies to
   continue`. Recorded as a hard stop (CLAIMS I7).
6. pandas emitted `Pandas4Warning: The 'lsuffix' and 'rsuffix' keywords in DataFrame.join are
   deprecated` from my scratch comparison script. The script has been changed; the project's
   code is not affected.
7. **BNZ timed out on its first scheduled run** (§3.4). The stored detail reads:

   ```
   connection failed fetching https://www.bnz.co.nz/personal-banking/international/exchange-rates: ReadTimeout: The read operation timed out
   ```

   Not retried and not diagnosed. It is the first failure of three under CLAUDE.md §4.1.

## 7. Repository changes

| File | Why |
|---|---|
| `requirements.txt` | Pin `rfc3339-validator==0.1.4`, `six==1.17.0` |
| `normalise/validate.py` | Format checker plus self-test; exit 2 if any check cannot run; per-value exemptions; v0.6 statement-artefact gate |
| `normalise/format_exemptions.csv` (new) | The 54 pre-existing text dates, exact ID and value |
| `collect/benchmarks/nrbt/connector.py` | 0.2.0: ISO `source_last_updated`; page words in `status_detail` |
| `collect/benchmark_lookup.py` | Time-basis path in `resolve_benchmark_rate`; stated-date lookup; conflicts |
| `normalise/reference/cost.py` | `match="time"` default, `--match utc-date`, two new output columns, integer ages |
| `normalise/reference/scenarios.py` (new) | New-customer first-transfer scenario; no returning-customer scenario, with the reason |
| `collect/orbitremit/fee_statement.py` (new) | Fetch, archive and parse the country page's fee wording |
| `collect/orbitremit/corridor.py`, `connector.py`, `aud_fjd.py`, `nzd_top.py` | Attach the statement; versions 0.3.0 / 0.2.0 / 0.2.0 |
| `collect/run.py` | Registry versions |
| `schema/observation.schema.json` | v0.6: four `fee_statement*` fields |
| `docs/METHODOLOGY.md` | v0.10 (§4 date-only timestamps), v0.11 (§2.3 matching by time), v0.12 (§2.5 statements and scenarios) |
| `CHANGELOG.md` | Migration notes for all of the above |
| `CLAIMS.md` | H5, H6, I5, I6, I7 |
| `site/latest.qmd`, `site/common.js`, `site/prep.sh`, `site/data.qmd`, `site/over-time.qmd` | OrbitRemit fee section, scenarios, wording for time matching |
| `tests/test_validate.py`, `test_orbitremit_fee_statement.py`, `test_scenarios.py` (new); `test_benchmark_lookup.py`, `test_nrbt.py`, `test_reference_cost.py`, `test_bnz.py`, `test_rbf.py`, `test_orbitremit_corridor.py`, `test_run.py` | New behaviour; connector tests validate formats |
| `tests/fixtures/orbitremit/country-tonga-2026-12-10.html`, `country-fiji-2026-12-10.html` (new) | Golden fixtures (third-party pages kept for verification, as LICENSE says) |
| `store/observations/2026-12.csv`, 7 new `archive/` files | Local run, append-only |
| `reports/09-fees-timing.md` | This report |
| `scratch/round-09/` (new) | Evidence for this report: triage fetches, GitHub API responses, comparisons, run dumps, scenario outputs |

`.venv` (git-ignored) was rebuilt on 3.12. Nothing under `scratch/round-09/` is committed yet.
It is evidence, committed with this report.

## 8. Claims register delta

- **H5 (new, CLOSED going forward):** 54 NRBT rows hold page text in a date-time field;
  exempted one by one.
- **H6 (new, OPEN):** two NRBT backfill rates for one date, 2019-11-28 and 2021-08-09.
- **I5 (new, VERIFIED wording; currency and payment method NOT STATED):** OrbitRemit's country
  pages state $4 (Tonga) and $1 (Fiji) per transaction, and that the first transfer is free
  when paid by bank transfer or PayID.
- **I6 (new, VERIFIED):** converter rates are new-customer rates and a blend above $500; no
  page states a returning customer's rate.
- **I8 (new, ANALYSIS NOTE):** the implied standard rate per corridor and the method. It is
  not a published figure and is used for no price.
- **I7 (new, VERIFIED):** the terms point to a "Pricing page" that redirects to the home
  page; `/fees` is a 404; the help centre is behind a bot challenge.

## 9. Confidence flags

- **"First sighting" depends on when our collector ran.** Collection drifts by up to 20 h
  (CLAIMS G7), so a rate can appear "available" later than it really was. The error is
  always in the safe direction (never earlier than it existed), but it can push a quote onto
  the previous day's rate.
- **The new carry-forward flag fires on ordinary weekdays** when a quote precedes that day's
  publication (BNZ's 3 rows). That is a reading of CLAUDE.md §1.1 (§4.3, §5.4).
- **Tonga's offset (+13, no daylight saving) and Fiji's come from the system's IANA
  database**, not from the banks. A change in either country's rules would shift dates near
  midnight.
- **"$4" is not used anywhere**, so its currency does not affect any figure. The site says
  the currency is unstated.
- **`dateModified: 2026-12-10` on the country pages is probably a build date**, not a fee
  date. I did not treat it as either.
- **The scenario's fee of 0 holds only for bank transfer or PayID**, per the footnote. A
  debit-card first transfer may not be free. The label says so.
- **The implied standard rates (§3.1) are arithmetic on published numbers and the published
  blend rule.** I have not shown that OrbitRemit actually charges returning customers that
  rate.
- **The site was checked headlessly** (DOM scan and screenshots), not in an interactive
  browser.

## 10. Recommended next round

1. **Watch BNZ on the next two scheduled runs** (§3.4). Two more failures make three in a
   row: then reclassify it to Tier 3 with an issue (CLAUDE.md §4.1), rather than add
   retries or a longer timeout to force it through.
2. A QA task on CLAIMS H6: re-read the archived NRBT backfill file for the two duplicated
   dates.
3. Then Round 8's recorded next builds: Wise (its own quote only) or ANZ Australia
   (`client_api`).

Deliberately left undone: deploying the site; any returning-customer figure; any change to
CLAUDE.md.
