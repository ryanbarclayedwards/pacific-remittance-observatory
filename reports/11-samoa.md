# Round 11: Samoa (WST): the Central Bank of Samoa benchmark and three providers

**Date:** 2026-12-14 to 2026-12-16 (UTC).
**Scope:** add Samoa as a third destination. First the Central Bank of Samoa (CBS) benchmark,
then, only after it was observed from GitHub Actions, the providers already built that serve
Samoa: ANZ (Australia) AUD→WST, OrbitRemit AUD→WST and NZD→WST, and Wise AUD→WST and NZD→WST.
**Also in this report:** the scheduled-versus-manual check of Round 10's connectors (CLAIMS
I10), and a finding about an existing connector: Wise serves its US-locale page for NZ URLs.
**Explicitly out of scope:**
- importing CBS's history (deferred by the maintainer);
- any Samoa provider not already built (Samoa Money Transfer, IMEX, Rocket Remit, Pacific Ezy,
  Remitly, WorldRemit);
- Wise at amounts other than 1,000;
- a cross-provider comparison panel on the site;
- deploying the site: GitHub Pages has never been enabled, and publishing waits for the
  maintainer.

The governing rule, set by the maintainer on 2026-12-13: **no WST row is collected without a
benchmark.** No Samoa provider was registered until the CBS connector had produced `observed`
rows from GitHub Actions.

All work was pushed to `main` under CLAUDE.md §4's standing rule: the full test suite and
`python -m normalise.validate --strict` pass; no new top-level folder or file type; no change
to workflows, licence, citation or schema version. Every push below met all four conditions.

---

## 2. What I did

1. **2026-12-14: plan.** `scratch/round-11/plan.md`, approved the same day with three answers:
   - no METHODOLOGY bump unless CBS publishes a different kind of rate, and specifically if it
     publishes only buy and sell, a midpoint of our own would need one;
   - fetch the CBS page on two business days to settle how its history file is named;
   - cover both AUD→WST and NZD→WST, treating NZD→WST (the larger corridor) as a priority.
2. **2026-12-14 about 03:45–03:55 UTC: triage.** One honest, robots-checked GET each of:
   - CBS's daily page and the history file it links;
   - OrbitRemit's AUD→WST and NZD→WST converter pages and its Samoa page;
   - Wise's AUD→WST and NZD→WST converter pages.

   All returned HTTP 200 with no challenge. Report: `scratch/round-11/triage/report.md`.
3. **The maintainer's triage answers (2026-12-14):**
   - CBS's history import goes to a later round;
   - OrbitRemit's Samoa fee is recorded verbatim and never applied, and the first-transfer
     scenario applies;
   - Wise's US-locale redirect is recorded and disclosed in rows.

   The maintainer also corrected my reasoning on the OrbitRemit fee (§6.3).
4. **2026-12-14: Wise locale disclosure built** (a35881e). It was held until the first scheduled
   run of Round 10's code had landed, so that run would compare like with like.
5. **2026-12-15 00:30 UTC: second CBS fetch.** The history file's name had changed (§3.1).
6. **2026-12-15 about 08:05 UTC: status check.** The 14 December scheduled run (49244574770,
   08:29 UTC) had fired and agreed with the maintainer's manual run of 13 December. **My
   background watcher had failed to notice it** (§6.1). I pushed the held commits and the I10
   confirmation (00270ca), then built and pushed `benchmarks.cbs` (08211cb).
7. **2026-12-15 14:33 UTC: the scheduled run fired late** (49564323457). CBS was observed from
   GitHub Actions. The watcher had stopped at its 12:00 UTC cutoff (§6.2).
8. **2026-12-16 about 02:15–02:45 UTC: providers built**, one push each:
   - ANZ AUD→WST (27697f5);
   - OrbitRemit WST (df472b4);
   - Wise WST (31651f8);
   - the site's Samoa option, checked in a local render only (c6e0d9c).
9. **2026-12-16: first run of the Samoa providers checked**, costs computed, and this report written.
   Scheduled run 49757812625 (2026-12-16 08:53 UTC) collected every Samoa connector as `observed`.

---

## 3. Findings

### 3.1 Central Bank of Samoa: the benchmark

| Item | Finding |
|---|---|
| Page | `https://www.cbs.gov.ws/daily-exchange-rates`. Server-rendered HTML table, no script needed. HTTP 200 on 14 and 15 Dec |
| robots.txt | HTTP 404 on both days, so no restriction |
| The page's own words | "Please note that these are indicative rates only but not for market use. Kindly refer to the commercial banks for market exchange rates." and "Units of Foreign Currency per ST1.00:" |
| What is published | **One figure per currency**, in a column headed "SAT". The page also prints "SAT/USD: Sell - 0.34211 Buy - 0.35911"; their midpoint, 0.35061, equals the table's USD figure. So CBS's figure appears to be its own mid, **but the page never calls it that** |
| 14 Dec | "Last updated 14 Dec 2026": AUD 0.53716, NZD 0.65144 per tālā. CMS update time 2026-12-13T22:53:29Z (11:53 on 14 Dec in Samoa) |
| 15 Dec | "Last updated 15 Dec 2026": AUD 0.54066, NZD 0.65252. CMS update time 2026-12-14T19:53:32Z (08:53 on 15 Dec in Samoa) |
| History file | Linked as `Historical-Daily-Rates141226.xlsx` on 14 Dec and **`Historical-Daily-Rates151226-1.xlsx`** on 15 Dec. It is renamed with every publication (DDMMYY, plus a suffix no pattern predicts), so it must be read from the page's link, never built |
| History content | One sheet per year, **daily 2008-01-03 to 2026-12-14, 4,731 dates**, AUD and NZD always numeric. Its last row equalled the 14 Dec page exactly. Values are continuous across the two points where its header labels flip orientation, so every sheet is foreign currency per tālā |
| History defects (CBS's own) | Sheets "2010" and "2011" are swapped. 2015-06-30 appears in three sheets with the same values. **2026-01-12 appears twice with different values** (AUD 0.5378 / NZD 0.6271, and AUD 0.52087 / NZD 0.6132). An import would have to exclude both, not choose one |
| METHODOLOGY bump? | **No.** CBS publishes one figure per currency, like the Reserve Bank of Fiji, so no midpoint is computed by us. The maintainer's condition for a bump (buy and sell only) does not arise |

**The connector** (`benchmarks.cbs`, collection method `published_tariff`):
- It reads the HTML table and inverts CBS's figure to WST per AUD and WST per NZD, exactly as
  RBF's figure is handled.
- It stores CBS's figure as published, labelled "indicative", and never describes it as a mid.
- **It refuses to parse if the heading "Units of Foreign Currency per ST1.00" disappears.** An
  unannounced change of orientation would otherwise invert silently.
- The rate's date is the "Last updated" date, in the project's date-only convention (midnight
  UTC). That date matched the history file's row date on both triage days.
- `source_last_updated` is CBS's own CMS update time.
- The reference cost maps WST to CBS, with CBS's time zone Pacific/Apia.

**First observed from GitHub Actions** in scheduled run 49564323457 (2026-12-15):

| Origin | WST per unit (stored) | CBS figure (per WST) | Rate date | CBS update time (UTC) |
|---|---|---|---|---|
| AUD | 1.849591 | 0.54066 | 2026-12-15 | 2026-12-14T19:53:32Z |
| NZD | 1.532520 | 0.65252 | 2026-12-15 | 2026-12-14T19:53:32Z |

The archived page has the same sha256 (`d36549da1bdf…`) as the page fetched in triage at 00:30
UTC that day.

### 3.2 The Samoa providers: what triage found

| Provider | Corridor | Source | Finding (2026-12-14) |
|---|---|---|---|
| ANZ (Australia) | AUD→WST | ANZ's public rate feed and converter config, already archived every run | WST `ttsel` 1.7194 (feed effective 10 Dec). Transfer fee A$0 and correspondent fee 0 for samoa/WST |
| OrbitRemit | **NZD→WST** | `orbitremit.com/currency-converter/nzd-to-wst` | Same table as the other corridors. NZ$500 → 767.63, NZ$1,000 → 1,510.74. New-customer promotion, $500 cap |
| OrbitRemit | AUD→WST | `…/aud-to-wst` | A$500 → 930.47, A$1,000 → 1,831.22. Same promotion |
| OrbitRemit | Samoa fee | `orbitremit.com/samoa` | "Sending WST from Australia or New Zealand with OrbitRemit costs just $2 per transaction, and transfers over $10,000 are fee-free." Same shape as Tonga's "$4" and Fiji's "$1" (CLAIMS I5) |
| Wise | **NZD→WST** | `wise.com/nz/currency-converter/nzd-to-wst-rate`, **served from `wise.com/us/…`** | One `alias: "wise"` quote at 1,000: rate 1.52837, fee 58.35, received 1,439.19 |
| Wise | AUD→WST | `wise.com/au/currency-converter/aud-to-wst-rate` | Rate 1.85223, fee 56.13, received 1,748.26 |

**NZD→WST, the larger corridor** (CLAIMS B13: NZ→Samoa 13% of Send Money Pacific comparisons,
AU→Samoa 11%, August 2021 to May 2023): two observable built providers serve it, OrbitRemit
and Wise. **No bank can be observed for it.** BNZ is Tier 3 (unreachable from GitHub Actions),
ANZ (New Zealand) is blocked, and ANZ (Australia) sends only from Australia.

**Wise's US-locale redirect** applies to every NZ converter URL checked, **including
`wise.nzd_top`, built in Round 10**. Its triage metadata had recorded the redirect, but nobody
noticed it until this round. The page is still an NZD-source comparison against New Zealand
competitors. Whether an NZ-locale page would quote differently is not established. Since
`wise.nzd_top` 0.1.1, every affected row's `status_detail` states the served page's canonical
URL (§4.3).

### 3.3 Collect runs since report 10

| GitHub run | Event | Fired (UTC) | Head | Result | What it shows |
|---|---|---|---|---|---|
| 49096948294 | workflow_dispatch (maintainer) | 2026-12-13 10:12 | fd605a7 | success | Round 10 connectors' first run |
| 49244574770 | schedule | 2026-12-14 08:29 | bcd5a15 | success | **Agrees with the manual run**: every connector observed, including all 6 `anz_au` rows. I10's ANZ result is confirmed, no longer provisional |
| 49564323457 | schedule | **2026-12-15 14:33 (late)** | c96a536 | success | **`benchmarks.cbs` observed** (2 rows); every connector observed |
| 49757812625 | schedule | 2026-12-16 08:53 | fd3810d | success | **First run of the Samoa providers: every connector observed**, 0 error rows |

Scheduled runs before 15 December fired between 07:52 and 10:00 UTC. The 15 December run
fired about 4½ hours later than that. No daily slot has been missed.

### 3.4 The Samoa providers' first rows

Scheduled run 49757812625, `collection_run_id` `run-20261216T085345Z-b39ad3e3`. Every row is
`observed`. Full listing: `scratch/round-11/samoa-rows-run-20261216T085345Z.txt`.

| Connector | Corridor | Sent | Received | Fee | Rate | Time fields |
|---|---|---|---|---|---|---|
| benchmarks.cbs | AUD | 1 | 1.844712 WST | — | CBS 0.54209 per WST (inverted) | rate date 2026-12-16; CBS update 2026-12-15T20:11:33Z |
| benchmarks.cbs | NZD | 1 | 1.535815 WST | — | CBS 0.65112 per WST (inverted) | same |
| anz_au | AUD→WST | 200 / 500 / 1,000 | 341.86 / 854.65 / 1,709.30 | A$0 | `ttsel` 1.7093 | feed effective 2026-12-15T19:30:15Z |
| orbitremit.aud_wst | AUD→WST | 5 … 5,000 (8 amounts) | 500 → 914.48; 1,000 → 1,799.76 | null | 1.82896 at 500, 1.79976 at 1,000 | fee statement "$2 per transaction" recorded, not applied |
| orbitremit.nzd_wst | NZD→WST | 5 … 5,000 (8 amounts) | 500 → 761.98; 1,000 → 1,499.62 | null | 1.52396 at 500, 1.49962 at 1,000 | same |
| wise.aud_wst | AUD→WST | 1,000 | 1,728.01 | 52.14 (AUD, a reading) | 1.82306 | Wise's `dateCollected` 2026-12-16T08:53:57Z |
| wise.nzd_wst | NZD→WST | 1,000 | 1,436.96 | 54.28 (NZD, a reading) | 1.51943 | same; status_detail states the US-locale canonical URL |

CBS figures per WST: 0.54209 and 0.65112 (1/1.844712 and 1/1.535815), as the stored rows' own
`status_detail` records. Same-day CBS rows exist for both origins, so every Samoa cost in §3.5
uses a same-day benchmark.

### 3.5 Latest cost per provider, corridor and amount: one day's figures, not a ranking

**One day's figures, not a ranking.** Run `run-20261216T085345Z-b39ad3e3` (scheduled,
2026-12-16 08:53 UTC). It covers every observed provider row at 500 and 1,000 units, in the
sending currency. Rows are ordered by destination, origin and provider, never by cost.

Cost uses the reference implementation (`normalise.reference.cost`, matching by time,
carry-forward on): (sent × benchmark − received) / (sent × benchmark). "Not computed
(`fee_unknown`)" means the source states no fee for this customer, so a cost could understate
the truth (CLAIMS I5, I6). The scenario column is OrbitRemit's labelled "new customer, first
transfer, paid by bank transfer or PayID" price (`normalise.reference.scenarios`). It is a
once-only price, not what a returning customer pays. Generated by `scratch/round-11/cost_table.py`;
output in `scratch/round-11/cost-run-20261216T085345Z-b39ad3e3.md`.

| Destination | From | Provider | How the price was obtained | Sent | Received | Fee | Cost | Scenario cost (labelled) | Benchmark (its date, age) |
|---|---|---|---|---|---|---|---|---|---|
| Fiji (FJD) | AUD | ANZ | reconstructed from public rate feed and fees | 500 | 730.20 | 0 | 3.16% | — | RBF 2026-12-16, same day |
| Fiji (FJD) | AUD | ANZ | reconstructed from public rate feed and fees | 1,000 | 1,460.40 | 0 | 3.16% | — | RBF 2026-12-16, same day |
| Fiji (FJD) | AUD | OrbitRemit | quote from the provider's page | 500 | 749.24 | not stated | not computed (`fee_unknown`) | 0.64% (new customer, first transfer, fee 0; promotional) | RBF 2026-12-16, same day |
| Fiji (FJD) | AUD | OrbitRemit | quote from the provider's page | 1,000 | 1,482.02 | not stated | not computed (`fee_unknown`) | 1.73% (new customer, first transfer, fee 0; blended promotional and standard) | RBF 2026-12-16, same day |
| Fiji (FJD) | AUD | Wise | quote from the provider's page | 1,000 | 1,425.44 | 45.92 | 5.48% | — | RBF 2026-12-16, same day |
| Tonga (TOP) | AUD | ANZ | reconstructed from public rate feed and fees | 500 | 783.15 | 0 | 1.48% | — | NRBT 2026-12-16, same day |
| Tonga (TOP) | AUD | ANZ | reconstructed from public rate feed and fees | 1,000 | 1,566.30 | 0 | 1.48% | — | NRBT 2026-12-16, same day |
| Tonga (TOP) | AUD | OrbitRemit | quote from the provider's page | 500 | 768.92 | not stated | not computed (`fee_unknown`) | 3.27% (new customer, first transfer, fee 0; promotional) | NRBT 2026-12-16, same day |
| Tonga (TOP) | AUD | OrbitRemit | quote from the provider's page | 1,000 | 1,501.23 | not stated | not computed (`fee_unknown`) | 5.57% (new customer, first transfer, fee 0; blended promotional and standard) | NRBT 2026-12-16, same day |
| Tonga (TOP) | NZD | OrbitRemit | quote from the provider's page | 500 | 640.61 | not stated | not computed (`fee_unknown`) | 4.23% (new customer, first transfer, fee 0; promotional) | NRBT 2026-12-16, same day |
| Tonga (TOP) | NZD | OrbitRemit | quote from the provider's page | 1,000 | 1,250.70 | not stated | not computed (`fee_unknown`) | 6.51% (new customer, first transfer, fee 0; blended promotional and standard) | NRBT 2026-12-16, same day |
| Tonga (TOP) | NZD | Wise | quote from the provider's page | 1,000 | 1,216.40 | 67.36 | 9.07% | — | NRBT 2026-12-16, same day |
| Samoa (WST) | AUD | ANZ | reconstructed from public rate feed and fees | 500 | 854.65 | 0 | 7.34% | — | CBS 2026-12-16, same day |
| Samoa (WST) | AUD | ANZ | reconstructed from public rate feed and fees | 1,000 | 1,709.30 | 0 | 7.34% | — | CBS 2026-12-16, same day |
| Samoa (WST) | AUD | OrbitRemit | quote from the provider's page | 500 | 914.48 | not stated | not computed (`fee_unknown`) | 0.85% (new customer, first transfer, fee 0; promotional) | CBS 2026-12-16, same day |
| Samoa (WST) | AUD | OrbitRemit | quote from the provider's page | 1,000 | 1,799.76 | not stated | not computed (`fee_unknown`) | 2.44% (new customer, first transfer, fee 0; blended promotional and standard) | CBS 2026-12-16, same day |
| Samoa (WST) | AUD | Wise | quote from the provider's page | 1,000 | 1,728.01 | 52.14 | 6.33% | — | CBS 2026-12-16, same day |
| Samoa (WST) | NZD | OrbitRemit | quote from the provider's page | 500 | 761.98 | not stated | not computed (`fee_unknown`) | 0.77% (new customer, first transfer, fee 0; promotional) | CBS 2026-12-16, same day |
| Samoa (WST) | NZD | OrbitRemit | quote from the provider's page | 1,000 | 1,499.62 | not stated | not computed (`fee_unknown`) | 2.36% (new customer, first transfer, fee 0; blended promotional and standard) | CBS 2026-12-16, same day |
| Samoa (WST) | NZD | Wise | quote from the provider's page | 1,000 | 1,436.96 | 54.28 | 6.44% | — | CBS 2026-12-16, same day |

**Read with these, which apply to the whole table:**
- **Prices are obtained in different ways.** ANZ is reconstructed from its rate feed and fee
  table, never a live quote, and excludes any fee the recipient's bank charges. Wise and
  OrbitRemit are quotes from their own pages.
- **Wise is collected at 1,000 only**, and its NZD pages come from Wise's US locale. Its fee's
  currency is a reading.
- **Each benchmark is a different central bank's "indicative" rate.** So a cost for Samoa and a
  cost for Fiji or Tonga are measured against different kinds of reference, and are not
  strictly comparable across destinations.
- **One day.** Round 10's two days already moved ANZ AUD→TOP from 3.40% to 1.42% (§6.6), and a
  day's change in a benchmark alone can move a cost by up to 0.85 percentage points (Round 9).
- **ANZ's Samoa figure (7.34%) is far above its Fiji (3.16%) and Tonga (1.48%) figures on the
  same day.** It follows from ANZ's own WST `ttsel` (1.7093) against CBS (1.844712). Recorded,
  not explained.

### 3.6 Site (local render only; not deployed)

- **Samoa added:** it is offered wherever destinations come from the data. The CBS benchmark
  note says the history from 2008 is not yet imported, so the series starts when collection
  began. "CBS" is added to Over time's benchmark labels. OrbitRemit's stated fee list now
  includes "$2 to Samoa".
- **A display error, fixed:** Latest's "Date the bank says it applies" read
  `source_last_updated` first. For CBS that holds the CMS update time in UTC, which falls on the
  previous UTC day, so the 15 December rate showed as **2026-12-14**. The column now reads
  `provider_quote_timestamp` first (RBF and CBS keep the stated date there) and falls back to
  `source_last_updated` (where NRBT keeps it). After the fix, all six benchmark rows showed
  their stated date, 2026-12-15.
- Every page rendered with no OJS errors, including Over time with Samoa selected.

---

## 4. Decisions I made

1. **CBS's figure is stored as published and never called a mid.** The USD midpoint relation
   suggests it is one, but the page does not say so, and CLAUDE.md §1.7 requires a source for
   any such statement. Reversible by relabelling text.
2. **The CBS rate date is the "Last updated" date.** The page states no other date. It matched
   the history file's row on both triage days. Reversible only by superseding rows.
3. **Wise's locale is disclosed from the served page's canonical link, not the redirect
   target.** The collector does not record redirect targets. The canonical link is in the
   archived artefact, so the fact traces to evidence (CLAUDE.md §1.2). The maintainer agreed,
   and recording final URLs for every connector is planned (§10.1). Reversible.
4. **The CBS connector requires its orientation heading** and fails rather than invert blind.
   Reversible.
5. **The CBS connector checks every origin currency before building any row**, so a missing
   NZD cannot leave a lone AUD row. Reversible.
6. **New OrbitRemit and Wise WST connectors are thin wrappers on the existing shared code**, not
   generalised connectors, as for Fiji and Tonga. Reversible.
7. **An existing test changed:** `tests/test_reference_cost.py` used WST as its example of a
   destination with no benchmark. That case now uses VUV. The test's intent is unchanged.
8. **Latest's benchmark date column now prefers `provider_quote_timestamp`** (§3.6). Reversible.

---

## 5. Decisions I did not make

1. **[DECIDED 2026-12-16: fail, not skip. Done in 42ebbd0: any import failure of a registered connector fails the suite, mutation-checked.]** **The registry test skips a connector whose module cannot be imported.**
   `tests/test_run.py::test_registry_metadata_matches_connector_constants` does
   `except ImportError: pytest.skip(...)`. In this round a registered connector with no module
   reported `13 passed, 2 skipped` rather than failing (§6.4). In CI, a registry entry pointing
   at a missing or broken module would pass, and fail only at collection time.
   - *Options:* (a) make it fail for every entry in `CONNECTORS`; (b) fail only on
     `ModuleNotFoundError` for the connector's own module, and keep skipping other import
     errors (perhaps why it was written, e.g. an optional dependency); (c) leave it.
   - *Trade-off:* (a) is strictest, but may break if some connector really is optional
     somewhere. I have not found one.
   - **Recommendation: (a)**, as its own tests-only push.
2. **[DECIDED 2026-12-16: (a) accept late runs; record each run's fire time in the run table going forward.]** **Scheduled runs can be hours late.** The 15 December run fired at 14:33 UTC; earlier runs
   fired 07:52–10:00. GitHub delays scheduled workflows under load.
   - *Options:* (a) accept it, since the health gate's 3-day staleness check is unaffected;
     (b) move the cron earlier, which changes `.github/workflows/collect.yml` and needs your
     approval; (c) add a second daily schedule as a fallback, which doubles requests to every
     source.
   - *Trade-off:* a later run also changes which benchmark day a quote is matched with. That is
     handled and flagged, but it adds day-to-day noise.
   - **Recommendation: (a)**, recording the fire time of each run; revisit if a run is ever
     more than a day late.
3. **[DECIDED 2026-12-16: (a) draft the three-destination wording pass as one site push, diff to the maintainer first.]** **Site wording still written for Tonga.** Some text predates Fiji and Samoa. For example,
   Coverage says "The prices shown here are **not** the cheapest way to send money to Tonga".
   - *Options:* (a) I draft a wording pass for three destinations, as one site push, before
     your page-by-page review; (b) leave it all to your review.
   - *Trade-off:* (a) gives you less to fix; (b) keeps all public wording yours.
   - **Recommendation: (a)**, with the diff shown to you first.
4. **[DECIDED 2026-12-16: (a) state it on Coverage, in the same pass as item 3.]** **Recording on Coverage that no bank can be observed for NZ→Samoa.** NZ→Samoa is the
   second-largest corridor in CLAIMS B13 (13%). Only OrbitRemit and Wise are observed for it;
   BNZ is unreachable from the cloud and ANZ (New Zealand) is blocked.
   - *Options:* (a) state it on Coverage; (b) leave it to the provider register.
   - **Recommendation: (a)**, in the same wording pass as item 3. It is the kind of gap the
     project treats as a finding.
5. **[DECIDED 2026-12-16: (b) now, wider than ANZ: test the three benchmarks for consistency through each bank's USD rate, from archived files only; analysis only, no cost definition changed. Done: `scratch/round-12/benchmark-consistency.md`, CLAIMS I14.]** **ANZ's Samoa figure.** On 16 December ANZ's reconstructed AUD→WST cost was 7.34%, against
   3.16% to Fiji and 1.48% to Tonga (§3.5), from ANZ's own published rate.
   - *Options:* (a) record and watch; (b) check whether ANZ's WST rate and CBS's figure are the
     same kind of rate (`ttsel` is ANZ's "Transfer money overseas" rate; CBS's is an indicative
     figure that may be a mid). That would be triage only, using archived files.
   - **Recommendation: (a)** for a fortnight, then (b) if it persists. It may simply be ANZ's
     price.
6. **[DECIDED 2026-12-16: keep the fortnight, counting Samoa from 16 December. When a panel is built, its headline is amount received for the same amount within one destination, which needs no benchmark; cost is secondary and labelled with its benchmark.]** **When to show any cross-destination cost table on the site.** §3.5 is one day, in a report.
   Report 10 §5.3 decided no comparison panel for at least a fortnight of scheduled runs.
   - *Options:* keep that decision as it stands for Samoa, which starts its fortnight on
     16 December; or reconsider when Fiji's and Tonga's fortnight ends.
   - **Recommendation:** keep it, and count Samoa's fortnight from 16 December.

---

## 6. Errors and anomalies

1. **My error: a watcher that could not work.** The background watcher started on 14 December
   to catch the first scheduled run used the system Python 3.8, and every poll failed:
   ```
   poll failed: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1108)>
   ```
   That happened 30 times, on stderr only, so it waited silently and never reported the
   14 December run. A manual check found the run on 15 December. Since then, watchers use the
   project's Python, are tested with one poll before being left running, and end with a
   message on success, on 3 failed polls in a row, or at a cutoff.
2. **The cutoff was too early.** The next watcher stopped at 12:00 UTC on 15 December with:
   ```
   NO RUN WITH CBS COMPLETED BY 12:00 UTC 15 DEC
   ```
   The scheduled run then fired at 14:33 UTC. The cutoff assumed the run's usual window, and
   the run was late, not missed. Today's watcher waits until 18:00 UTC.
3. **My reasoning error, corrected by the maintainer.** The triage report first called
   OrbitRemit's Samoa fee statement "a different shape" from Tonga's and Fiji's. It is the same
   shape. The main reason not to apply it is CLAIMS I6, not the unstated currency: the converter
   shows new-customer rates, and the per-transaction fee is what returning customers pay, so
   pairing them prices nothing anyone pays.
4. **My scripting error, caught before any commit.** A shell loop meant to write
   `collect/orbitremit/aud_wst.py` and `nzd_wst.py` wrote files named `aud AUS AUD_wst.py` and
   `nzd NZL NZD_wst.py`, because zsh does not split words as bash does. The test import failed:
   ```
   ImportError: cannot import name 'aud_wst' from 'collect.orbitremit'
   ```
   The files were deleted and regenerated; nothing wrong was committed. The registry test had
   skipped the missing modules rather than failing (`13 passed, 2 skipped`). That is a
   pre-existing property of `tests/test_run.py`, raised in §5.1.
5. **Two test failures while building CBS, both fixed before pushing:**
   ```
   KeyError: 'cbs'                      (collect/benchmark_lookup.py: PUBLISHER_TZ had no entry)
   ValueError: '/nonexistent' is not in the subpath of '/Users/…'
   ```
   The second came from building the AUD row before checking that NZD was present (§4.5).
6. **ANZ's AUD→TOP cost fell from 3.40% to 1.42% in two days.** ANZ's own feed moved TOP
   `ttsel` from 1.5471 (effective 2026-12-13 19:30:14 UTC) to 1.5695 (effective 2026-12-14
   19:30:15 UTC), +1.4%. Over the same days NRBT's AUD rate fell from 1.6013 to 1.5921, and
   ANZ's FJD rate fell (1.4694 to 1.4589). Read directly from the archived feeds; not explained.
7. **Wise's fee moves more than its rate between days:** AUD→FJD 53.21, 47.50, 47.12 and
   NZD→TOP 57.97, 60.88, 64.22 over 13–15 December. Not explained; Wise's page does not say
   what its fee depends on.
8. **CBS's history file has three defects** (§3.1). They are CBS's, recorded, not corrected.

---

## 7. Repository changes

| File | Why |
|---|---|
| `collect/benchmarks/cbs/__init__.py`, `connector.py` | CBS benchmark connector (new) |
| `collect/benchmark_lookup.py` | Publisher time zone for CBS (Pacific/Apia) |
| `normalise/reference/cost.py` | WST → CBS |
| `collect/anz_au/connector.py` | WST added to `CORRIDORS`; version 0.2.0 |
| `collect/orbitremit/aud_wst.py`, `nzd_wst.py` | OrbitRemit WST connectors (new) |
| `collect/orbitremit/fee_statement.py` | Samoa's country page in `COUNTRY_PAGES` |
| `collect/wise/aud_wst.py`, `nzd_wst.py` | Wise WST connectors (new) |
| `collect/wise/corridor.py`, `collect/wise/nzd_top.py` | Served-locale disclosure; `wise.nzd_top` 0.1.1 |
| `collect/run.py` | Registry: `benchmarks.cbs`, `orbitremit.{aud,nzd}_wst`, `wise.{aud,nzd}_wst`; version bumps |
| `tests/test_cbs.py`, `tests/fixtures/cbs/` (two days' pages) | CBS golden tests, failure paths, WST-only benchmark |
| `tests/test_orbitremit_wst.py`, `tests/fixtures/orbitremit/{aud,nzd}-to-wst-2026-12-14.html`, `country-samoa-2026-12-14.html` | OrbitRemit WST golden tests; fee statement; scenario against CBS only |
| `tests/test_wise.py`, `tests/fixtures/wise/{aud,nzd}-to-wst-2026-12-14.html` | WST pages; locale disclosure |
| `tests/test_anz_au.py` | WST in the ANZ tests |
| `tests/test_reference_cost.py` | No-benchmark example moved from WST to VUV |
| `site/common.js`, `site/over-time.qmd`, `site/latest.qmd` | Samoa note, CBS label, Samoa fee; benchmark date column fix |
| `CLAIMS.md` | I10 confirmed; I11 redirect; I13 new |
| `PROVIDERS.md` | CBS row; ANZ, OrbitRemit and Wise rows |
| `scratch/round-11/` | Plan, triage fetcher and evidence, triage report, cost-table script and output, this report's §5 |
| `scratch/round-10/scheduled-vs-manual.md`, `-rows.txt`, `github-api/` (one poll) | The I10 check |
| `scratch/status-20261215.md` | Status file for the maintainer |
| `reports/11-samoa.md` | This report |

Nothing under `archive/`, `store/` or `release/` was edited by hand. No schema, METHODOLOGY or
workflow change.

---

## 8. Claims register delta

| Claim | Change | Evidence |
|---|---|---|
| I10 | **Confirmed:** ANZ (Australia) reachable from GitHub Actions on a scheduled run (49244574770) as on the manual one. No longer provisional | `scratch/round-10/scheduled-vs-manual.md` |
| I11 | **Updated:** Wise serves NZ-locale converter URLs its US-locale page (NZD→TOP and NZD→WST); AU pages are served as requested | Round 8, 10 and 11 triage metadata; fixtures' canonical links |
| I13 | **New, VERIFIED:** CBS's page, wording, orientation, one figure per currency, USD midpoint relation, history file naming and defects, robots 404 | `scratch/round-11/triage/cbs/`, `tests/fixtures/cbs/` |

---

## 9. Confidence flags

- **One day of Samoa provider data.** Every Samoa provider figure comes from one run.
- **CBS's rate date is inferred from "Last updated".** It held on two days against the
  history file, and it is the only date the page gives.
- **CBS's figure is "indicative", and its nature (mid or not) is not stated.**
- **Wise's NZD pages come from Wise's US locale.** An NZ-locale quote could differ; that is
  not established.
- **ANZ's figures exclude any fee the recipient's bank charges** and use ANZ's "estimated"
  correspondent fee, as for Fiji and Tonga.
- **OrbitRemit's usual price cannot be closed for any destination** (`fee_unknown`). Its
  scenario cost is a once-only, first-transfer, new-customer price, labelled as such.
- **Benchmarks in §3.5 may be a day old** under the time-matching rule. Every such figure says
  so, and a one-day difference in the benchmark moved costs by up to 0.85 percentage points in
  Round 9's measurement.
- **Scheduled runs can be hours late.** The 15 December run fired at 14:33 UTC. The 3-day
  staleness alert is unaffected, but a watcher with a fixed cutoff is not (§6.2).

---

## 10. Recommended next round

1. **Record the final URL after redirects in the archive metadata, for every connector, going
   forward only** (maintainer decision 2026-12-14; `scratch/round-11/plan.md` §5). A redirect to
   a different locale can change a price, and today it is invisible unless the page happens to
   state its own canonical URL, as Wise's does. The change belongs in `collect/archive.py`. It
   adds the response's final URL (and the redirect chain, if cheap) to each newly archived
   record. Records already archived are never rewritten (CLAUDE.md §1.3), and nothing may fill
   in the field for them. It needs its own plan, approval and push. Once it lands,
   `wise.*`'s canonical-link disclosure can be checked against the real redirect target.
2. **Import CBS's history**, as a manually run one-off like `collect/backfill_nrbt_historical.py`.
   Take the file from the page's link at the time, exclude and log 2026-01-12's two rows, and
   handle the swapped sheet names by row date.
3. **Triage only: Wise at 200 and 500** (report 10 §5.4).
4. **Quarterly re-checks:** BNZ by 2027-03-13 (Tier 3, cloud-unreachable).

**Deliberately left undone:** the Samoa providers not already built; any comparison panel or
ranking; deployment.
