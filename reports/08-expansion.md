# Round 8 — attribution, licence, small fixes, and provider triage under the client_api rule

**Date:** 2026-12-10 (begun)
**Scope:** (1) commit the site deploy workflow as manual-only and push the site source;
(2) re-attribute the project as the maintainer's personal project, not a Development Policy
Centre or ANU product; (3) add a licence, the `client_api` schema enum, an NZD-benchmark note
and a Quarto warning fix; (4) re-triage a named list of providers under CLAUDE.md §1.5's
`client_api` rule, report the results, then build at most two connectors.

**Explicitly out of scope:** enabling GitHub Pages or any automatic deploy; redesigning the
site (the maintainer will review it page by page); rewriting past reports.

This report follows `docs/REPORTING.md` and assumes no memory of the session. It is written as
the round proceeds.

---

## 2. What I did

1. Changed `.github/workflows/site.yml` to `workflow_dispatch` only (maintainer instruction):
   nothing builds or deploys automatically. The automatic triggers are kept as a comment, to
   restore later. Pages is not enabled. Committed it and pushed it together with Round 7's
   unpushed commits (the site source, CITATION.cff, CLAIMS C5 and the Round 7 report).
2. **Attribution** (`e121478`). Every place that presented the project as a Development Policy
   Centre or ANU product now says it is a personal project by Ryan Barclay Edwards: README,
   CLAUDE.md (v2.1), CITATION.cff (affiliation removed), the site footer, Home and Data pages,
   and the collector's User-Agent (now names the GitHub repository). The CHANGELOG entry lists
   what was deliberately left alone: past reports, `SPRINT-01.md`, stored
   `source_system = devpolicy_manual_audit` values (they are data; append-only), and CLAIMS
   §C's heading.
3. **Licence** (`e8e6bc1`). `LICENSE`: MIT for code; CC BY 4.0 for observations, derived data,
   schema and documentation; holder Ryan Barclay Edwards. It states that `archive/` holds
   copies of third-party pages, is not covered, and is retained for verification only (the same
   applies to third-party content kept as evidence in `scratch/` and as test fixtures). README,
   CITATION.cff and the site's Data page now say the same. **Gap for you:** METHODOLOGY §8's
   takedown procedure still says to contact `[CONTACT]`, an unfilled placeholder. LICENSE points
   to §8 rather than inventing a channel.
4. **Schema v0.4** (`53aaaf4`). `collection_method` gains `client_api`. Without it, any
   `client_api` connector would have failed validation. `$id` moves off devpolicy.org. The
   change is additive: every stored row still validates, and the migration note is in the
   CHANGELOG.
5. **NZD benchmark note** (`7b799a8`). CLAIMS H3 records the dates of the unexplained movements
   in the NRBT NZD series, all from one backfill artefact: 2017-01-26 (+15%), 2023-11-27,
   2024-02-02, 2025-03-14 (about +5% each), **2025-05-19 to 2025-06-04** (13 published days at
   about +10%, above the AUD rate), and 2026-09-07 (+11%). The Over time page shows a visible
   warning box above the chart. No value is changed. Evidence: `scratch/round-08/nrbt-jumps.txt`.
6. **Quarto "OJS block count mismatch"** (`1471be2`). The warning came from including an OJS
   block via `{{< include >}}`. The shared loaders moved to `site/common.js`, which every page
   imports in one ordinary cell. There is no content or design change, and all five pages were
   checked headless with no OJS errors. Everything to here is pushed.
7. **Provider triage** under the `client_api` rule. The results are in §3.1, and **nothing has
   been built yet.**

**After triage, the maintainer approved three builds, a detector fix, a takedown contact, and
a recorded (not built) next round.** The items below follow that brief, in order.

8. **Challenge detector false positive** (`831e6c7`). `collect/archive.detect_challenge()` used
   to treat the mere presence of an `_Incapsula_Resource` script as a challenge, so ANZ
   Australia's real rates page was flagged. It now judges the response: (1) if the connector's
   expected content is present, it is not a challenge; (2) a visible challenge phrase ("Incapsula
   incident ID", "Pardon Our Interruption", Cloudflare's interstitial text and so on) is one;
   (3) a refusal status (403/429) **together with** a bot-management script is one; (4)
   otherwise, not. A script reference alone is never enough. ANZ's real page is now a negative
   fixture (`tests/fixtures/challenge-pages/anz-au-real-rates-page-2026-12-10.html`) and the
   Round 2 Incapsula challenge stays positive at both 200 and 403. NRBT and OrbitRemit pass their
   expected content. No stored row had ever been flagged by the removed marker (checked: 0).
9. **Takedown contact** (`1913936`, METHODOLOGY v0.9). `[CONTACT]` in METHODOLOGY §8 and the
   README is replaced by: open an issue on the GitHub repository, giving the file path and the
   reason. No email address is published. CHANGELOG has the migration note.
10. **Build 1: OrbitRemit AUD→FJD + Reserve Bank of Fiji** (`1b88225`, data `cacd97b`).
    - `collect/orbitremit/corridor.py` is a shared, corridor-generic version of the OrbitRemit
      parser (it reproduces the existing AUD→TOP connector's output exactly on that fixture, but
      the AUD→TOP connector itself is left untouched). The promotion's cap and new-customer
      wording are parsed from each page, never assumed (CLAIMS I3); no fee is stated, so `fee`
      is null.
    - `collect/benchmarks/rbf/` reads the homepage "Exchange Rates" panel (foreign units per
      FJ$1, dated), refuses if the heading, date or a currency is missing, and inverts to FJD per
      AUD/NZD (CLAIMS I1). **RBF publishes current rates only** (CLAIMS I2), so the Fiji benchmark
      series begins on 2026-12-10, the first collection day, with no backfill.
    - `normalise/reference/cost.py` now picks the benchmark by destination currency (TOP → NRBT,
      FJD → RBF). An unmapped destination gives `no_benchmark` with the reason; there is never a
      substitute benchmark (CLAUDE.md §6.5).
11. **Schema v0.5** (`5c3f0f8`). BNZ's fee comes from a second page, so a row needs to trace it
    to its own archived artefact: `fee_schedule_date`, `fee_source_url`,
    `fee_raw_payload_sha256` and `fee_raw_payload_path` are appended (trailing columns, so the
    store's header-widening migration applies). The validator gains a gate that a fee hash
    resolves in `archive/`, like the main one. Additive; every stored row still validates.
12. **Build 2: BNZ NZD→TOP, Tier 1 `published_tariff`** (`0baa243`, data `1ccac25`). Reads TT
    sell for TOP from the server-rendered `ForeignExchangeRatesTable` JSON, only after checking
    the page's own orientation sentence ("foreign units to one NZ Dollar"). The stated effective
    time is stored as `source_last_updated` (Pacific/Auckland, ISO). The fee ("Self-service
    online: sending a foreign currency" → "No charge") is 0.0 NZD, from the archived fee page.
    **The fee schedule states no date of its own, so `fee_schedule_date` is null** (CLAIMS I4).
    Rows at NZ$200, 500 and 1,000; every `status_detail` begins "RECONSTRUCTED", and the site
    shows them as reconstructed, not live.
13. **Build 3: OrbitRemit NZD→TOP** (`40c490f`; fix `d308d04`; data `d105c3c`). The same shared
    module on `/currency-converter/nzd-to-top`. **A defect shipped and was fixed forward:** React
    chunk ids are hexadecimal (`$L7f`, `$L80`) and the hoisted-row regex only matched decimal,
    so the first live run (`run-20261210T120531Z-073321ba`, v0.1.0) wrote 8 rows, missing
    NZ$10,000. It is kept as recorded (append-only) and documented as CLAIMS H4. v0.1.1 matches
    hex; the re-run (`run-20261210T120748Z-87348a1c`) wrote 9 rows. The same fix went into the
    AUD→TOP connector (0.2.1) and AUD→FJD (0.1.1). The connector commit itself was made with one
    failing test because a `&&` chain took `tail`'s exit code, not pytest's; I now check
    pytest's own exit status.
14. **Registration.** All three connectors and the RBF benchmark are in `collect/run.py`, so
    the daily workflow runs them, and `collect/report_failures.py`'s health check and 3-day
    staleness check apply to them automatically (both iterate over the registry; `tests/test_run.py`
    checks the registry against each module's constants). Raw fixtures and offline golden tests
    exist for each (`tests/test_orbitremit_corridor.py`, `tests/test_rbf.py`, `tests/test_bnz.py`).
15. **Site** (`ceaf929`). No page names a provider, corridor or benchmark any more: Over time
    has a "Sent to" selector built from the destinations in the store, one colour per automated
    provider (fixed order, folding past the palette's three-series cap), squares for
    reconstructed quotes, and total cost for any provider whose cost closes. Latest shows status
    per connector and every benchmark bank. Home and Coverage compute "what is collected" from
    the newest month of data. **Benchmark notes travel with the series**: the NRBT NZD note on
    Tonga and, on any Fiji chart or table, "the Reserve Bank of Fiji publishes only its current
    rates … this benchmark series starts on 2026-12-10, the day collection began. Nothing before
    that date is shown, and nothing is filled in." Design otherwise unchanged; all five pages
    checked headless with no OJS errors. Not deployed; `site.yml` stays manual.
16. **PROVIDERS.md** (`e0e68b2`). BNZ's row records that Round 2's result has reversed; a
    standing note says triage should be re-run every few months because sites change both
    ways; Remitly and Western Union recorded as hard stops; Wise and ANZ Australia recorded in a
    new "Next round" table with their conditions; RBF and OrbitRemit rows updated.

---

## 3. Findings

### 3.1 Provider triage (2026-12-10)

**Method.** It is the same as Round 3. For each URL: robots.txt is read first. One plain GET is
made with the collector's honest User-Agent: no cookies carried, no retries, at least 3 seconds
between requests to the same host. Every body and header set is saved with its sha256 under
`scratch/round-08/triage/<provider>/`, and every request is logged in
`scratch/round-08/triage/log.tsv` (36 requests in all). The helper is
`scratch/round-08/triage.py`. Python's `robotparser` ignores `*` wildcards, so every robots
file that matters was also **read by hand**. The stop conditions are §1.5's: a robots disallow,
or a required key, token or session. Any bot challenge is also a stop. No endpoint was called
unless the page's own script calls it, and none needing an identity was called at all.

| Provider | Corridor(s) | Result | Proposed tier / method | Notes |
|---|---|---|---|---|
| **OrbitRemit** | AUD→FJD; also **NZD→TOP**, NZD→FJD, NZD→WST | **Works.** Each `/currency-converter/<src>-to-<dst>` page server-renders the same comparison table as the existing AUD→TOP connector (A$5 to A$5,000). AUD→FJD: A$500 → FJ$760.69, A$1,000 → FJ$1,504.67, headline 1 AUD = 1.50467 FJD. NZD→TOP: NZ$500 → T$650.76 | 2, `public_quote` (as now) | Round 1 found no NZD→TOP page; there is one now. The new-customer promotion wording is present on every page. On AUD→FJD the A$500 row implies about +1.1% over the A$1,000 rate, unlike Tonga's exact +5%, so the promotion's size differs by corridor and must be parsed, not assumed. Robots: `Allow: /`; only `/api/` and promo paths are disallowed |
| **Reserve Bank of Fiji** (benchmark) | FJD vs AUD, NZD | **Works, with limits.** The homepage server-renders "Exchange Rates 10 December 2026: USD 0.4306 … AUD 0.6551, NZD 0.7946" (foreign units per FJ$1) | Benchmark, `published_tariff` | The dedicated exchange-rates page only explains the basket peg; it has no figures. No history was found in the public sitemaps (1,766 URLs searched), so the series can only start from first collection. Quoting AUD→FJD needs an inversion (1/0.6551 = 1.5265), which must be documented. Four decimal places limit precision to about ±0.008%. RBF labels the rates "indicative" (set 9am on business days). Robots allow all |
| **Wise** | AUD→FJD, NZD→TOP | **Works for Wise's own quote.** The converter page's Next.js data includes Wise's own quote for 1,000 units. AUD→FJD: rate 1.52379, fee A$47.73, FJ$1,451.06 received, which checks: (1000 − 47.73) × 1.52379 = 1451.06. NZD→TOP: 1.30784, NZ$54.37 | 2, `public_quote` | The same block holds **competitors' quotes collected by Wise** (WU, Remitly, CBA, ANZ, BNZ, Kiwibank and others). Those must never be used (§1.4, a comparison site's back end); only Wise's own row could be. Fixed at 1,000 units; whether `amountParam` changes that was not tested. Robots: `/*/*/currency-converter/` is disallowed, but these paths have only one segment before it, so they are allowed. Robots also explicitly allows the `gateway`/`comparisons` API patterns (not needed) |
| **Remitly** | AUD→FJD, NZD→TOP | **Hard stop.** The raw HTML has only a new-customer "Welcome rate" (1 AUD = 1.5736 FJD), and the calculator fields are empty. The calculator queries `api.remitly.com/graphql-public` (its robots: `Allow: /`), but every request carries a `remitly-deviceenvironmentid` header. The page gets that ID from the server via a `createDeviceEnvironmentId` mutation | 2 (unchanged); automated: **unobservable** | That is a server-issued device/session identity: §1.5's "key, token or session" condition. The endpoint was **not called**. The trace is in `scratch/round-08/triage/remitly/` (the page, the calculator island and the head-entry bundle) |
| **Western Union** | AUD→FJD (NZD→TOP URL is 404) | **Hard stop.** No rate in the raw HTML. The page's own bundle has no discoverable price endpoint; its API calls carry `x-wu-sessionid` and `Authorization: Bearer` headers, and the page loads obfuscated Akamai sensor scripts | 2 (unchanged); automated: unobservable | No workaround was attempted |
| **BNZ** | **NZD→TOP**, NZD→FJD, NZD→WST | **Works. Round 2's finding has reversed:** the exchange-rates page now server-renders its full table in a `ForeignExchangeRatesTable` component's `data-parameters` JSON. TT sell: TOP 1.2297, FJD 1.1971, WST 1.4748 per NZ$1; "effectiveDate 20:27PM (New Zealand local time), 10 December 2026". The service-fees page says self-service online international payment in a foreign currency is "No charge", and BNZ covers correspondent fees for personal customers | **1, `published_tariff`** | Plain HTML, no script needed. The fee is zero, so the whole cost sits in the rate margin (CLAUDE.md §6.3: a zero fee is not a low cost; cost_pct captures this). Robots: disallows `/api/`, `/content/` and `/XMLFeed/` only. NZD→TOP's benchmark is NRBT NZD, so CLAIMS H3 applies to its historical comparison |
| **ANZ Australia** | AUD→FJD, AUD→TOP, AUD→WST | **Works, as `client_api`.** The rates page's own script fetches `https://www.anz.com/productdata/fxrates/fxrates.asp`, an unauthenticated JSONP feed (`getFxRates({...})`, effectiveDate 2026/12/09 19:34:12 UTC). TT sell: FJD 1.4793, TOP 1.5662, WST 1.7381 per A$1. Fees are in the page's own config `/content/dam/anzcomau/configs/tools/fx.js`: Internet Banking to Pacific countries, sent in foreign currency, under A$10k, **A$0**; sent in AUD, A$7 | **1, `client_api`** | `www.anz.com` robots: no rule against the feed. Two cautions. (a) `fx.js` carries `"effectiveDate": "2016/12/19"`, so the fee table cannot be dated from the file itself. (b) The rates **page** is flagged by our own `detect_challenge()` because it includes a `/_Incapsula_Resource` script, but it is a real page (177 KB, real title). That is a false positive in our detector, which does not matter if the connector calls the feed and config directly |
| **Commonwealth Bank** | AUD→FJD/TOP | No rate in the raw page (47 KB). The source was not traced beyond the page markup this round | 2 (unchanged) | CommBank's robots has a group naming ClaudeBot, Claude-User and other AI agents with `Allow: /` plus specific disallows (`/netbank/`, `/digital/`, `/content/api/`). These do not cover the rates page, but the group is a signal to note |
| **NAB** | AUD→… | No rate in the raw page. The page references `customer.api.nab.com.au/v1/idp/oauth/token` | 3 (unchanged) | An OAuth token path suggests a credentialed API; not traced |
| **St George** | AUD→… | No rate in the raw page. Not traced | 3 (unchanged) | |
| **Westpac Australia** | AUD→FJD | The page lists FJD as a supported currency, with no rate in the raw HTML. Not traced | 3 (unchanged) | |
| **NZ-origin to Tonga** | NZD→TOP | Three now reach it: **BNZ** (Tier 1), **OrbitRemit** (Tier 2) and **Wise** (Tier 2, own row only) | | Kiwibank was not re-checked (Round 3 hard stop) |

**Recommendation: build two.**

1. **OrbitRemit AUD→FJD**, with the **Reserve Bank of Fiji** as its benchmark. You asked for
   this one. It reuses the proven OrbitRemit parser, and the RBF homepage is the only public
   FJD benchmark found. The RBF piece is a benchmark connector, and without it no FJD cost_pct
   can be computed. I'd count "OrbitRemit Fiji + its benchmark" as build one.
2. **BNZ NZD→TOP (Tier 1, `published_tariff`).** It is the most boring candidate:
   server-rendered, no script, a public fee schedule, and it serves the NZ→Tonga corridor the
   project started with. **ANZ Australia** is the close alternative. It would be the first
   real `client_api` connector, its JSONP feed is clean, and it covers AUD→FJD/TOP/WST, but its
   fee table can't be dated. **Wise** comes third: its own quote is usable, but it sits beside
   competitors' quotes that must never be touched, and the amount is fixed at 1,000.

**Not proposed:** adding OrbitRemit NZD→TOP to the same connector. The page shape is the same,
so it would cost little, but it is a corridor expansion you didn't ask for.

### 3.2 Rows from the local runs (2026-12-10)

All runs were local, appended to `store/observations/2026-12.csv` through the normal collector.
Full tables: `scratch/round-08/run1-rows.txt` (RBF + OrbitRemit FJD), `run2-rows.txt` (NRBT +
BNZ), `run3-rows.txt` (the NZD→TOP comparison).

| Connector | Corridor | Key values |
|---|---|---|
| `benchmarks.rbf` | AUD→FJD, NZD→FJD | 1.52648 and 1.25849 FJD per unit, dated 2026-12-10 |
| `orbitremit.aud_fjd` | AUD→FJD | 8 rows, A$5 to A$5,000. A$500 → FJ$760.50 (1.521); A$1,000 → FJ$1,504.30; fee not stated |
| `benchmarks.nrbt` | NZD→TOP, AUD→TOP | 1.344086 and 1.615248 TOP per unit, "Last Updated: 10 December 2026" |
| `bnz` | NZD→TOP | TT sell 1.2295; NZ$200 → T$245.90, 500 → 614.75, 1,000 → 1,229.50; fee 0.0; **cost_pct 8.53%** against same-day NRBT (not carried forward) |
| `orbitremit.nzd_top` | NZD→TOP | v0.1.1: 9 rows. 1.3002 up to NZ$500 (new-customer promotion), 1.2693 at 1,000, 1.2445 at 5,000, 1.2414 at 10,000; fee not stated, so cost not computed |

`validate --strict` reports all rows valid after every run; the full test suite passes (107).

### 3.3 The first live comparison: one corridor, a bank and a specialist, one benchmark

NZD→TOP now has BNZ (Tier 1, reconstructed) and OrbitRemit (Tier 2, public quote) against the
same NRBT NZD rate on the same day. **What can be said:**

- BNZ's whole cost is in its rate: its fee is zero, and its total cost is 8.53% at every
  amount. A zero fee is not a low cost (CLAUDE.md §6.3).
- OrbitRemit's quoted rate sits 3.26% below the benchmark up to NZ$500 and 5.57% below at
  NZ$1,000. The NZ$500-and-under rate is a new-customer promotion; larger amounts blend
  promotional and standard rates.

**What cannot be said:** that OrbitRemit is cheaper overall. Its page states no fee, so its
total cost cannot be closed, and a rate gap is not a total cost. The site shows OrbitRemit's
rate on the rate chart and leaves it off the cost chart with the reason. Nor is either a
statement about the market: one day, two providers, and BNZ's figure is reconstructed from a
published table, not a quote a customer was given.

### 3.4 Smaller findings

- **NRBT `source_last_updated` is not ISO.** Live NRBT rows store the bank's own words ("10
  December 2026") where the schema says `date-time`. `jsonschema` does not enforce `format` by
  default, so the validator passes it. It is not changed here (it is a connector change, and
  stored rows are append-only); proposed for its own PR, with the validator then enforcing the
  format.
- **Day alignment across time zones.** BNZ's effective time (00:57 on 11 December, NZ time) and
  NRBT's latest published date (10 December) were matched because the cost lookup keys on the
  UTC date of collection, while BNZ's own stated time was already the next calendar day in
  New Zealand. "Same day" therefore depends on which clock is used. It is flagged here, not changed; any change belongs in
  METHODOLOGY with a version bump.
- **The 2026-12 file holds two `orbitremit.nzd_top` runs on one day** (v0.1.0 and v0.1.1). Both
  are kept. The site's "latest" picks the newest row for each provider, corridor and amount.

### 3.5 Still open

- **Outage O1 is closed.** While pushing, the pull brought in the scheduled collector's own
  commit (`907e565`): run `run-20261210T080425Z-dd5bd35d`, created 2026-12-10T08:04:07Z,
  collected 8 OrbitRemit and 2 NRBT rows, all observed. The fixed workflow works unattended.
  The last empty run was created 2026-12-09T04:00:07Z, recorded as the 2026-12-08 19:00 UTC
  slot (GitHub fires the daily cron hours late; evidence archived under
  `scratch/round-08/github-api/`, two unauthenticated requests). `docs/collection-outages.csv`
  and CLAIMS H1 are updated. That run predates this round's connectors, so the new connectors
  have not yet run on the schedule; the next scheduled run is their first.
- **The merge.** The scheduled run and this round's local runs had both created
  `store/observations/2026-12.csv`. The merge (`0238d9f`) keeps every row of both, in
  collection order: the scheduled run's 10 rows widened to schema v0.5 by `collect.store`'s
  own header migration (four trailing nulls, no value changed), then the 32 local rows
  byte-for-byte. `validate --strict`: 6,265 rows valid.
- **Next round (recorded, not built):** Wise (its own quote at 1,000 only, never the competitor
  quotes on the same page) and ANZ Australia (`client_api`; fee table undated). See
  PROVIDERS.md, "Next round".
- Pages remains off. The site is built from the store but not deployed.
