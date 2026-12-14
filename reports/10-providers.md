# Round 10: Wise and ANZ (Australia) connectors, BNZ's reclassification, and the first cloud run of a second bank

**Date:** 2026-12-13 to 2026-12-14 (UTC).
**Scope:** build two approved providers, **Wise** (AUD→FJD and NZD→TOP, Wise's own quote at
1,000 only) and **ANZ (Australia)** (AUD→FJD and AUD→TOP, with the fee table's missing date
recorded as null). Report their first run from GitHub Actions, and record whether ANZ, a bank,
can be collected from the cloud host that could not reach BNZ.
**Also covered, because it happened in the same working session:** BNZ's reclassification to
Tier 3 and a correction to it (§3.1, §6.1). The source-freshness check for benchmarks (§3.1)
and the RBF investigation behind it.
**Explicitly out of scope:** deploying the site (its workflow is manual and was not run);
AUD→WST (Samoa), deferred by the maintainer to the next round with a Samoa benchmark; any
amount other than 1,000 for Wise; ANZ's "sent in AUD" option.

This report follows `docs/REPORTING.md` and assumes no memory of the session. All work was
committed to `main` and pushed under CLAUDE.md §4's standing rule. That rule allows a push when
the full test suite and `validate --strict` pass, no new top-level folder or file type is
added, and no workflow, licence, citation or schema version changes. Each push below met all
four conditions.

---

## 2. What I did

1. **2026-12-13, before this round's build: BNZ.** BNZ's NZD→TOP connector had timed out on
   three consecutive scheduled runs: 48755492469, 48960723802 and 49084062107, on 11, 12 and
   13 December. The maintainer approved reclassifying it to Tier 3 as *"unreachable from
   cloud infrastructure (GitHub Actions); reachable from a residential connection on 10 Dec
   2026"*. I removed `bnz` from the collector's registry (d7f7faf). I moved its last prices out
   of the live tables on the site into a "No longer collected automatically" section
   (0b340c4), and added a Coverage section on the finding (6be7a0d).
2. **2026-12-13: source-freshness check** (adb95d0). The health gate now opens an issue if a
   benchmark's values are identical on its three most recent weekday collections, for every
   currency. This came from a suspected stuck RBF page. Re-reading the archived pages showed
   RBF was updating normally; the suspicion came from my own misreading of a summary.
3. **Plan** (`scratch/round-10/plan.md`), approved by the maintainer on 2026-12-13 with three
   decisions: Fiji and Tonga only for ANZ, with Samoa next round; archive Wise's page in full;
   the maintainer to trigger the first run by hand.
4. **Fresh evidence**, 2026-12-13 about 09:47–09:48 UTC. One robots-checked GET each of Wise's two
   converter pages, ANZ's rate feed and ANZ's fee config, with the collector's honest
   User-Agent (`scratch/round-10/fetch.py`, output in `scratch/round-10/triage/`). Robots.txt
   allowed all four, and all four returned HTTP 200. The page structures matched Round 8's
   triage of 10 December.
5. **Wise built** (415af2a): `wise.aud_fjd`, `wise.nzd_top`. While writing it I found I had
   set `amount_sent_includes_fee = true` from the arithmetic, which METHODOLOGY §2.2 forbids
   (§6.3). I changed it to null before pushing.
6. **Correction, pushed separately** (bc5ede6): the BNZ row I had edited in d7f7faf had its
   columns shifted by one (§6.1).
7. **ANZ (Australia) built** (fd605a7): `anz_au`. The orientation and fee treatment come from
   ANZ's own converter code, archived in Round 8 (§3.3).
8. **2026-12-13 10:12 UTC: the maintainer triggered the collect workflow by hand** (run
   49096948294, `workflow_dispatch`, head fd605a7). It committed d6f4fa4, "collect: 2026-12-13".
9. **2026-12-14 about 03:30 UTC:** `git pull`. I archived the run list
   (`scratch/round-10/github-api/`), read every row of the run, and computed costs with the
   reference implementation (`scratch/round-10/cost-run-20261213T101317Z.txt`). I recorded
   ANZ's result in CLAIMS I10, and corrected the four site problems the new rows exposed (§3.5).

---

## 3. Findings

### 3.1 Earlier in the session (summarised; evidence in `scratch/round-09/`)

| Item | Result | Evidence |
|---|---|---|
| BNZ, 3 scheduled runs | `error` each time: `connection failed fetching https://www.bnz.co.nz/personal-banking/international/exchange-rates: ReadTimeout: The read operation timed out` | `scratch/round-09/alerting/bnz-watch.md`; issue #3 |
| BNZ reclassified | Tier 3, unobservable, 2026-12-13; candidate for occasional `manual_audit`; re-check by 2027-03-13; not moved to another network | PROVIDERS.md BNZ row; CLAIMS I10 |
| RBF "unchanged since 10 Dec" | **False alarm, mine.** The 10 Dec page gave the 10 December rate (AUD 0.6551 per FJD), and later pages gave the 11 December rate (AUD 0.658). The 12 and 13 Dec repeats are a weekend | `scratch/round-09/rbf-freshness.txt` |
| Source-freshness check | Built and pushed: issue, not red; no holiday calendar (maintainer accepted false alarms around 25 Dec and 1 Jan) | `collect/report_failures.py`; `scratch/round-09/plan-source-freshness.md` |

### 3.2 Collect runs since fd605a7

| GitHub run | Event | Fired (UTC) | Head | Conclusion | collection_run_id |
|---|---|---|---|---|---|
| 49096948294 | `workflow_dispatch` (the maintainer) | 2026-12-13 10:12:54 | fd605a7 | success | `run-20261213T101317Z-5ab9cf3c` |

That is the only one. At 03:31 UTC on 14 December no scheduled run had fired since fd605a7.
The previous scheduled run (49084062107, 07:52 UTC on 13 December) ran on older code
(adb95d0), without either connector. Recent scheduled runs have fired between 07:52 and 10:00
UTC, so the next is expected some hours after this report. **There is no scheduled run to
compare with the manual one** (§9).

Every connector observed in run 49096948294:

| Connector | Rows | Status |
|---|---|---|
| benchmarks.nrbt | 2 | observed |
| benchmarks.rbf | 2 | observed |
| orbitremit | 9 | observed |
| orbitremit.aud_fjd | 8 | observed |
| orbitremit.nzd_top | 9 | observed |
| **wise.aud_fjd** | **1** | **observed** |
| **wise.nzd_top** | **1** | **observed** |
| **anz_au** | **6** | **observed** |

### 3.3 The new connectors' rows (run 49096948294)

| Connector | Corridor | Sent | Received | Fee | Rate | Quote time field | Collected (UTC) |
|---|---|---|---|---|---|---|---|
| wise.aud_fjd | AUD→FJD | 1,000 | 1,436.15 | 53.21 (AUD, a reading) | 1.51686 | `provider_quote_timestamp` 2026-12-13T10:13:25Z | 10:13:25 |
| wise.nzd_top | NZD→TOP | 1,000 | 1,226.01 | 57.97 (NZD, a reading) | 1.30146 | `provider_quote_timestamp` 2026-12-13T10:13:26Z | 10:13:26 |
| anz_au | AUD→FJD | 200 / 500 / 1,000 | 292.36 / 730.90 / 1,461.80 | A$0 | 1.4618 | `source_last_updated` 2026-12-10T19:30:15Z | 10:13:26 |
| anz_au | AUD→TOP | 200 / 500 / 1,000 | 309.38 / 773.45 / 1,546.90 | A$0 | 1.5469 | `source_last_updated` 2026-12-10T19:30:15Z | 10:13:26 |

Archived artefacts are under `archive/wise/2026/12/13/` and `archive/anz-australia/2026/12/13/`.
ANZ's rate feed said `"effectiveDate": "2026/12/10 19:30:15 UTC"`, which is 06:30 on Friday
11 December in Sydney. The run was on Sunday evening in Sydney, so that is the last business
day's rate.

**How each was built** (CLAIMS I11, I12):

- **Wise.** Wise's converter page (`https://wise.com/au/currency-converter/aud-to-fjd-rate`,
  `…/nz/currency-converter/nzd-to-top-rate`) embeds JSON (`__NEXT_DATA__`) with a
  `comparisonTable`. It has a fixed `sendAmount` of 1000 and a list of `quotes`. Exactly one
  entry has `alias: "wise"`. The connector reads only that entry's `rate`, `fees`,
  `receivedAmount` and `dateCollected`, and stops with an error row if there are zero or
  several. The other entries are quotes for other firms that Wise collected. They are never
  read (CLAUDE.md §1.4). A test replaces every other entry's values with unique markers and
  checks none appears in the output. Deliberately breaking the selector (taking the first quote
  instead) makes that test fail, so it does test what it claims to. The archived page still
  contains those other quotes, as served. Nothing reads them, and PROVIDERS.md says so.
- **ANZ (Australia).** Two public files that ANZ's own converter loads. The rates come from
  `https://www.anz.com/productdata/fxrates/fxrates.asp`, a JSONP feed with no key, token or
  session. The fees come from `https://www.anz.com.au/content/dam/anzcomau/configs/tools/fx.js`.
  ANZ's converter script (main.js, archived in Round 8) computes the converted amount as
  `amount × ttsel`; that fixes the orientation as foreign units per A$1. It computes the total
  payable as amount + ANZ transfer fee, and the estimated received amount as converted − estimated
  correspondent fee. The connector does the same. For Internet Banking, Pacific country, sent
  in foreign currency, under A$10k, ANZ's fee was 0. The estimated correspondent fee was 0 for
  FJD to Fiji and TOP to Tonga. `fx.js`'s only date is `"effectiveDate": "2016/12/19 19:21:03 UTC"`.
  That is a field in the file, not a date for the fee schedule, so `fee_schedule_date` is
  null, as the maintainer required.

### 3.4 Costs on AUD→FJD at A$1,000, against the same benchmark

All from the reference implementation (`normalise.reference.cost`, matching by time, carry-forward
on) on run 49096948294. Every computed figure uses the **same RBF row**: 1.519757 FJD per AUD,
which is RBF's "11 December 2026" rate of AUD 0.658 per FJD, inverted. It was carried forward
2 days, because RBF publishes nothing at weekends. Benchmark observation
`e2c72a2b-e7b5-4b13-9ae5-cd9b3fc65317`.

| Provider | Price | Received (FJD) | Fee | cost_pct | Notes |
|---|---|---|---|---|---|
| ANZ (Australia) | Reconstructed from rate feed and fees, Internet Banking, sent in FJD | 1,461.80 | A$0 | **3.81%** (3.8136) | Excludes any fee the recipient's bank charges (§9) |
| Wise | Wise's own quote | 1,436.15 | 53.21 | **5.50%** (5.5013) | Fee currency is a reading (§4.4) |
| OrbitRemit | Its converter's rate, new-customer promotional/blended | 1,499.88 | not stated | **not computed** (`fee_unknown`) | Its fee is stated only for a different customer (Round 9) |
| OrbitRemit, labelled scenario | "New customer, first transfer, paid by bank transfer or PayID", fee 0 | 1,499.88 | 0 (first transfer only) | **1.31%** (1.3079) | A once-only promotional price, not OrbitRemit's usual price |

Also computed in the same run: ANZ AUD→TOP **3.40%** (3.3961) at every amount, against NRBT
1.601281 TOP per AUD (11 December, carried 2 days). Wise NZD→TOP **8.15%** (8.1473), against
NRBT 1.334757 TOP per NZD (11 December, carried 2 days).

**This is one run, on a weekend, with a two-day-old benchmark.** It shows the figures close
substantively for ANZ and Wise: every input is archived, and none is assumed. That is not a
ranking. OrbitRemit's usual price cannot be closed at all.

### 3.5 What the first rows exposed on the site

The new rows were the first `client_api` and the first third and fourth automated providers.
Four problems showed up in a local render, all now fixed:

| Page | Problem | Fix |
|---|---|---|
| Latest prices | ANZ's rows were labelled "Read from the public data feed behind the provider's own page". That reads as a live price, which CLAUDE.md §3 forbids. The label was written in an earlier round, before any `client_api` row existed | "Reconstructed from the public rate feed and fee table behind the provider's own page; not a live quote" |
| Latest prices | The collection-status table had one line per connector, so `anz_au`'s second corridor (AUD→TOP) was hidden | One line per connector and corridor |
| Over time | `client_api` rows got the "Read from the provider's own page" label and circle. ANZ and Wise were greyed together as "Automated: other providers", because the chart had only two colour slots | `client_api` has its own label and triangle marker, distinct from `published_tariff`'s square. Two colours added (yellow, magenta), checked with a palette validator for colour-blind separation in light and dark |
| Coverage, Home | "Every provider that delivered the most money on any day [in the 2023 audit] … is one this observatory cannot currently observe." **ANZ (Australia) was one of them** (17 of 85 AUD→TOP audit days), and is now collected | "Almost every …", naming ANZ as the exception and saying it appears only as a reconstructed price |

The Latest prices note now also says that **ANZ's reconstructed figure excludes any fee charged
by the recipient's bank**. The "estimated correspondent fee" covers only an intermediary bank
(maintainer request, 2026-12-14).

---

## 4. Decisions I made

1. **Two Wise connectors, one ANZ connector.** Wise has two pages, so each corridor gets its own
   connector, and staleness is tracked per corridor. ANZ has one feed for both corridors, so
   one connector writes rows for both, and a failure writes one error row per corridor.
   Reversible.
2. **ANZ's `provider_id` is `anz-australia`,** the 2023 audit's identifier, so the audit rows and
   the reconstructed rows sit under one provider. Their methods differ and are flagged:
   `manual_audit` versus `client_api`. Reversible only by superseding rows.
3. **`amount_sent_includes_fee` is null for both providers.** Neither source states it. Wise's
   numbers fit "deducted from the 1,000", and ANZ's converter code adds the fee on top. But
   METHODOLOGY §2.2 forbids back-solving, and ANZ's fee is 0 anyway. Reversible.
4. **Wise's fee currency is recorded as the sending currency, as a labelled reading.** The page
   gives the fee as a bare number. Every Wise row's `status_detail` says so. **Maintainer
   confirmed 2026-12-14:** the table is built as "send 1,000, recipient gets X", so the cost
   does not depend on it. Reversible.
5. **Wise's `dateCollected` is stored as `provider_quote_timestamp`.** It is the time Wise's page
   states for its quote. In this run it matched the fetch time to the second (§6.4).
   Reversible.
6. **ANZ's correspondent fee is applied as ANZ's converter applies it** (deducted from the amount
   received), so a non-zero value would not be silently ignored. It was 0 here. Reversible.
7. **I corrected the Coverage and Home wording** once ANZ's first rows made it false, rather
   than leaving a public statement the data contradicts. Reversible.
8. **The two new Over time colours are the reference palette's slots 4 and 5,** assigned in
   order of each provider's first collection, so a colour stays with its provider. Reversible.

---

## 5. Decisions I did not make

1. **[DECIDED 2026-12-14: no. GitHub Pages has never been enabled, so nothing is served. `site.yml` is not to be run. Publishing waits until collection has been stable for a while and the maintainer has done a page-by-page pass; the maintainer will say when.]** **Deploy the site.** The changes in §3.5 and the BNZ section are on `main`, but the site is
   built and served only when `site.yml` is run by hand (CLAUDE.md §2.3: deployment currently
   switched off). *Options:* (a) run it now; (b) wait for the first scheduled run's rows, so the
   site shows two runs of the new connectors. *Trade-off:* (a) publishes the corrected wording
   sooner; (b) waits a day at most and shows more than one run. **Recommendation: (b),** then
   run it. This report does not know what, if anything, is currently served.
2. **[DECIDED 2026-12-14: (b). I10's ANZ result is provisional until a scheduled run confirms it.]** **Whether the manual and scheduled runs agree for ANZ.** Only the manual run exists (§3.2),
   and both were expected to use the same runner type. *Options:* (a) accept the manual run as
   the test of CLAIMS I10; (b) treat I10's ANZ result as provisional until the first scheduled
   run, and correct it then if they disagree. **Recommendation: (b).** I will check the
   scheduled run when it lands and record any disagreement in I10.
3. **[DECIDED 2026-12-14: (a). No comparison panel for at least a fortnight of scheduled runs.]** **Showing a cross-provider comparison at A$1,000.** §3.4 has three providers on one
   benchmark, but the site shows rows, not a comparison. *Options:* (a) leave it as is; (b) add
   a per-corridor "at 1,000" panel with no ranking language. *Trade-off:* (b) is what readers
   want. But after one run, with a carried-forward benchmark, ANZ's figure excluding the
   recipient bank's fee, and OrbitRemit's usual price not closable, it would invite exactly
   the comparison CLAUDE.md §6 warns against. **Recommendation: (a)** for at least a fortnight
   of scheduled runs.
4. **[DECIDED 2026-12-14: (a) now; Wise at 200 and 500 is a later triage item.]** **Wise at amounts other than 1,000.** The page's code has an amount parameter that was never
   tried. *Options:* (a) keep 1,000 only; (b) test whether the page serves Wise's own quote at
   200 and 500, in a separate triage round. *Trade-off:* (b) would align Wise with the
   2023 audit's A$200/NZ$200 and with ANZ's amounts. It is a new request pattern, and the
   competitor-data rule would have to be re-proved at each amount. **Recommendation: (a)** now;
   (b) could be a triage item next round.
5. **[DECIDED 2026-12-14: (a).]** **`anz_au` staleness is per connector, not per corridor.** If ANZ stopped serving TOP but kept
   FJD, the run would write a TOP error row, which opens an issue, but the 3-day staleness check
   would never fire, because FJD keeps being observed. *Options:* (a) accept this, since the
   error row already alerts; (b) split `anz_au` into one connector per corridor at the cost of
   two feed fetches per run. **Recommendation: (a).**
6. **[DECIDED 2026-12-14: (a); revisit if ANZ's fee becomes non-zero.]** **Recording ANZ's fee as "added on top" (`amount_sent_includes_fee = false`).** ANZ's own
   converter code states it (total payable = amount + fee). That is arguably the source saying
   so, not back-solving. *Options:* (a) leave it null; (b) set it to false, citing the code.
   *Trade-off:* it changes no figure while the fee is 0, and the code is a script, not a
   published statement. **Recommendation: (a)** until the fee is non-zero. Revisit then.

---

## 6. Errors and anomalies

1. **My error: a shifted BNZ row, pushed in d7f7faf and fixed in bc5ede6.** I edited the BNZ
   row of PROVIDERS.md's bank table by splitting on `|` and used column indices one too high.
   The pushed row kept `**1, `published_tariff` — BUILT (connector `bnz`, NZD→TOP)**` in its
   Tier column, put the Tier 3 text under Priority, and overwrote the Round 8 note with the
   date. It surfaced when the same code failed on the Wise row:
   ```
   AssertionError:  **Next round**
   ```
   The fix rebuilt the row from its previous version (a800fc3) with the correct indices. The
   public site would have shown the broken row on its next deployment, and no deployment
   happened in between. One row in that table, ANZ (Australia), contains an escaped `\|` in a
   page title, so a plain split gives it one more cell. That is valid markdown, not a defect;
   the edit allowed for it.
2. **The `client_api` label on the site described a reconstructed price as read from a page**
   (§3.5). It was written before any `client_api` row existed, so nothing had ever displayed it.
3. **A public claim became false when ANZ was collected** (§3.5, Coverage and Home).
4. **Near-miss, caught before pushing: `amount_sent_includes_fee = true` back-solved from
   Wise's arithmetic**, against METHODOLOGY §2.2. Changed to null. The arithmetic check
   remains, as a guard on reading the right fields only.
5. **Wise's `dateCollected` equals the fetch time** (10:13:25 and 10:13:26 UTC, both matching
   `collected_at` to the second). It looks like the time the page was rendered, not an
   independent quote time. Stored as Wise's stated time (§4.5); flagged in §9.
6. **Binary floating-point in stored values:** `773.4499999999999` and `1546.8999999999999`
   (ANZ AUD→TOP, 500 × 1.5469 and 1,000 × 1.5469). These are faithful IEEE products, displayed
   rounded on the site. BNZ's rows had the same property. No figure is affected beyond the
   twelfth decimal place.
7. **No local `node`:** the dataviz palette validator was run in the browser instead. Both
   modes passed. In light mode four colours are below 3:1 contrast against the background,
   and the validator requires visible labels or a table view as relief. Over time already has
   a table view.

---

## 7. Repository changes

This round, from fd605a7's parent onward (BNZ, freshness and RBF work earlier in the session are
listed in §2 items 1–2 with their commits).

| File | Why |
|---|---|
| `collect/wise/__init__.py`, `corridor.py`, `aud_fjd.py`, `nzd_top.py` | Wise connectors (new) |
| `collect/anz_au/__init__.py`, `connector.py` | ANZ (Australia) connector (new) |
| `collect/run.py` | Registry entries for `wise.aud_fjd`, `wise.nzd_top`, `anz_au` |
| `tests/test_wise.py`, `tests/fixtures/wise/*.html` (4 pages, 10 and 13 Dec) | Golden tests, including the competitor-data test |
| `tests/test_anz_au.py`, `tests/fixtures/anz-au/` (2 feeds, 1 fee config) | Golden tests |
| `PROVIDERS.md` | Wise and ANZ rows marked built, with their conditions; the BNZ row fixed (bc5ede6); "Banks from a cloud collector" updated with ANZ's result |
| `CLAIMS.md` | I10 updated; I11 and I12 new (§8) |
| `site/latest.qmd` | `client_api` label says reconstructed; status table per corridor; ANZ recipient-bank fee note |
| `site/over-time.qmd` | `client_api` label and marker; two colour slots |
| `site/coverage.qmd`, `site/index.qmd` | "Every cheapest provider" claim corrected; ANZ status in the audit table; cloud-collector section updated |
| `scratch/round-10/` | Plan; evidence fetcher and fetched pages; GitHub run list (headers, sha256); cost outputs; this report's §5 as a separate file |
| `reports/10-providers.md` | This report |

No file under `archive/`, `store/` or `release/` was edited by hand. The rows and artefacts of
run 49096948294 were written by the collector in GitHub Actions. No schema, METHODOLOGY or
workflow change.

---

## 8. Claims register delta

| Claim | Change | Evidence |
|---|---|---|
| I10 | **Updated:** ANZ (Australia) was reachable from GitHub Actions (manual run 49096948294). One bank fails from the cloud host and one works. The surfaces differ (BNZ a page, ANZ a feed), so the generalisation stays NOT ESTABLISHED, with ANZ as a counter-example | Store rows of `run-20261213T101317Z-5ab9cf3c`; `scratch/round-10/github-api/` |
| I11 | **New, VERIFIED:** the structure of Wise's converter pages: one `alias: "wise"` quote at 1,000, arithmetic consistent, no pay-in method, deduction and fee currency not stated, other firms' quotes present | `scratch/round-08/triage/wise/`, `scratch/round-10/triage/wise/` |
| I12 | **New, VERIFIED:** ANZ's feed and fee config, the converter's arithmetic (orientation, fee on top, correspondent fee deducted), fees of 0, and fx.js's 2016 date | `scratch/round-08/triage/anzau/` (including main.js), `scratch/round-10/triage/anzau/` |

---

## 9. Confidence flags

- **One run.** Every result for the new connectors comes from one manually triggered run. The
  first scheduled run had not fired when this was written. It is expected to use the same kind of
  GitHub-hosted runner, but that is not confirmed.
- **ANZ's figure excludes the recipient bank's fee.** ANZ publishes no such fee, and neither
  does anyone else for these corridors that this project has found. The true amount received
  may be lower.
- **ANZ's correspondent fee is ANZ's "estimate",** by its own label.
- **ANZ's orientation and fee treatment are read from its converter's code,** not from a sentence
  on a page. The code is ANZ's own and archived, but a code change could alter them without
  any visible text changing. The connector would not notice unless a value became implausible.
- **Wise's fee currency is a reading,** not a label (§4.4). The cost does not depend on it.
- **Wise's quote time** appears to be the page-render time (§6.5).
- **Wise's pay-in method is unknown.** Wise's price may differ by how the sender pays.
- **The benchmark in §3.4 was two days old** (weekend carry-forward), as flagged on every row.
  A same-day benchmark could move every cost in §3.4 by a similar amount. Round 9 measured
  0.64–0.85 percentage points between consecutive NRBT days.

---

## 10. Recommended next round

1. **Samoa: ANZ (Australia) AUD→WST, together with a Central Bank of Samoa benchmark connector.**
   The maintainer's first recommendation (2026-12-14): Samoa was among the most-used corridors on
   Send Money Pacific, so it should not drift. CLAIMS B13 (VERIFIED) gives NZ→Samoa 13% and
   AU→Samoa 11% of Send Money Pacific comparisons, August 2021 to May 2023, second and third
   after AU→Fiji. *Corrected 2026-12-14: the first version of this report called this an
   unchecked statement by the maintainer. It was already verified in CLAIMS B13.* ANZ's feed already carries WST (`ttsel` 1.7194 in the feed
   fetched on 13 December, effective 10 December 19:30 UTC), and fx.js lists Samoa with a correspondent fee of 0 for WST. The new work
   is the benchmark: triage the Central Bank of Samoa's public pages under the same rules as
   NRBT and RBF, then build both together, so no WST row is collected without a benchmark.
2. **Confirm the new connectors on scheduled runs.** Check the first three scheduled runs for
   `wise.*` and `anz_au`, settle §5.2, and record any disagreement with the manual run in I10.
3. **Not deploying the site:** Pages has never been enabled, and publishing waits for the maintainer (§5.1).
4. **Triage only:** whether Wise's page serves its own quote at 200 and 500 (§5.4).

**Deliberately left undone:** AUD→WST; Wise amounts other than 1,000; ANZ's "sent in AUD"
option; any cross-provider ranking; closing issues #1–#3 (the maintainer is doing this).
