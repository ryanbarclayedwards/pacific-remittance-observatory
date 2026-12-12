# Round 9 — findings so far and plan (for approval; nothing in the code or data has changed)

Written 2026-12-10 ~21:15 UTC (2026-12-11 in Australia and New Zealand). Evidence for item 1 is
under `scratch/round-09/triage/orbitremit/`: each body is saved with its headers and sha256, and
each request is logged in `scratch/round-09/triage/log.tsv`. The helper,
`scratch/round-09/fetch.py`, is Round 8's `triage.py`: robots.txt is read first, then one plain
GET with the collector's honest User-Agent, with no cookies, no retries and at least 3 s between
requests to the same host. The fee sentences pulled from those pages are in
`scratch/round-09/orbitremit-fee-statements.txt`.

---

## Item 1: OrbitRemit's fee (what I found, before touching the connector)

### What the public site says (fetched 2026-12-10, 21:03–21:04 UTC)

| Page | HTTP | sha256 (first 12) | Verbatim |
|---|---|---|---|
| `/tonga`, FAQ "How much does it cost to send money to Tonga?" | 200 | d37e06ab1a17 | "Sending TOP from Australia or New Zealand with OrbitRemit costs just $4 per transaction, and transfers over $10,000 are fee-free. All fees and the exchange rate are shown upfront before you confirm, so there are no surprises." |
| `/fiji`, FAQ "How much does it cost to send money to Fiji?" | 200 | de971833cdcc | "Sending FJD from Australia or New Zealand with OrbitRemit costs just $1 per transaction, and transfers over $10,000 are fee-free. …" |
| Home page (where `/pricing` redirects), FAQ "What are the fees?" | 200 | acbd78df3a62 | "Your first transfer is fee-free. After that, fees start from $0 depending on the destination and payment method. You see the exchange rate and fee before you confirm." |
| Home page, footnote 1 | 200 | acbd78df3a62 | "The fee-free promotion is valid on your first transfer only and applies when you pay via bank transfer or PayID. Subsequent transfers may attract a fee depending on destination, payment method and transfer amount. All applicable fees are shown in the calculator before you confirm." |
| `/legal/terms-of-use` ("last updated on 17 September 2026") | 200 | 58d182a24f5d | "We charge a Transfer fee for each Transfer. You can see our current fees on our Pricing page on our website." Also: "New customers are eligible for $0 transfer fees on their first transaction." |
| `/fees` | 404 | 8ed68406f121 | (does not exist) |
| `/pricing` | 200 → `/` | acbd78df3a62 | **The "Pricing page" the terms refer to does not exist:** it redirects to the home page, which gives only "from $0". |
| `/legal/campaigns/promo-rates` | 200 | 0100d5b1145f | "The Effective Rate will be the blended average of the Promo Rate (applied to the first $500 AUD/NZD) and the Standard Rate (applied to the remaining amount)" |
| `support.orbitremit.com/hc/en-us` (help centre) | **403** | e4f9ed689a93 | Bot challenge ("Enable JavaScript and cookies to continue"). **Hard stop.** Not retried and no workaround attempted (§1.5). |
| `/currency-converter/*` (the connectors' own pages) | n/a | n/a | No fee amount (Round 8; re-checked against today's archived payloads). |

Robots.txt for www.orbitremit.com allows all of these paths; only `/api/`, `/amplifier` and the
promo landing paths are disallowed.

### So a fee is published, but not in a form I can attach to the existing rows

The fee is not "published nowhere". A per-corridor figure exists, but four problems stop me
turning it into `fee = 4` mechanically:

1. **The currency is not stated.** "$4 … from Australia or New Zealand" could mean A$4 from
   Australia and NZ$4 from New Zealand, or a single currency. Reading it as the sending
   currency is the natural reading, but it is still an inference.
2. **It does not say which payment method it applies to.** The home page says fees depend on
   "destination and payment method"; the country page gives one figure with no method.
3. **It is a different customer from the one the rates describe. This is the main problem.**
   The converter pages' rates are **new-customer** rates. Up to $500 the promotional rate
   applies, and above that a blend of the promotional and standard rates ("promotional rates
   displayed above apply to new customers only"). A new customer's first transfer is
   **fee-free** when paid by bank transfer or PayID. The $4 is what a returning customer pays,
   and a returning customer does not get those rates. Putting $4 on a converter row would
   create a price that no customer actually pays. That is CLAUDE.md §6.4 (mixing without
   flags) in a new form.
4. **It has no date.** The country pages carry `dateModified: 2026-12-10` in their structured
   data, but that is very probably the site's build date, not a fee effective date (a
   confidence flag). `fee_schedule_date` would be null, as for BNZ.

"Over $10,000" is clear enough: NZD→TOP's NZ$10,000 row is not "over", so the $4 would apply
to it.

### Options (your decision)

- **A (recommended): record, don't attach.** Each run, the connector also fetches and archives
  the country page (`/tonga` or `/fiji`) and records its fee sentence verbatim (an archived,
  hashed artefact, with the statement in `status_detail`). `fee` on the converter rows stays
  null and total cost stays unclosed. The Latest prices page then says plainly: *"OrbitRemit
  states a fee of '$4 per transaction' for Tonga ('$1' for Fiji) on its country page, but the
  exchange rates on its converter page are new-customer rates, and new customers' first
  transfer is fee-free. The stated fee and the published rates apply to different customers,
  so total cost is not computed."*
- **B: close the new customer's first transfer as its own flagged series.** fee = 0,
  `fee_is_promotional = true`, sourced to the archived home-page footnote, only for "pays by
  bank transfer or PayID". This gives a genuine published price (a new customer's first
  transfer), but it is promotional and must never be shown as OrbitRemit's ordinary price.
  It could sit alongside A. I would not do B without your explicit yes.
- **C: $4 (or $1) in the sending currency on every row from today.** Not recommended, because
  of problem 3.

None of these is applied to rows before the date of observation, whichever you choose.

---

## Item 2: match benchmarks by time (plan)

### What the data allows today

- **Computed cost figures today: 1,191.** 1,188 are from the 2023 manual audit and 3 are BNZ.
  Every OrbitRemit row is `fee_unknown`.
- **The 2023 audit has no times.** All 1,188 rows have `collected_at = YYYY-MM-DDT00:00:00+00:00`:
  a date written as UTC midnight, not an instant. A time-based rule cannot be applied to them
  honestly. Reading them as 00:00 UTC would make every one an instant at 13:00 Tonga time,
  which is a fiction.
- **The benchmarks publish dates, not times.** NRBT states "Last Updated: 10 December 2026".
  The NRBT backfill and RBF store their date as `T00:00:00+00:00`, so they too are UTC midnight
  standing in for a local date. **No benchmark source gives a publication time today.** RBF
  says its FJD–USD rate is *set* at 9:00 am (CLAIMS I1), but that is a setting time, not a
  publication time, and I would not use it.

So "the benchmark's own publication time where available" is currently never available, and
the rule needs a stated convention for a date-only publication. **This is the decision I need
from you:**

- (a) **Start of the stated date, local time** (00:00 Tonga time). This can pair a quote with a
  rate published *after* it. For example, a BNZ quote at 00:57 Tonga time would take NRBT's
  same-day rate, hours before NRBT could have posted it. That breaks "at or before".
- (b) **End of the stated date, local time.** It is never too early, but every daytime quote
  then uses the previous day's rate, which biases the comparison by a day.
- (c) **Recommended: the earliest moment we can show it was published.** That is our own
  first `collected_at` that saw the rate, capped at the end of its local date. Live-collected
  days usually resolve to the same day, and backfill-only days fall back to (b). It is never
  earlier than our own evidence, and it is reproducible from the store alone. Its one
  weakness: it depends on when our collector happened to run, and collection drifts by up to
  20 h (CLAIMS G7), so I would state it.

### The change (after you choose)

1. `collect/benchmark_lookup.py`: `resolve_benchmark_rate` is **extended, not replaced**. It
   gains an optional `at: datetime`. With `at`, it returns the most recent publication whose
   available-from instant is ≤ `at`. The date path stays exactly as it is now.
   `load_published_rates_from_store` also records each rate's local publication date (read in
   the publisher's zone, `Pacific/Tongatapu` or `Pacific/Fiji`, never as UTC) and its
   available-from instant under the chosen convention. Carry-forward keeps its meaning:
   `is_carried_forward` is true when the matched rate's local date is before the quote's local
   date in the benchmark's zone, `age_days` is that difference, and the 10-day cap stays.
2. **Date-only quotes keep date matching.** I would mark them by connector (the
   `manual_audit.2023_import` connector), not by guessing from "the time is midnight". They
   are flagged `benchmark_match_basis = "date"`; every other quote is `"time"`.
3. `normalise/reference/cost.py`: it passes `collected_at` as `at`, and its output gains
   `benchmark_match_basis` and `benchmark_available_from`. The **old UTC-date rule stays
   available behind a flag** (`--match utc-date`), so `tests/test_reference_cost.py` stays
   pinned to Round 4's published figures. Neither side is adjusted to make them agree.
4. METHODOLOGY **v0.10**: §2.3 records this as a change of definition, and §4 records the
   date-only convention. CHANGELOG gets the migration note. Derived figures only: no stored
   row is touched.
5. Report: the cost table recomputed under the old and new rules, how many figures change and
   by how much. **My expectation: 0 of 1,191 change today.** The audit stays on date
   matching, and BNZ's quote (12:02 UTC on 10 December) comes after our 08:04 UTC sighting of
   NRBT's 10 December rate. I will also report a sensitivity check: what *would* change if
   the audit rows were wrongly read as UTC instants. The rule matters going forward, and as
   soon as any OrbitRemit row has a fee.

## Item 3: NRBT "last updated" as a real date (plan)

1. In the NRBT connector, parse "10 December 2026" to `2026-12-10T00:00:00+13:00` (midnight in
   `Pacific/Tongatapu`, via zoneinfo). The time of day carries no information, and METHODOLOGY
   §4 will say so. Item 2's resolver uses the date, never that midnight, as a publication
   time. If the text does not parse, the value is null with a status note: never a guess.
   Bump the connector version and add a golden test.
2. In the validator, an **explicit** date-time check (ISO 8601 with a UTC offset) on
   `collected_at`, `provider_quote_timestamp`, `source_last_updated` and `fee_schedule_date`.
   This is needed because `jsonschema` checks `format` only when `rfc3339-validator` is
   installed, which it is not here, so the check passes silently now. I would rather add a few
   lines than a dependency.
3. **Today only 54 stored values fail it**, all `source_last_updated` in live `benchmarks.nrbt`
   rows ("09 September 2026" …). They stay as stored. The validator exempts them by an
   **exact committed list of observation IDs**, not a broad rule, so any new bad value fails.
   CLAIMS gets an entry naming them.

## Also

- **Tests before every commit.** The project's `.venv` is **Python 3.8**, and the suite cannot
  run on it (`tests/test_bnz.py` needs `zoneinfo`, which needs 3.9+). CI uses 3.12. Earlier
  rounds used a temporary 3.12 venv. I built one in the session scratchpad from
  `requirements.txt`. Baseline: **107 passed**, `validate --strict`: 6,265 rows valid. I will
  run both before each commit and check pytest's own exit status. A durable fix (recreate
  `.venv` on 3.12) is your call; I have not touched `.venv`.
- **First scheduled run of the three new connectors: it has not happened yet.** At
  21:03 UTC on 10 December, the latest `collect.yml` run was the 08:04 UTC one, which predates
  the connectors (one unauthenticated GitHub API request, saved with headers under
  `scratch/round-09/github-api/`). The 19:00 UTC slot normally fires hours late. I will check
  again before writing the report.

## Sequence once approved (one concern per commit)

1. OrbitRemit fee, per your choice (`collect/` plus the site note), with CLAIMS entries.
2. NRBT timestamp parse plus the validator format gate (item 3).
3. Time-based matching, with METHODOLOGY v0.10, CHANGELOG and the recomputation (item 2).
4. `reports/09-fees-timing.md`, including the scheduled-run check.
