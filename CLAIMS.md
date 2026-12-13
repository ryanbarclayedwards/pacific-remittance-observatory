# CLAIMS.md — verification register

**v2.** Every factual assertion the project relies on. Nothing enters code, docs or a paper
without appearing here first.

**Status:** `VERIFIED` · `REFUTED` · `UNCONFIRMED` (checked, inconclusive) · `UNCHECKED`

**Provenance.** The originating handover and recon workbook came from a ChatGPT session.
Several confident assertions did not survive checking. Treat every `UNCHECKED` inherited claim
as a hypothesis.

**Framing change in v2.** The project no longer depends on any comparison platform, agreement
or third party. Sections A and B are therefore **background and comparator context**, not
dependencies. They matter for the paper and for validation, not for whether the collector runs.

---

## 0. Blocking items

| # | Item | Why blocking |
|---|---|---|
| E1 | No benchmark FX rate has been chosen. Every cost figure depends on one. | Cannot compute cost. Decide before Session 4. |
| P1 | robots.txt and terms not yet checked for any provider. | **Resolved 2026-09-09** — robots.txt checked for all 33 PROVIDERS.md candidates plus 6 benchmark sources in Round 1; see PROVIDERS.md. |
| C2/C3 | 2023 audit figures not yet verified against the maintainer's own files. | **Resolved 2026-09-10** — C2 VERIFIED, C3 REFUTED, both directly against `audit1.csv`/`audit2.csv`. See section C and `reports/04-historical.md` Task A. |

---

## A. SaverPacific / Saver Global — comparator, not dependency

| # | Claim | Status | Checked |
|---|---|---|---|
| A1 | saverpacific.com live; footer "© SaverPacific 2026" | VERIFIED | 2026-09-09 |
| A2 | Operated by Saver Global Pty Ltd | VERIFIED | 2026-09-09 |
| A3 | WordPress (`wp-content/themes/saverpacific/`) | VERIFIED | 2026-09-09 |
| A4 | 33 transfer operators listed | VERIFIED | 2026-09-09 |
| A5 | Comparison widget at `/compare/` | **REFUTED** — `/compare/` is the provider-profile namespace; widget is on `/send-money-from-australia/` | 2026-09-09 |
| A6 | Recon workbook provider slugs | **REFUTED (partial)** — ≥4 wrong; actual: `ave-paanga-pau`, `klickex-low-priority`, `national-australia-bank`, `wise` | 2026-09-09 |
| A7 | PNG an available destination | **REFUTED for the AU page** — 10 listed, PNG absent | 2026-09-09 |
| A8 | Part of a six-region Saver family | VERIFIED | 2026-09-09 |
| A9 | SaverPacific / Saver Global operates a US-origin page | **REFUTED** — no US-origin page in `saverpacific.com`'s own sitemap (`wp-sitemap-posts-page-1.xml` lists only AU-from, AU-to and NZ-from pages); every plausible URL slug (`send-money-from-usa`, `-united-states`, `-us`) returns 404. Whether a separate Saver Global US domain exists elsewhere is not established — this refutes a `saverpacific.com` US page specifically, not any Saver Global US service anywhere | 2026-09-09 |
| A10 | SaverPacific operates a NZ-origin page | VERIFIED — `saverpacific.com/send-money-from-new-zealand/` live, comparison widget present (same pattern as the AU page), 10 Pacific destinations listed: Cook Islands, Fiji, Kiribati, Niue, Samoa, Solomon Islands, Timor Leste, Tonga, Tuvalu, Vanuatu (PNG absent, as on the AU page) | 2026-09-09 |
| A14 | Run by DMA Global and 360 South Pty Ltd, the operator of the first EMPR iteration | VERIFIED as at 2023 (EMPR review, fn 23) | 2026-09-09 |
| A15 | Uses a mix of real-time and weekly-updated rates | VERIFIED as at 2023 (EMPR review) | 2026-09-09 |
| A16 | At least one Saver regional site partly DFAT-funded via the ILO ASEAN Triangle programme | VERIFIED as at 2023 | 2026-09-09 |

**Use:** external comparator for validation and for the paper's measurement argument. Not a
data source. No collection from it, and no dependency on any agreement with its operator.

## B. Send Money Pacific — historical context

Source for B5–B14: *EMPR Independent Mid-term Review*, Cummings & Corvisy, June 2023, DFAT.
https://www.dfat.gov.au/sites/default/files/empr-mid-term-review.pdf — read in full 2026-09-09.

| # | Claim | Status | Checked |
|---|---|---|---|
| B1 | SMP has closed; homepage shows a closure notice | **VERIFIED** — direct fetch (2026-09-09) serves a static closure notice (`Last-Modified: Wed, 03 Jun 2026`, `cf-cache-status: DYNAMIC`, i.e. not a stale cache hit), corroborated independently by Wayback Machine history: a 33,909-byte page consistent with a full operating site on 11 Jan 2026 shrinks to a 1,716-byte closure notice, matching in size and date, by 6 Jun 2026. This supersedes an earlier same-day entry in this register that read "REFUTED as stated"; that entry could not be reconciled against this evidence and is flagged, not silently overwritten — see `reports/01-triage.md` §6 | 2026-09-09 |
| B2 | AU, NZ and USA origins (USA → Fiji, Samoa, Tonga only) | VERIFIED, current homepage | 2026-09-09 |
| B3 | Destinations: Fiji, Kiribati, PNG, Samoa, Solomon Is, Tonga, Tuvalu, Vanuatu — **eight**, not eleven | VERIFIED, current homepage | 2026-09-09 |
| B4 | Originally managed by Developing Markets Associates from 2009 | VERIFIED | 2026-09-09 |
| B5 | CulturalPulse managing contractor from April 2021; revamped site live August 2021 | VERIFIED | 2026-09-09 |
| B6 | AU/NZ origin, $200/$500 amounts, cost/speed sorting, three initial results | VERIFIED | 2026-09-09 |
| B7 | Weekly price updates, up to six days stale; previous iteration monthly; real-time deliberately excluded for all providers on cost grounds | VERIFIED — stronger than the handover claimed | 2026-09-09 |
| B9 | 25 MTOs listed; end-of-programme target 28 | VERIFIED as at 2023 | 2026-09-09 |
| B10 | EMPR 2021–2025, AU$3m, DFAT + MFAT | VERIFIED | 2026-09-09 |
| B11 | An SMP reporting dashboard existed and was scraped for the review | VERIFIED | 2026-09-09 |
| B12 | Review found the programme unsustainable; no local partner, no exit strategy; IP could be gifted or sold | VERIFIED | 2026-09-09 |
| B13 | Most-used corridors Aug 2021–May 2023: AU–Fiji 21%, NZ–Samoa 13%, AU–Samoa 11%, AU–Vanuatu 10%, NZ–Tonga 7% | VERIFIED | 2026-09-09 |
| B14 | Niue shares a banking system with NZ; free transfers made cheapest-provider results misleading until corrected | VERIFIED | 2026-09-09 |
| B8 | Central Bank of Samoa March 2026 report cites SMP monthly averages | UNCHECKED | — |

**Use:** B7 is the single most useful finding in the project. Weekly refresh, up to six days
stale, monthly before that, real-time deliberately excluded — that is the measurement problem
this project exists to fix, stated by the programme's own reviewers.

## C. Existing Devpolicy research

| # | Claim | Status |
|---|---|---|
| C1 | July–Aug 2023 daily audit data held in tidy form | **VERIFIED and expanded, 2026-09-10.** Located and ingested (Round 4, `reports/04-historical.md` Task A): two audit waves, not one — `audit1.csv` (2023-03-28 to 2023-04-25, 29 dates) and `audit2.csv` (2023-07-25 to 2023-08-07, 14 dates), both against Send Money Pacific and Saver Pacific. 1,188 Tonga-corridor observations imported; Vanuatu rows in `audit1.csv` exist but weren't ingested this round (no Vanuatu benchmark — see `PROVIDERS.md`) |
| C2 | 25 Jul 2023 NZ→Tonga 'Ave Pa'anga Pau NZ$200 → TOP 284.10, fee 0, rate 1.42 | **VERIFIED, 2026-09-10** — confirmed directly against the underlying `audit2.csv` row (Saver Pacific, NZTON, 'Ave Pa'anga Pau, 25/07/2023): amountreceived 284.1, Fee 0, FXrate 1.42. Exact match, checked against the primary data as instructed, not the published paper |
| C3 | 3 Aug 2023 AU–Tonga showed 21 options from 15 RSPs | **REFUTED, 2026-09-10** — the underlying data (`audit2.csv`, 2023-08-03, AUSTON) shows 18 option-level rows (9 per platform × 2 platforms: Send Money Pacific, Saver Pacific), 11 distinct raw MTO/mode options, 9 distinct base providers (7 per individual platform). Not 21 options or 15 RSPs by any grouping checked. This claim originated in the pre-project ChatGPT handover (see Provenance, above) — the maintainer's count, as of this entry: the third refuted claim traced to that handover |
| C4 | SMP and SaverPacific are independent sources | **REFUTED** — common lineage (A14). The 2023 audit compared two related platforms. Belongs in the paper |
| C5 | "The corridor specialists that were cheapest in 2023 are largely unobservable now" | **VERIFIED WITH A CORRECTION, 2026-12-10** (`reports/07-site.md`; computed from the store, `scratch/round-07/site-data-recon.txt`). Ranking the 2023 audit by `amount_received` (fixed A$/NZ$200 sent, so no benchmark is needed) within each date × origin × platform group (170 groups), **every provider that came out cheapest on any day is one this project cannot currently observe**. **NZ→Tonga (85 groups):** KlickEx 48 and 'Ave Pa'anga Pau 28, both corridor specialists and both Tier 3 in `PROVIDERS.md`; Westpac NZ 9 (bank, Tier 3, Akamai block). **AU→Tonga (85 groups):** Ria 56 (a *global MTO*, Tier 3 provisional, "login to see actual send rates"); ANZ Australia 17 (bank, Tier 2, no connector built); MoneyGram 6 (UNRESOLVED; robots.txt disallows ClaudeBot site-wide); KlickEx 6 (Tier 3). Correction to the statement: on NZ→Tonga the cheapest providers were corridor specialists; on AU→Tonga it was mostly Ria, a global MTO. The substance holds, and is stronger than stated: the cheapest 2023 options on both corridors are all outside current coverage. Tiers are as of `PROVIDERS.md` (checked 2026-09-09) |

## D. Provider observability — the live register

Populated in Sprint 1 Session 3 (Round 1, 2026-09-09). One row per provider, per `PROVIDERS.md`
— the full table lives there, not duplicated here, so it is never at risk of drifting from the
one place it's actually maintained. Every entry has a date checked and a robots.txt
determination. Re-check Tier 3 quarterly.

## E. Open methodological decisions

| # | Issue | Status |
|---|---|---|
| E1 | Benchmark FX rate unspecified; no deep market for TOP, WST, VUV, SBD, PGK, FJD | **DECIDED 2026-09-09.** Receiving-country central bank primary, best-observed-provider-rate retained as secondary from the first collection run. National Reserve Bank of Tonga is the first benchmark source built (Round 2). See METHODOLOGY §2.3 v0.2 and `reports/01-triage.md` §5.4 for the scoping this decision was made against |
| E2 | Fee-inclusion convention varies by provider and changes the formula | **RESOLVED 2026-09-10.** Per-observation, never inferred, `null` when the source doesn't state it — proven necessary, not just cautious, by a real mixed-convention case within one provider in the 2023 audit (Western Union Cash, NZTON, 2023-07-26 fits "fee on top," every other row that round fits "fee deducted"). See `docs/METHODOLOGY.md` §2.2 v0.5 and `reports/05-live.md` |
| E3 | Provider identity harmonisation across vintages | OPEN — provider master with `active_from`/`active_to` |
| E4 | Comparability of 2023 manual and 2026 automated vintages | OPEN — vintage flags mandatory |
| E5 | Corridors where domestic-style banking makes comparison meaningless (Niue/NZ per B14; possibly Cook Islands, Tokelau) | OPEN — decide before publication |
| E6 | Balanced panel of consistently observable providers versus all observed providers | OPEN — probably publish both |

## F. Corridor selection

B13 says the most-used corridors were AU–Fiji, NZ–Samoa, AU–Samoa, AU–Vanuatu, with NZ–Tonga
fifth. The 2023 audit covers Tonga.

Resolution: **Tonga first**, because regression-testing against data you already hold matters
more than reach in Sprint 1. **AU–Fiji second**, as the first coverage-driven corridor. Record
the reasoning in METHODOLOGY so corridor choice is never mistaken for a sampling frame.

**Amended 2026-09-09.** The Session 4 *origin country* changes from Australia to **New
Zealand** (SPRINT-01.md, Session 4) — Round 1 triage (`reports/01-triage.md` §5.1) found no
AU-origin bank at confirmed Tier 1, while ANZ New Zealand is confirmed Tier 1 and reaches
Tonga. Maintainer decision: option (b), proceed now rather than wait on a browser re-check of
the AU-origin candidates — Session 4 proves the pipeline, not market coverage. Tonga stays the
first destination; AU–Fiji stays the second target, unchanged.

## G. Infrastructure assumptions to verify

| # | Assumption | Status |
|---|---|---|
| G1 | GitHub Actions is free for public repositories | **VERIFIED** — GitHub's current docs (`docs.github.com/en/actions/reference/usage-limits-billing-and-administration`, checked 2026-09-09) state Actions usage on standard GitHub-hosted runners is free for public repositories. No explicit numeric ceiling found in the fetched page; full ToS/Acceptable Use Policy not read, so this is "free per current billing docs," not an audited guarantee against abuse-throttling |
| G2 | Scheduled workflows are disabled after repository inactivity; unclear whether the workflow's own commits reset the clock | **Threshold VERIFIED** — GitHub's current docs (`docs.github.com/en/actions/using-workflows/events-that-trigger-workflows`, checked 2026-09-09) state public-repo scheduled workflows are disabled after 60 days with no repository activity. **Whether the workflow's own commit counts as "activity" remains UNCHECKED** — not settled by GitHub's documentation (the page doesn't define "repository activity"); only circumstantial evidence exists (widely-used community "keepalive" Marketplace actions, no GitHub-staff confirmation found). A concrete empirical test (65+ days, no other repo activity) is specified in `reports/01-triage.md` §5 — a Session 6 concern, not resolved here. **RESOLVED EMPIRICALLY, 2026-12-10** (`reports/07-site.md` §3.2): the last human activity was a README edit at 2026-09-10T23:24Z; the scheduled workflow kept firing daily through 2026-12-09 (~89 days later, well past 60), and `GET /repos/ryanbarclayedwards/pacific-remittance-observatory/actions/workflows` reports `state: active`, not `disabled_inactivity`. The only repository events visible in that window (events API, back to 2026-11-10) are `PushEvent`s by `github-actions[bot]`. So a scheduled run that pushes a commit with `GITHUB_TOKEN` daily *does* keep the schedule alive. Not separable: whether the commit or the run itself is what counts, since they always co-occurred. Evidence: `scratch/round-07/evidence/github-api/` |
| G3 | Provider sites may block cloud runner IP ranges | UNCHECKED — test each connector from Actions, not just locally |
| G4 | Git remains adequate as the store at projected volume | VERIFIED by arithmetic — a few KB per quote, single-digit thousands of files per year |
| G5 | Local dev environment can read arbitrary files under `~/Desktop` | **REFUTED, 2026-09-10, known environment constraint.** On this maintainer's machine, the coding-agent process can `stat`/`ls` an exact file path under `~/Desktop` (confirming the file exists, its size, its modified date) but cannot actually read its contents — every read attempt (`head`, `cat`, Python `open()`) fails with "Operation not permitted." This is macOS's Full Disk Access privacy control, not a wrong path or a missing file — `hm-ds/`'s relocation there (Round 6, `reports/06-live.md`) hit this directly. Fix is a macOS Privacy & Security setting (Full Disk Access, or Files and Folders → Desktop), not a code change; recorded here so the next person who hits "path exists but every read fails" doesn't spend an hour on it before checking this |
| G6 | Every commit's author identity reflects the maintainer's real name/email | **PARTIALLY TRUE, known provenance gap, recorded 2026-09-11.** No `user.name`/`user.email` was configured (local or global) before this repository's first push, so git fell back to a machine default: commits up to and including `022893a` ("temp: hold workflow back from initial push") on `origin/main` carry `Ryan Edwards <ryanbedwards@MacBookPro.nbn>` — the local macOS account and hostname, not a chosen identity. From `23e4627` onward, `user.name`/`user.email` are set (repo-local) to the maintainer's actual name and `ryanbarclayedwards@gmail.com`. The maintainer's explicit decision (`reports/06-live.md`): leave the earlier commits as they are rather than rewrite already-public history for an author-field correction — the machine-default address reveals nothing sensitive, and rewriting live history is a materially bigger cost than the field it would fix |
| G7 | GitHub's scheduled (`cron`) trigger fires at (approximately) its configured time | **REFUTED, 2026-09-10/11, best-effort confirmed with a data point.** `collect.yml`'s cron is `0 19 * * *` (19:00 UTC). The workflow's first scheduled run (`34532136518`) started at 21:25:49 UTC — about 2h26m late. GitHub's own docs already say scheduled workflows are "best-effort," but gave no expected magnitude; this is the first concrete measurement against this repository's own workflow, not a general GitHub benchmark, and drift may vary run to run. Consequence for analysis, recorded in `docs/METHODOLOGY.md` under freshness: `collected_at` is the ground truth for *when* an observation happened, never the cron target time — nothing downstream should assume a fixed daily collection time, only a fixed daily collection attempt. See `reports/06-live.md`. **Extended 2026-12-10 to 89 runs** (`reports/07-site.md` §3.1, GitHub `actions/runs` API, evidence `scratch/round-07/`): drift ranged 1.08–20.47 h; monthly median 2.91 h (Sept), 3.67 h (Oct), 5.44 h (Nov), 6.58 h (Dec, 7 runs); 18 runs more than 6 h late. One slot in early December had no run at all. Drift past midnight UTC also means the Commit step's `date -u` message label is often the day *after* the scheduled slot |
| G8 | Unpinned `requirements.txt` resolves to the same working package versions on every run | **REFUTED, 2026-12-10** (`reports/07-site.md` §3.5). `selectolax` 1.0.0 was uploaded to PyPI at 2026-10-03T15:23:41Z (`https://pypi.org/pypi/selectolax/json`, checked 2026-12-10); in it and in 1.0.1/1.0.2, `selectolax/parser.py` is a stub that unconditionally raises `ImportError` ("Modest backend is deprecated since selectolax 1.0 …"). The NRBT connector's `from selectolax.parser import HTMLParser` therefore fails on any fresh install, reproduced locally in a clean Python 3.12 venv. Evidence: `scratch/round-07/evidence/pypi/`, `scratch/round-07/import-repro.txt` |

## H. Known collection gaps and data defects

Dated facts about the data itself: where it is missing and where a stored field is known to be
wrong. Recorded, never repaired in place (CLAUDE.md §1.3); fixes apply forward only.

| # | Gap or defect | Status | Recorded |
|---|---|---|---|
| H1 | **Collection outage O1.** No observation of any kind (observed, error or blocked) and no archive artefact for any connector from the 2026-10-03 19:00 UTC scheduled run until collection resumed. Last good rows: `collected_at` 2026-10-02T22:50Z (OrbitRemit, NRBT). Cause: G8 (selectolax 1.0.0 import failure), hidden by module-level imports, `continue-on-error`, the heartbeat commit and a failure-reporting stub. GitHub kept firing the schedule; 66 runs reported `success` with nothing collected. This is a gap in collection, not a period without prices: never interpolated, carried forward or bridged (METHODOLOGY §4 v0.8; `docs/collection-outages.csv`). OrbitRemit's missed quotes are unrecoverable; NRBT's could be backfilled from its published history as new rows | **CLOSED.** Collection resumed with the scheduled run created 2026-12-10T08:04:07Z (`run-20261210T080425Z-dd5bd35d`, first `collected_at` 2026-12-10T08:04:25Z; 8 OrbitRemit + 2 NRBT rows, all observed). The last scheduled run that collected nothing was created 2026-12-09T04:00:07Z; runs come once a day but fire hours after the nominal 19:00 UTC cron, so it is recorded as the 2026-12-08 19:00 UTC slot (`last_missed_slot_utc` in `docs/collection-outages.csv`). Evidence: GitHub Actions run list fetched unauthenticated 2026-12-10, archived with sha256 at `scratch/round-08/github-api/` | 2026-12-10, `reports/07-site.md` §3.1, §3.5; `reports/08-expansion.md` §3.5 |
| H2 | **OrbitRemit `promotion_detail` quotes frozen figures.** Every OrbitRemit row from connector v0.2.0 carries "~1.7336 TOP/AUD" (promotional) and "~1.6511 TOP/AUD" (implied standard) in `promotion_detail`. These are literals in `collect/orbitremit/connector.py` (`_promotion_fields`), taken from the 2026-09-10 table, not values from that row's archived payload; by 2026-10-02 the archived table implied 1.6710 and 1.5914. The numeric columns (`amount_received`, `provider_fx_rate`) and the boolean `rate_is_promotional` are correct on every row. Consequence: treat `promotion_detail`'s numbers as wrong on every OrbitRemit row after 2026-09-10 (the site does not show them). Fix forward only: a future connector version stops writing figures it did not read from that day's payload; stored rows are never rewritten (correction rows with `supersedes` are a maintainer decision) | **OPEN, known defect** | 2026-12-10, `reports/07-site.md` §3.4, evidence `scratch/round-07/orbitremit-promo.txt` |
| H3 | **Unexplained movements in the NRBT NZD benchmark series (historical backfill).** All are in rows parsed by `benchmarks.nrbt.historical_backfill` from one archived file (`archive/nrbt/2026/09/09/0bca3100…json.gz`). Dates (rate's own date), by deviation from the surrounding series: **NZD** 2017-01-26 (+15.0%; AUD +14.5% the same day); 2023-11-27 (+5.1%); 2024-02-02 (+5.4%); 2025-03-14 (+5.0%); **2025-05-19 to 2025-06-04** (13 published days at 1.551–1.566 TOP per NZD, against about 1.40–1.42 on the days either side, about +10%; on those days the NZD rate exceeds the AUD rate, which would imply the NZ dollar was worth more than the Australian dollar); 2026-09-07 (+11.3%). For comparison, AUD's only other ≥4% deviation is 2020-03-19 to 2020-03-20 (−4%, during the March 2020 market fall, plausibly genuine). Cause **not established**: possibly NRBT's own published figures, possibly a parse error in the backfill. No row is altered, smoothed or excluded; the site's charts show them with a visible note. None falls in the 2023 audit windows, so no validated cost_pct figure uses them | **OPEN, under review** | 2026-12-10, `reports/08-expansion.md`; evidence `scratch/round-08/nrbt-jumps.txt` |
| H4 | **OrbitRemit NZD→TOP first run is missing its NZ$10,000 row.** Run `run-20261210T120531Z-073321ba` (connector `orbitremit.nzd_top` v0.1.0, local, 2026-12-10) wrote 8 rows; the archived page has 9. The page hoists its last row into separately numbered chunks with **hexadecimal** ids (`$L7f`/`$L80`), and the reference pattern accepted decimal ids only, so the row was dropped without an error. The 8 stored rows are correct; the 10,000 row is simply absent for that run. Fixed forward in v0.1.1 (and the same latent pattern in the AUD→TOP connector, v0.2.1, which had not yet lost a row: all its stored runs have 9). Not re-run or back-filled for that run | **CLOSED, fixed forward** | 2026-12-10, `reports/08-expansion.md` |
| H5 | **54 live NRBT rows store `source_last_updated` as page text, not a date-time.** Every observed `benchmarks.nrbt` row from connector v0.1.0 (collected 2026-09-09 to 2026-12-10) holds the page's own words (e.g. "10 December 2026") in a field the schema defines as `date-time`. The validator never checked that format: jsonschema checks `format` only when given a format checker and when `rfc3339-validator` is installed, and neither was true. The values are kept as stored (append-only). They are exempted one by one, by exact observation ID, field and stored value, in `normalise/format_exemptions.csv`, and an exemption that matches nothing is itself an error. From connector v0.2.0 the same date is stored as `YYYY-MM-DDT00:00:00+13:00` (METHODOLOGY §4 v0.10: the midnight carries no information), with the page's words kept in `status_detail` | **CLOSED going forward**; the 54 stay as recorded | 2026-12-11, `reports/09-fees-timing.md` |
| H6 | **The NRBT historical backfill holds two different rates for the same date on 2019-11-28 and 2021-08-09**, in both currencies, all parsed from one archived file (`archive/nrbt/2026/09/09/0bca3100…json.gz`). 2019-11-28: NZD MID 0.6704 and 0.6707 (1.49165 and 1.49098 TOP per NZD); AUD MID 0.6346 and 0.6342. 2021-08-09: NZD MID 0.6306 and 0.6284; AUD MID 0.6004 and 0.5987. Cause **not established**: possibly the source file lists the date twice, possibly a parse or date error in the backfill. Before Round 9 the date-basis lookup silently kept whichever row came last in the file; the time-basis lookup (METHODOLOGY §2.3 v0.11) gives no benchmark for a quote that resolves to either date. No quote falls on them today. No row is altered | **OPEN** | 2026-12-11, `reports/09-fees-timing.md` |

## I. Source facts the Round 8 connectors rely on

External facts a connector's code depends on. Each was read from the source's own public page on
the date given; the archived copy is the evidence. Re-check when a connector breaks or quarterly.

| # | Claim | Status | Source, checked |
|---|---|---|---|
| I1 | The Reserve Bank of Fiji homepage publishes a dated "Exchange Rates" block (USD, EURO, AUD, NZD, JPY, GBP) as **foreign currency per 1 FJD**, four decimal places; the FJD is pegged to a basket; the FJD-USD rate is set at 9:00am each business day; RBF calls the published rates indicative | **VERIFIED** | `https://www.rbf.gov.fj/` and `https://www.rbf.gov.fj/reserve-bank-of-fiji-exchange-rates/`, 2026-12-10; `scratch/round-08/triage/rbf/` |
| I2 | RBF publishes **no historical exchange-rate series** on a public page: the dedicated exchange-rates page has no figures, and none of the 1,766 URLs in its public sitemaps is a rate table or file. So the FJD benchmark series begins at first collection (2026-12-10), with no backfill | **VERIFIED as far as checked** (sitemaps, not a site-wide crawl). RBF may publish statistics elsewhere (for example in PDF bulletins); none was found | as I1 |
| I3 | OrbitRemit's AUD→FJD and NZD→TOP converter pages carry the same server-rendered comparison table as AUD→TOP, and state that promotional rates apply to new customers only, on the first $500.00 | **VERIFIED** | `https://www.orbitremit.com/currency-converter/aud-to-fjd`, `…/nzd-to-top`, 2026-12-10; `scratch/round-08/triage/orbitremit/` |
| I4 | BNZ's exchange-rates page server-renders its full rate table (including TOP, FJD, WST TT buy/sell, foreign units per NZ$1) with a stated effective time; its service-fees page states self-service online international payments in a foreign currency are "No charge", that BNZ covers the overseas correspondent fee for personal customers sending a foreign currency online, and states **no date** for the fee schedule | **VERIFIED** | `https://www.bnz.co.nz/personal-banking/international/exchange-rates`, `https://www.bnz.co.nz/support/rates-and-fees/essentials/service-fees`, 2026-12-10; `scratch/round-08/triage/bnz/` |
| I5 | OrbitRemit's country pages state a per-transaction fee in a FAQ answer: Tonga, "Sending TOP from Australia or New Zealand with OrbitRemit costs just $4 per transaction, and transfers over $10,000 are fee-free."; Fiji, the same with "$1". Neither states the currency of "$" or a payment method. The same pages state "First transfer is fee-free: The fee-free promotion is valid on your first transfer only and applies when you pay via bank transfer or PayID." Neither page gives a date for the fee; the structured data's `dateModified` (2026-12-10) is probably the build date | **VERIFIED** (wording); currency and payment method **NOT STATED** | `https://www.orbitremit.com/tonga` (sha256 d37e06ab1a17…), `https://www.orbitremit.com/fiji` (de971833cdcc…), 2026-12-10; `scratch/round-09/triage/orbitremit/` |
| I6 | OrbitRemit's converter rates are new-customer rates, and above the $500 cap they are a blend, not the standard rate: "The promotional rates displayed above apply to new customers only." (converter pages); "We will display an Effective Rate for transfers above the Promo Rate Cap." and "The Effective Rate will be the blended average of the Promo Rate (applied to the first $500 AUD/NZD) and the Standard Rate (applied to the remaining amount)" (promo terms). **No page states what rate a returning customer gets** | **VERIFIED** | converter pages archived 2026-12-10 (`archive/orbitremit/2026/12/10/`); `https://www.orbitremit.com/legal/campaigns/promo-rates` (0100d5b1145f…), 2026-12-10 |
| I7 | OrbitRemit's terms of use (last updated 17 September 2026) say "You can see our current fees on our Pricing page", but `/pricing` redirects to the home page (which says only "fees start from $0 depending on the destination and payment method") and `/fees` is a 404. Its help centre (`support.orbitremit.com`) returned HTTP 403 with a bot challenge ("Enable JavaScript and cookies to continue") and was not retried | **VERIFIED** | `https://www.orbitremit.com/legal/terms-of-use` (58d182a24f5d…), `/pricing`, `/fees`, `https://support.orbitremit.com/hc/en-us` (e4f9ed689a93…), 2026-12-10; `scratch/round-09/triage/orbitremit/` |
| I8 | **Analysis note only, not a published figure.** If OrbitRemit's stated blend rule holds ("the blended average of the Promo Rate (applied to the first $500 AUD/NZD) and the Standard Rate (applied to the remaining amount)", CLAIMS I6), its converter rows imply one standard rate per corridor: S = (received(A) − received(500)) / (A − 500). On run `run-20261210T213106Z-eb8be98a` (2026-12-10 21:31 UTC) this gives AUD→TOP 1.487940 at A = 1,000, 5,000 and 10,000; NZD→TOP 1.225120 / 1.225111 / 1.225111; AUD→FJD 1.479680 / 1.479689 (A = 1,000, 5,000). These are consistent to about five significant figures, which supports the blend rule arithmetically. **Not used for any price:** a returning-customer price would also need two readings OrbitRemit does not state (that returning customers get this rate, and that "$4" is in the sending currency). Maintainer decision 2026-12-11: record the method and values here and in `reports/09-fees-timing.md` only, with nothing on the site. BNZ's reconstruction differs in kind, since both of its inputs are published | **ANALYSIS NOTE** (arithmetic verified; applicability to customers NOT STATED by the source) | 2026-12-11, `scratch/round-09/implied-standard-rate.txt`, `reports/09-fees-timing.md` §3.1 |
| I9 | **Analysis note, from stored rows.** NRBT's published MID moved between its 10 and 11 December 2026 rates from 1.615248 to 1.601281 TOP per AUD (−0.865%) and from 1.344086 to 1.334757 TOP per NZD (−0.694%), as stored by runs `run-20261210T213106Z-eb8be98a` and `run-20261211T093541Z-9230c69c`. Re-pricing the scheduled run's OrbitRemit AUD→TOP and NZD→TOP quotes (A$/NZ$500–10,000, fee 0) against the 10 December rate instead of the 11 December rate changes their cost by 0.81–0.85 pp (AUD) and 0.64–0.67 pp (NZD); the rest of the 1.14–1.37 pp change between the two runs comes from OrbitRemit's own `amount_received`. One day pair, two corridors: an illustration of size, not a typical value | **VERIFIED arithmetic** on archived, stored values | 2026-12-12, `scratch/round-09/benchmark-day-decomposition.txt`; METHODOLOGY §2.3 v0.13; `reports/09-fees-timing.md` §3.4 |
| I10 | BNZ's exchange-rates page loaded for a plain, honestly-identified HTTP fetch from a residential connection on 2026-12-10 (12:02 UTC), and timed out (ReadTimeout; no challenge page, no HTTP status) on every fetch from GitHub Actions: scheduled runs 48755492469, 48960723802 and 49084062107, on 11, 12 and 13 December 2026. BNZ was the only bank with a built connector that collected automatically, so this is **one bank and one cloud host**. It suggests, and does not establish, that bank pages reachable to a person may be unobservable from where an automated public collector runs. **Whether BNZ drops cloud traffic deliberately is NOT KNOWN.** Not every bank found reachable has been tried from Actions: ANZ (Australia)'s public JSONP rate feed (Round 8) has not, and is the next test | **VERIFIED** (the four fetch outcomes, from stored rows and archived artefacts); the generalisation is **NOT ESTABLISHED** | `https://www.bnz.co.nz/personal-banking/international/exchange-rates`, 2026-12-10 to 2026-12-13; store rows of runs `run-20261210T120212Z-f47e6e67`, `run-20261211T093541Z-9230c69c`, `run-20261212T100040Z-69573cfc`, `run-20261213T075258Z-070eb5af`; `archive/bnz/2026/12/`; issue #3; `scratch/round-09/plan-bnz-tier3.md` |
