# Round 11 plan: Samoa (WST)

**APPROVED by the maintainer 2026-12-14**, with the §3 answers recorded there. Triage proceeds now; building waits for the first scheduled run to show `wise.*` and `anz_au` green.

Drafted 2026-12-14. Nothing in this plan has been fetched yet. Everything below comes from files
already in the repository.

**Why Samoa:** CLAIMS B13 (VERIFIED) gives NZ→Samoa at 13% and AU→Samoa at 11% of Send Money
Pacific comparisons, August 2021 to May 2023. These are the second and third most-used corridors,
after AU→Fiji. Maintainer decision 2026-12-13: Samoa comes next, together with its benchmark.

**Governing rule for the round: no WST row is collected without a benchmark.** No WST provider
connector is registered in `collect/run.py` until the Central Bank of Samoa (CBS) benchmark
connector is registered **in the same push or an earlier one**, and has produced at least one
`observed` row from GitHub Actions. If CBS can't be collected, no WST provider is built this
round: the round stops at triage, and the gap is recorded.

---

## 0. Precondition: nothing existing is red

CLAUDE.md §4 says not to expand coverage while anything existing is red. Before step 2 starts:

- The first scheduled run since fd605a7 must have run `wise.aud_fjd`, `wise.nzd_top` and `anz_au`
  green. A watcher is running for that run, and its result goes to
  `scratch/round-10/scheduled-vs-manual.md` and CLAIMS I10.
- If any of the three is red, I repair it under §4.1 first, and Round 11 waits.

Triage (step 1) only reads public pages and changes no code. It can proceed regardless.

## 1. Triage: raw fetches, same rules as NRBT and RBF

I'll use one script, `scratch/round-11/fetch.py`, adapted from Round 10. It checks robots.txt
first, sends the honest collector User-Agent with its contact URL, and makes one GET per URL at a
courteous interval. Every response is saved with its headers and sha256 under
`scratch/round-11/triage/<source>/`. Nothing goes in `archive/` or `store/`. It won't send a key,
token or session, won't run a browser, and won't retry through a challenge.

### 1a. Central Bank of Samoa: the main question

What's on record now: PROVIDERS.md row "Central Bank of Samoa". That evidence is a
`webfetch_summary` only, from 2026-09-09. It says there's an HTML table and a downloadable `.xlsx`
whose filename seems to carry the publication date, that history exists but its depth is
unknown, and that `robots.txt` returned 404. METHODOLOGY §2.3 already records that the file's name
shifts.

Questions the raw fetch must answer, each with archived evidence:

1. **Robots.** Is it still 404, or is there now a file? If it disallows the rates page or the
   file path, CBS is unobservable, and the round stops here.
2. **Is the daily rate server-rendered?** Is the table in the page's own HTML (that would be
   `published_tariff`-like), loaded from a JSON endpoint the page itself calls (`client_api`,
   allowed under §1.5 if it needs no key and robots allows it), or only in the `.xlsx`?
3. **What the published figure is.** Buy, sell or mid; which way round it's quoted (WST per AUD,
   or AUD per WST); AUD and NZD both present; the stated date and any time; which days it is
   published; whether it is labelled as indicative or official. I'll quote the bank's own words
   for CLAIMS.
4. **The xlsx filename.** It must be discovered from a link on the page, never guessed from a
   pattern. I'll fetch the page on **two different business days** (one fetch each). That
   confirms whether the filename changes with each publication, rather than taking the September
   summary's inference as fact. If the daily rate is in the HTML, the connector reads the HTML
   and the file matters only for history.
5. **History for a backfill.** Does the file, or any other public file, give a daily series for
   AUD and NZD? How far back does it go, and is it consistent with the daily page on the
   overlapping dates? Context: the store has **no WST rows of any kind**, and the 2023 audit
   imported only Tonga corridors (`collect/ingest_2023_audit.py`: AUSTON, NZTON; Samoa wasn't
   audited). So a backfill wouldn't price any existing observation. It would only give Over time
   a benchmark line before collection began. I'll assess it and report it, but I'll recommend
   whether to import it rather than doing so. Any import would be a separate, manually run
   one-off like `collect/backfill_nrbt_historical.py`, in its own round.

### 1b. ANZ (Australia), AUD→WST: no new fetch needed

Both of ANZ's sources are already archived on every run. The committed 13 December fixtures
already show:

- the feed has `"WST": {"unit": "TALA", "country": "SAMOA", "ttbuy": 1.9021, "ttsel": 1.7194, …}`;
- `fx.js` lists `samoa` with `wst` among its allowed currencies, and `parse_fees(…, "samoa",
  "WST")` returns a transfer fee of 0 and a correspondent fee of 0. I checked this locally on
  2026-12-14.

The only triage left is to confirm the same in the run-day archive when the round starts.

### 1c. OrbitRemit, AUD→WST and NZD→WST

- Round 8 (`reports/08-expansion.md` §3) found that `/currency-converter/nzd-to-wst` exists.
  `/currency-converter/aud-to-wst` hasn't been checked.
- I'll fetch both, and check that each serves the same comparison table as the existing
  `orbitremit.*` connectors, with the same new-customer wording. Round 8 found the promotion's
  size varies by corridor, so it must be parsed per page, never assumed.
- I'll also fetch the per-country fee page, presumably `https://www.orbitremit.com/samoa` by
  analogy with `/tonga` and `/fiji` in `fee_statement.py`. That URL is a guess to test, not a fact:
  if it doesn't exist, Samoa's fee is unknown and the cost is `fee_unknown`, exactly as for the
  existing corridors where it's missing.

### 1d. Wise, AUD→WST and NZD→WST

- I'll fetch `https://wise.com/au/currency-converter/aud-to-wst-rate` and
  `https://wise.com/nz/currency-converter/nzd-to-wst-rate`.
- Each must meet I11's conditions: a `comparisonTable` with `sendAmount` 1000, exactly one
  `alias: "wise"` quote, and arithmetic that ties up.
- WST appears in the currency list of an archived Wise page. That only shows Wise lists the
  currency. It doesn't show a corridor page with Wise's own quote. If Wise's quote is absent,
  that is a `no_service` or unobservable finding, recorded as such.

**Triage ends with a short report to the maintainer, and the round stops there for approval.**

## 2. Build, after approval of the triage. Each step is its own push under §4

Order:

1. **CBS benchmark connector** (`collect/benchmarks/cbs/`). It follows the NRBT and RBF pattern:
   the published rate is stored as observed, and the direction is converted only as NRBT and RBF
   do now. It has golden tests on two days' fixtures, and filename discovery from the page link,
   with a test that a changed filename is followed and a missing link gives an error row.
   - Plus: in `normalise/reference/cost.py`, add `"WST": ("cbs", "Central Bank of Samoa")` to
     `BENCHMARK_BY_DESTINATION`, with tests.
   - Plus: the source-freshness check covers it automatically, since it is under `benchmarks.`.
2. **One scheduled or manual run** must show `benchmarks.cbs` observed from GitHub Actions. If it
   is unreachable from the cloud, as BNZ was, stop. The benchmark is Tier 3, and no WST
   provider is built.
3. **ANZ AUD→WST:** add `"WST": ("WSM", "samoa")` to `anz_au`'s `CORRIDORS`, plus a fixture test.
   Amounts stay at 200, 500 and 1,000.
4. **OrbitRemit and Wise WST connectors**, for whichever triage confirms. Each is a thin wrapper
   like the existing `aud_fjd` and `nzd_top` modules.
5. **Site** (separate push):
   - a Samoa option where Over time and Latest offer Fiji and Tonga;
   - the CBS benchmark note in `site/common.js` alongside RBF's start date;
   - a `cbs` entry in `BENCH_SHORT`;
   - checked in a local render only. Pages stays off, and `site.yml` is not run (maintainer
     decision 2026-12-14).
6. `reports/11-samoa.md`.

## 3. Decisions the maintainer is asked to make now

**Answers, 2026-12-14:**
1. No METHODOLOGY bump unless triage finds CBS publishes a different kind of rate. **Specific
   case: if CBS publishes only buy and sell, without a mid, computing a midpoint ourselves is a
   new definition and does need a bump.** The triage must say which case applies.
2. Yes: fetch the CBS page on two business days to confirm the filename pattern.
3. Yes: both AUD→WST and NZD→WST wherever a built provider serves them. NZ→Samoa is the larger
   corridor (B13: 13% vs 11%) and ANZ (Australia) cannot cover it, so **OrbitRemit's and Wise's
   NZD→WST pages are a priority check, not a side item.** If no observable provider serves
   NZD→WST, record that plainly.

*The questions as put:*

1. **Is a METHODOLOGY version bump needed for a third benchmark source?** §2.3 already adopts "the
   same primary source … for the other five central banks as connectors are built", and names
   Samoa's filename caveat. My reading is that **adding CBS is covered by §2.3 as written, and no
   bump is needed**. But §2.3 also says which bank was "the first source built". If anything CBS
   publishes differs in kind (a mid rate where NRBT and RBF give sell, or a weekly rather than
   daily cadence), the triage report will flag it. That would need a version bump and a
   CHANGELOG note under CLAUDE.md §1.6. Approve this reading, or require a bump anyway.
2. **The two-business-day filename check.** It means triage spans two days, with one extra GET to
   CBS. Approve, or accept one fetch and leave the filename behaviour as an open caveat that the
   connector's tests handle either way.
3. **Scope of origins.** I propose both AUD→WST and NZD→WST wherever a built provider serves them,
   since B13 ranks NZ→Samoa above AU→Samoa. ANZ (Australia) only covers AUD. No NZ bank is
   collectable now: BNZ is Tier 3 and ANZ (New Zealand) is BLOCKED.

## 4. Explicitly not in this round

- No other Samoa provider that isn't already built. That includes Samoa Money Transfer, IMEX,
  Rocket Remit, Pacific Ezy, Remitly and WorldRemit (PROVIDERS.md). CLAUDE.md §4 says not to add
  providers to look comprehensive.
- No CBS historical import, which is assessed only (§1a.5).
- No Wise amounts other than 1,000 (report 10 §5.4).
- No cross-provider comparison panel (report 10 §5.3, until a fortnight of scheduled runs).
- No deployment.

## 5. After Round 11: its own change (maintainer decision 2026-12-14)

**Record the final URL after redirects in the archive metadata, for every connector, going
forward only.** A redirect to a different locale can change a price, and today it is invisible
unless the page happens to state its own canonical URL. Found in Round 11 triage: Wise serves its
NZ converter URLs its US-locale page (CLAIMS I11). `wise.nzd_top` 0.1.1 discloses it from the
page's canonical link, as a stopgap.

- Scope: `collect/archive.py`, recording the response's final URL (and, if cheap, the redirect
  chain) alongside the requested URL in each newly archived record, plus tests.
- Going forward only. Existing archived files are never rewritten (CLAUDE.md §1.3). Records
  written before the change simply lack the field, and nothing may infer it for them.
- Its own plan, approval and push, after Round 11. To be listed in `reports/11-samoa.md` §10.
