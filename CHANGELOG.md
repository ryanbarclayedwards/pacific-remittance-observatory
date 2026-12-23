# Changelog

## Unreleased

- **A fee charged on top of the amount sent is counted in `cost_pct`** (maintainer decision
  2026-12-23, Round 14; `docs/METHODOLOGY.md` v0.15 → v0.16 §2.2). Only where
  `amount_sent_includes_fee` is false (stated by the source): the fee is added to the implicit
  cost, at the benchmark rate if it is in the sending currency and as is if in the receiving
  currency. This is the World Bank RPW convention: fee + exchange-rate margin, as a share of the
  amount sent (CLAIMS I15). A fee in an unstated or third currency gives the new `cost_status`
  `fee_currency_unknown`, with no cost. `normalise/reference/cost.py` adds
  `cost_pct_fee_on_top()`; `cost_pct_value()`, Round 4's arithmetic, is unchanged.
  **Migration:** none. No stored row has `amount_sent_includes_fee = false`, so all 2,044 cost
  results were recomputed identical in every column, and Round 4's pinned figures did not move.
  The 2023 audit's 617 rows with a fee are listed in
  `scratch/round-14/audit-2023-fee-convention.csv`. The audit does not say whether each fee was
  deducted or added, so they stay null. The schema does not change.
- **`rendered_quote`: quotes read from public calculators in an automated browser**
  (maintainer decision 2026-12-21, Round 14; `CLAUDE.md` v2.2 → v2.3 §1.5, §3 and §4;
  `docs/METHODOLOGY.md` v0.14 → v0.15 §3; `schema/observation.schema.json` v0.7 → v0.8). The
  schema adds `rendered_quote` to the `collection_method` enum; nothing else changes. The rule:
  a headless browser may render a provider's public page and read the price its own
  calculator shows, as any visitor would; logins, accounts, CAPTCHAs, challenge pages, stealth,
  a disguised user agent, ignoring robots.txt and retrying past a block stay forbidden. Where
  the price arrives in a network response, that response is the archived evidence. No connector
  uses the method yet. **Migration:** none. Additive enum value; every existing row stays valid
  and unchanged.
- **Benchmark quality flag, going forward only** (maintainer decision 2026-12-16;
  `docs/METHODOLOGY.md` v0.13 → v0.14 §2.3; `schema/observation.schema.json` v0.6 → v0.7). The
  schema appends `benchmark_quality_flag` (boolean or null). `collect/benchmark_quality.py`
  checks each page the three benchmark connectors collect (`benchmarks.nrbt` 0.2.0 → 0.3.0,
  `benchmarks.rbf` 0.1.0 → 0.2.0, `benchmarks.cbs` 0.1.0 → 0.2.0): a rate that moved 3% or
  more from the bank's last unflagged published day while every other currency it publishes
  moved under 1% is flagged, with one sentence in `status_detail`; beyond 7 calendar days, or
  with no earlier day stored, it is not checkable (null, with the reason). The rate is never
  corrected or excluded. `normalise/reference/cost.py` and `scenarios.py` add
  `benchmark_quality_flag`, copied from the matched benchmark row; `cost_pct` and `cost_status`
  are unchanged (recomputed 2026-12-17: all 1,714 cost and 224 scenario results identical in
  every existing column). `collect/report_failures.py` opens an issue for a flagged row without
  turning the run red. **Migration:** additive. Existing rows stay valid with the new field
  empty, meaning *not checked*; month files gain one trailing column on their next append.
- **`docs/METHODOLOGY.md` v0.12 → v0.13 (§2.3): the benchmark day as a driver of cost
  changes.** Records that between consecutive NRBT days (10 and 11 December 2026) the
  benchmark alone moved OrbitRemit's new-customer cost to Tonga by 0.64–0.85 percentage points,
  more than Round 4's 0.44-point gap between benchmark sources, and that a day-to-day change in
  cost can come from the benchmark, not the provider (CLAIMS I9). The Over time page says the
  same beside its total-cost chart. **Migration:** none. Documentation only; no definition,
  derived figure or stored row changes.
- **OrbitRemit fee statement, recorded and not applied** (maintainer decision 2026-12-11,
  option A). `schema/observation.schema.json` v0.5 → v0.6 appends `fee_statement`,
  `fee_statement_source_url`, `fee_statement_raw_payload_sha256` and
  `fee_statement_raw_payload_path`. `normalise.validate` requires the statement's artefact to
  resolve, like the fee's. The three OrbitRemit connectors (`orbitremit` 0.2.1 → 0.3.0,
  `orbitremit.aud_fjd` and `orbitremit.nzd_top` 0.1.1 → 0.2.0) archive the corridor's
  country page (`/tonga`, `/fiji`) on every run and store its FAQ fee answer and first-transfer
  footnote verbatim. `fee` stays null. A failed country page leaves the statement null with
  the reason and never stops the rate rows. **Migration:** additive. Existing rows stay valid
  with the new fields empty, and month files gain four trailing columns on their next append.
- **Labelled scenarios** (`normalise/reference/scenarios.py`, METHODOLOGY v0.11 → v0.12 §2.5):
  "OrbitRemit, new customer, first transfer, paid by bank transfer or PayID" (published rate,
  fee 0, from the archived statement). It is derived only and never stored, and only for rows
  that carry an archived statement. No returning-customer scenario: no page states the rate
  such a customer gets (CLAIMS I6). `site/prep.sh` builds `scenarios.csv`, and Latest prices
  shows the statement verbatim, explains why OrbitRemit's total cost is not shown, and shows
  the scenario beside BNZ. **Migration:** none for stored data.
- **`docs/METHODOLOGY.md` v0.10 → v0.11: change of definition (§2.3).** A quote is compared
  with the most recent benchmark rate published at or before its `collected_at`, no longer
  the rate for the UTC date of `collected_at`. A date-only rate counts as published from its
  first sighting in the store, capped at the end of its stated date in the publisher's zone.
  The 2023 audit (dates, not instants) keeps date matching, flagged. Two different rates for
  one date give no benchmark (CLAIMS H6). `collect.benchmark_lookup.resolve_benchmark_rate`
  is extended (a timezone-aware `datetime` takes the time path; a `date` takes the unchanged
  date path), and `load_published_rates_from_store(basis="time")` builds the lookup from each
  rate's *stated* date. Before this, live NRBT rates were filed under the UTC date we
  collected them, which differed from NRBT's own date in 14 of 56 live rows.
  `normalise.reference.cost` adds `benchmark_match_basis` and `benchmark_available_from` to its
  output and keeps the old rule as `--match utc-date`. **Migration:** derived figures only; no
  stored row changes. Recomputed on 2026-12-11: 0 of 1,191 cost figures change in value; BNZ's
  3 are now flagged as one day old (`reports/09-fees-timing.md`).
- **`normalise.validate` enforces date-time, and refuses to run if it cannot** (Round 9). The
  schema's four `"format": "date-time"` fields were never checked: jsonschema checks formats
  only with a format checker and, for date-time, the optional `rfc3339-validator` package, and
  neither was in place. "10 December 2026" passed. The validator now builds its schema
  validator with a format checker, and self-tests every format the schema uses before reading
  any row: a known-good value must pass and known-bad values must fail. If any check cannot run, it
  prints "VALIDATOR CANNOT RUN" and exits 2. `rfc3339-validator==0.1.4` (and its dependency
  `six==1.17.0`) are pinned. Connector tests now validate with the same checker. 54 stored
  values fail the format: they are kept and exempted by exact ID and value
  (`normalise/format_exemptions.csv`, CLAIMS H5). **Migration:** none; no stored value changes.
- `benchmarks.nrbt` 0.1.0 → 0.2.0: `source_last_updated` is ISO 8601 (00:00 Tonga time on the
  stated date) instead of the page's text, which moves to `status_detail`. An unparseable
  date is null with the reason. `docs/METHODOLOGY.md` v0.9 → v0.10 (§4) documents the
  convention. **Migration:** earlier NRBT rows keep the text form; a reader must accept both
  for rows with `connector_version` 0.1.0.
- OrbitRemit connectors: the hoisted-row pattern accepts hexadecimal chunk ids (React numbers
  its chunks in hex). `orbitremit.nzd_top`'s first run dropped its NZ$10,000 row because of
  this (CLAIMS H4). Versions: `orbitremit` 0.2.0 → 0.2.1, `orbitremit.aud_fjd` and
  `orbitremit.nzd_top` 0.1.0 → 0.1.1. No stored row changes.
- `schema/observation.schema.json` v0.4 → v0.5: four nullable fields at the end of the list,
  for a fee read from a different page than the rate (first used by BNZ, whose rates and fee
  schedule are separate pages). `fee_schedule_date` is the schedule's own stated date, null
  when it states none (never the fetch date). `fee_source_url`, `fee_raw_payload_sha256` and
  `fee_raw_payload_path` trace the fee to its own archived artefact. `normalise.validate` now
  requires that artefact to resolve, exactly like `raw_payload_sha256` (CLAUDE.md §1.2, §5).
  **Migration:** additive. Existing rows stay valid with the new fields empty. A month file
  gains the four trailing columns the next time a row is appended to it, via
  `collect/store.py`'s existing header-widening (no existing value changes).
- `docs/METHODOLOGY.md` v0.8 → v0.9: §8's takedown procedure filled in (maintainer decision
  2026-12-10). The `[CONTACT]` placeholder becomes "open an issue on the GitHub repository";
  no email address is published. README updated to match. **Migration:** none; no data or
  field changes.
- **Challenge detector** (`collect/archive.py`): it no longer treats the mere presence of a
  bot-management script (`/_Incapsula_Resource`) as a challenge, which had flagged ANZ
  Australia's real rates page as blocked. A challenge is now judged from the response itself:
  a visible challenge phrase, or a refusal status (403/429) with a bot-management script and
  none of the content the connector expects. Connectors pass their expected content (NRBT:
  "Last Updated:"; OrbitRemit: its streaming payload). The real ANZ page is a negative
  fixture, and the Round 2 ANZ NZ Incapsula challenge is still a positive one. No stored row
  is affected: no past run was ever flagged by that marker alone.
- `schema/observation.schema.json` v0.3 → v0.4: `collection_method` gains `client_api`
  (already defined by METHODOLOGY v0.3 and CLAUDE.md §3, but missing from the enum, so any
  `client_api` connector would have failed validation; found by the site's data dictionary,
  `reports/07-site.md` §3.10). The field's description now defines all four values. `$id`
  moves from a devpolicy.org URL to the repository. **Migration:** none needed. The change is
  additive: every existing row stays valid and no stored row changes.
- **Licence added** (`LICENSE`, maintainer decision 2026-12-10): code MIT; observations, derived
  data, schema and documentation CC BY 4.0; holder Ryan Barclay Edwards. `archive/` (and
  third-party content kept as evidence or test fixtures) holds copies of third-party pages,
  is not covered, and is retained for verification only. Also reflected in `README.md`,
  `CITATION.cff` and the site's Data page.
- **Attribution (maintainer decision, 2026-12-10).** The Pacific Remittance Observatory is a
  personal project of Ryan Barclay Edwards. It is not a Development Policy Centre or ANU
  product. Changed: `README.md`, `CLAUDE.md` (v2.1: ownership line, the §1.5 liability
  wording, §2.2/§2.3 front end), `CITATION.cff` (no affiliation), the site's footer, Home and
  citation, and the collector's User-Agent (`collect/archive.py`). The User-Agent sent to every
  source now reads `PacificRemittanceObservatory/0.2
  (+https://github.com/ryanbarclayedwards/pacific-remittance-observatory)`, which also supplies
  the contact URL CLAUDE.md §1.5 requires; it previously named the Development Policy Centre
  and ANU. The collector's commit identity keeps the name `pro-collector` but now uses GitHub's
  Actions bot no-reply address instead of a devpolicy.org address. Citation:
  Edwards, Ryan Barclay (2026). *Pacific Remittance Observatory* [dataset].
  https://github.com/ryanbarclayedwards/pacific-remittance-observatory.
  **Not changed, deliberately:** past reports (`reports/01`–`07`) and `SPRINT-01.md`, which are
  the historical record; the stored value `source_system = devpolicy_manual_audit` on the 2023
  audit rows (append-only data; it correctly names where that audit came from); and CLAIMS §C,
  which describes the 2023 audit as the published Devpolicy research it was.
- `docs/METHODOLOGY.md` v0.7 → v0.8: §4 gains "Collection outages". A period when the
  collector wrote nothing is an outage, not a period without prices. Outages are listed in the
  new `docs/collection-outages.csv` and are never interpolated or bridged in the store, a
  release or the website. First entry O1: 2026-10-03 until collection resumed. No schema
  change; no stored row changes. See `reports/07-site.md`.
- `requirements.txt` pinned exactly; `collect/run.py` isolates connector imports;
  `collect/report_failures.py` became a health gate that opens issues and fails the run red;
  CI runs pytest (`tests.yml`, and inside `collect.yml`); `alert-selftest.yml` added. No
  change to any data contract. See `reports/07-site.md` §3.5.
- `docs/METHODOLOGY.md` v0.6 → v0.7: §4 (freshness) documents collection-cadence drift —
  GitHub Actions' scheduled trigger is best-effort, confirmed by the collector's first
  scheduled run landing 2h26m after its 19:00 UTC cron target. `collected_at` is the only
  trustworthy record of when an observation happened; nothing downstream should assume a
  fixed daily collection time. `CLAIMS.md` gains G7 recording the measurement. See
  `reports/06-live.md`.
- `collect/ingest_2023_audit.py`: `HM_DS_DATA` is no longer a hardcoded absolute path from one
  machine. It now defaults to `~/Desktop/hm-ds/Data` (via `Path.home()`, so no username is
  baked in) and can be overridden with the `HM_DS_DATA_PATH` environment variable. There's no
  reason for committed code to carry an absolute path from one machine. `reports/04-historical.md`
  is left as-is despite containing the same absolute path — reports are a historical record of
  what was actually run and shouldn't be rewritten to look tidier than they were.
- `docs/outreach-emails.md` removed from the repository and rewritten out of git history
  (`git-filter-repo`) before the first public push. It named a real individual alongside
  internal negotiating strategy about him — content with ongoing value to the maintainer, but
  that must never be in a public repository. Full content preserved outside the repo tree
  first. `.gitignore` now excludes `docs/outreach-emails.md` and `docs/private/`. See
  `docs/PRE-PUBLICATION-CHECK.md`, added the same round so this is a repeatable procedure
  rather than a one-off. `reports/06-live.md`.
- `docs/METHODOLOGY.md` v0.5 → v0.6: new §8 decides archive publication — `archive/` is
  published in full alongside `store/` and every release, with reasoning (factual rate data;
  reproducibility requires the raw bytes; standard practice for a research web archive) and a
  takedown contact for a specific-file objection. `README.md` gains a corresponding
  public-facing "What's in `archive/`" statement. Maintainer decision, `reports/06-live.md`.
- `schema/observation.schema.json` v0.2 → v0.3: adds `benchmark_is_carried_forward` (boolean,
  nullable) and `benchmark_age_days` (integer, nullable). Round 4's 2023-audit ingestion found
  34% of provider observations (408/1,188) had no same-day NRBT benchmark, all on weekends or
  AU/NZ public holidays. `CLAUDE.md` §1.1 gained a matching, explicitly flagged exception: a
  *benchmark* (never a provider's own quote) may carry the last published business day's rate
  forward, always marked as such. `docs/METHODOLOGY.md` v0.4 → v0.5 documents the policy and,
  separately, resolves E2 (fee-inclusion is per-observation, never inferred) and records the
  benchmark-sensitivity finding (benchmark choice moves cost levels ~0.44pp on average, leaves
  rankings 99.8% undisturbed) as a quantified property. `CLAIMS.md` E2 marked resolved. See
  `reports/05-live.md`.
- `schema/observation.schema.json` v0.1 → v0.2: adds `rate_is_promotional` (boolean, nullable)
  and `promotion_detail` (string, nullable). Round 3 built a connector against a provider rate
  that turned out to be a new-customer promotional rate with no schema field to flag it as such
  — the schema had `fee_is_promotional` but nothing for a promotional *rate*, which is where
  that specific distortion actually lived. Existing rows affected by the gap are re-emitted as
  new observations with `supersedes`, never edited in place. See `reports/04-historical.md`.
- `docs/METHODOLOGY.md` v0.3 → v0.4: §2.3 documents NRBT's published MID rate as the midpoint
  of the bank's own dealing spread (BUY/SELL), not an interbank mid-market rate — a known
  limitation, and the reason the secondary (best-observed-provider-rate) benchmark stays
  load-bearing rather than optional. Round 4 correction after Round 3 treated a benchmark
  comparison as more authoritative than the underlying rate supports. See
  `reports/04-historical.md`.
- `docs/METHODOLOGY.md` v0.2 → v0.3: §3's collection-method taxonomy gains `client_api` —
  a Tier 1 quote reconstructed from a public JSON/XHR endpoint the page's own client-side
  script calls, rather than from server-rendered HTML (`published_tariff`). Matching revision
  in `CLAUDE.md` §3: Tier 1 is now defined by reachability ("a plain HTTP client can retrieve
  the number without defeating anything"), not by markup shape — Round 2 found most bank rate
  pages are client-rendered, which made the old markup-based definition rarer than intended
  without the data being any less publicly reachable. `CLAUDE.md` §1.5 gained a matching
  "what is and is not a workaround" clarification: calling a page's own public API endpoint
  is not a workaround; clearing a challenge, spoofing identity, or using an extracted
  credential is. See `reports/02-connectors.md` §10 (Options) and the maintainer's ruling that
  opened Round 3.
- `docs/METHODOLOGY.md` v0.1 → v0.2: §2.3 (E1, the benchmark rate) decided and rewritten.
  Receiving-country central bank adopted as the primary benchmark; best-observed-provider-rate
  retained as a secondary, dependency-free check from the first collection run. National
  Reserve Bank of Tonga is the first benchmark source built. No other section changed; the
  document stays draft overall. See `CLAIMS.md` E1 and `reports/01-triage.md` §5.4 for the
  scoping this decision was made against.
- First real observation collected: National Reserve Bank of Tonga, NZD→TOP benchmark rate,
  2026-09-09 (`reports/02-connectors.md`). Repository scaffold no longer describes the current
  state accurately as of that commit.
