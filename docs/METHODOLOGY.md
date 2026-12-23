# METHODOLOGY v0.16 (draft — E1 and E2 decided; collection methods extended; E5 remains open)

**Do not treat this as settled.** Sections marked OPEN are research decisions for the
maintainer, not implementation details for an agent.

**Version history:**
- v0.16 (2026-12-23) adds to §2.2 **a fee charged on top of the amount sent**, by maintainer
  decision. Where the source states the fee is added on top (`amount_sent_includes_fee =
  false`), the fee is counted in the cost, following the World Bank's Remittance Prices
  Worldwide convention: total cost = fee + exchange-rate margin, as a share of the amount sent.
  Rows with `amount_sent_includes_fee` true or null are computed exactly as before; when made,
  all 2,044 existing cost results were identical, and Round 4's pinned figures did not move.
  New `cost_status`: `fee_currency_unknown`.
- v0.15 (2026-12-21) adds `rendered_quote` to §3: a quote read from a provider's public
  calculator in an automated browser, allowed by maintainer decision (CLAUDE.md v2.3 §1.5 and
  §3; `scratch/round-14/plan-browser-collection.md`). Where the price arrives in a network
  response the page receives, that response is the archived evidence. No existing definition,
  figure or stored row changes.
- v0.14 (2026-12-17) adds to §2.3 a **benchmark quality flag**, going forward only. A benchmark
  row whose rate moved 3% or more from the bank's last unflagged published day, while every other
  currency the bank publishes moved under 1%, is flagged: `benchmark_quality_flag` (schema v0.7)
  and one sentence in `status_detail`, carried by the derived cost, with an issue opened. The
  rate is never corrected, dropped or excluded, and the cost is still computed (CLAIMS H3, I14;
  `scratch/round-12/plan-benchmark-quality-flag.md`). No existing definition, figure or stored
  row changes.
- v0.13 (2026-12-12) records in §2.3 that **which day's benchmark a quote is matched with can
  move its cost by more than the choice of benchmark source does**: 0.64–0.85 percentage
  points between consecutive NRBT days on 10–11 December 2026, against Round 4's 0.44-point
  source gap. A day-to-day change in cost can therefore come from the benchmark, not the
  provider (CLAIMS I9, `reports/09-fees-timing.md` §3.4). Documentation only; no definition,
  figure or stored row changes.
- v0.12 (2026-12-11) adds to §2.5 a fee statement that is recorded but not applied, and
  labelled scenarios. First uses: OrbitRemit's country-page fee wording, and the
  "new customer, first transfer" scenario (`reports/09-fees-timing.md`).
- v0.11 (2026-12-11) **changes the definition of which benchmark rate a quote is compared
  with** (§2.3, "Matching a quote to a benchmark"). It was the rate for the UTC date of
  `collected_at`. It is now the most recent rate published at or before the quote's
  `collected_at`, where a rate counts as published from its first sighting in the store,
  capped at the end of its stated date in the publisher's own time zone. Date-only quotes (the
  2023 audit) keep date matching, flagged. Recomputed: 0 of 1,191 cost figures change in value;
  3 (BNZ) are now flagged as compared with the previous day's rate (`reports/09-fees-timing.md`).
- v0.10 (2026-12-11) adds to §4 how a source that states only a date is stored in a
  date-time field: 00:00 in the source's own time zone, where the time of day carries no
  information. It also records that date-time fields are now enforced by the validator. First
  use: NRBT's "Last Updated" (CLAIMS H5, `reports/09-fees-timing.md`).
- v0.9 (2026-12-10) fills in §8's takedown contact: open an issue on the GitHub repository.
  No email address is published.
- v0.8 (2026-12-10) adds collection outages to §4: a period when the collector did not run is
  an outage, not a period without prices, is listed in `docs/collection-outages.csv`, and is
  never interpolated or bridged in any output. First entry: 2026-10-03 until collection
  resumed (`CLAIMS.md` H1, `reports/07-site.md`).
- v0.7 (2026-09-11) documents collection-cadence drift under freshness (§4): GitHub Actions'
  scheduled trigger is best-effort, confirmed by the collector's first scheduled run landing
  2h26m after its 19:00 UTC target (`CLAIMS.md` G7). `collected_at`, never the cron schedule,
  is the record of when an observation happened. See `reports/06-live.md`.
- v0.6 (2026-09-10) decides archive publication (new §8): `archive/` is published in full,
  reasoned and recorded, with a takedown contact for a specific-file objection. See
  `README.md` for the corresponding public-facing statement and `reports/06-live.md`.
- v0.5 (2026-09-10) resolves E2 (§2.2: fee-inclusion is per-observation, never inferred —
  proven necessary, not just cautious, by a real mixed-convention case in the 2023 audit);
  documents benchmark carry-forward on non-business days as a flagged, CLAUDE.md §1.1-excepted
  policy (§2.3); and records the benchmark-sensitivity finding as a quantified property (§2.3:
  benchmark choice moves cost levels by ~0.44pp on average but leaves rankings 99.8%
  undisturbed). See `reports/05-live.md`.
- v0.4 (2026-09-10) documents NRBT's published MID as the midpoint of the bank's own dealing
  spread, not an interbank mid-market rate, as a known limitation (§2.3) — a Round 4 correction
  after Round 3 treated a benchmark comparison as more authoritative than the underlying rate
  actually supports. See `reports/04-historical.md`.
- v0.3 (2026-09-09) adds `client_api` to §3's collection-method taxonomy, alongside a matching
  CLAUDE.md §3 revision redefining Tier 1 by reachability rather than markup shape — see
  CHANGELOG.md for the migration note.
- v0.2 (2026-09-09) decided §2.3 (E1, the benchmark rate) and rewrote it accordingly.

All other sections are unchanged from v0.1 and remain open as marked.

## 1. Unit of observation

```
corridor × amount × provider × service option × collection timestamp
```

Provider-level figures are *derived* from option-level observations, never collected as such.
A provider offering three funding/delivery combinations produces three observations.

## 2. Cost

### 2.1 Primary consumer outcome

For a fixed amount sent, the salient outcome is **how much the recipient receives**. Rank by
`amount_received` in the consumer view; show derived cost alongside.

### 2.2 Total effective cost

```
benchmark_receive_value = amount_sent × benchmark_rate
implicit_cost_value     = benchmark_receive_value − amount_received
cost_pct                = implicit_cost_value / benchmark_receive_value × 100
```

**RESOLVED (E2), 2026-09-10.** Where a provider deducts the fee from the sent amount rather than
adding it on top, the formula changes — and the 2023 audit ingestion (Round 4,
`reports/04-historical.md`) proved this is genuinely per-observation, not a rule that holds even
within one provider. Fitting `(amount_sent − fee) × rate` against 1,188 real audit rows worked
for nearly all of them, except Western Union's cash option on NZTON, 2023-07-26 — that row fits
`amount_sent × rate` (fee charged on top) far better (0.54 units off) than the deducted formula
(5.94 units off, against a ~1-unit tolerance everywhere else). Same provider, both conventions,
in the same 14-day audit window.

The resolution: `amount_sent_includes_fee` is recorded **per observation**, **never inferred**
from which formula the numbers happen to fit, and **left `null`** whenever the source doesn't
state it outright. A connector or importer may only set it to `true`/`false` when the source
*says* so explicitly (a fee schedule stating "fee deducted from transfer amount," for instance)
— never by back-solving. This is already how every connector and the 2023 audit importer behave;
this entry just makes the rule explicit rather than leaving it as an open question.

**A fee charged on top — DECIDED, 2026-12-23 (v0.16).** The formula above only sees a fee
deducted before `amount_received`: it lowers what arrives, so the margin includes it. A fee the
sender pays *in addition to* the amount sent is invisible to it, and a provider charging that way
would look cheaper than it is. So, only where `amount_sent_includes_fee = false` (stated by the
source, never inferred, as above):

```
fee_value          = fee × benchmark_rate   if the fee is in the sending currency
                   = fee                    if the fee is in the receiving currency
implicit_cost_value = benchmark_receive_value − amount_received + fee_value
cost_pct            = implicit_cost_value / benchmark_receive_value × 100
```

The denominator stays the amount sent, at the benchmark rate. This is the convention of the
World Bank's Remittance Prices Worldwide (RPW): total cost is the transfer fee plus the
foreign-exchange margin, expressed as a percentage of the amount sent (CLAIMS.md I15). RPW's
own reference rate for the margin is not what this project uses; the benchmark here is the
receiving-country central bank's rate (§2.3). If the fee's currency is not stated, or is
neither the sending nor the receiving currency, `cost_pct` is not computed and `cost_status` is
`fee_currency_unknown`. Rows with `amount_sent_includes_fee` true or null are unchanged.

Worked example (IMEX, 23 December 2026 figures): NZ$1,000 to Tonga at 1.29 gives TOP 1,290;
the fee is NZ$7 on top. Against an NRBT rate of 1.33583, the benchmark value is TOP 1,335.83 and
the fee is worth TOP 9.35. cost_pct = (1,335.83 − 1,290 + 9.35) / 1,335.83 = 4.13%. Without the
fee it would read 3.43%.

**The 2023 audit is unchanged.** Its data records a fee per row but not whether it was deducted
or added; inferring that from which formula fits would be back-solving (E2 above), so its rows
stay null and are computed as before. The 617 audit rows with a fee above zero are listed in
`scratch/round-14/audit-2023-fee-convention.csv`, each marked "not stated in the audit's data".

### 2.3 Benchmark rate — DECIDED (E1), 2026-09-09

Every cost figure depends on this and there is no clean answer. TOP, WST, VUV, SBD, PGK and
FJD have no deep interbank market — that constraint doesn't go away with a decision, it just
stops blocking work.

**Primary: receiving-country central bank published daily indicative rate.** Adopted on the
scoping in `reports/01-triage.md` §5.4. **National Reserve Bank of Tonga is the first source
built** (Round 2), on the strength of its single-file history back to 2017 (covering the 2023
manual-audit vintage) and a stable, non-date-keyed URL — the strongest of the six candidates
scoped in Round 1. The same primary source is adopted for the other five central banks as
connectors are built for their corridors, subject to the per-bank caveats already on record in
`PROVIDERS.md`: Fiji's and Samoa's downloadable-file URLs/filenames appear to shift and need
re-discovery each run rather than a hardcoded link; Solomon Islands' true update cadence
(daily vs weekly) is unconfirmed; Papua New Guinea's site is currently unreachable (403 to
every user agent tried) and access is `PENDING_PERMISSION`, not attempted around; **Reserve
Bank of Vanuatu's TLS certificate chain is broken and is not worked around** — it stays Tier 3
as a benchmark source, exactly as it would as a provider, per CLAUDE.md §1.5's instruction
against circumventing a control (a broken certificate chain is not "public" access).

**What a central bank's published indicative rate actually is.** This is not a live
interbank mid-market rate, and should never be described as one. It is the rate the bank
itself publishes for its own reference purposes — typically its own buy/sell/mid quotes for
its own counter transactions, sometimes doubling as an official reference for customs or
statistical use. For currencies with no deep interbank market — every currency this project
covers — this published figure is usually the most authoritative public reference available,
but it embeds whatever margin or methodology the issuing bank itself uses to set it, and may
lag actual market conditions. Treat it as "the best available public reference for this
currency," not as a neutral wholesale rate that exists independently of any one institution's
judgement. `benchmark_source` records which bank published the rate used; `benchmark_fx_rate`
is archived exactly as raw as `provider_fx_rate` — both are observed figures, never assumed or
derived from each other.

**Known limitation, concrete case (added 2026-09-10, Round 4 correction):** NRBT's published
MID rate is not an interbank mid-market rate — it is the midpoint of the bank's own dealing
spread, i.e. `(BUY + SELL) / 2` of the rate NRBT itself would buy or sell foreign currency at
its own counter. On 2026-09-09, NZD showed BUY 0.7367 / MID 0.7210 / SELL 0.7052 — a spread of
roughly ±2.2% either side of the midpoint. A benchmark built from this MID is therefore already
carrying NRBT's own commercial margin before any provider is compared against it; it is the
best available public reference for TOP (§2.3 above), not a margin-free reference point. This
is exactly why the secondary benchmark (below) stays load-bearing rather than optional: a
provider rate that beats the MID by less than roughly the half-spread may still be within
NRBT's own normal commercial range, not necessarily cheap in any deeper sense.

**Secondary: best observed provider rate, retained from the first collection run.** Store both
`benchmark_fx_rate` (central bank) and, where available, the best provider rate observed on the
same day, as a dependency-free robustness check. This does not change which rate the primary
cost figures are computed against — it is stored alongside so a referee who dislikes the
primary choice can recompute with the other, per the original framing this decision confirms.

Whatever the choice, the benchmark series is archived daily alongside the quotes and is part of
the release. A cost figure whose benchmark cannot be reproduced is not reproducible.

**Carry-forward on non-business days, maintainer decision 2026-09-10
(`reports/05-live.md`, CLAUDE.md §1.1's exception).** NRBT (like most receiving-country central
banks here) publishes no rate on weekends or public holidays, but provider quotes exist every
day — Round 4's ingestion of the 2023 audit found 408 of 1,188 provider observations (34%) had
no same-day benchmark to compare against, and every one fell on a weekend or an AU/NZ public
holiday, not a data gap. Losing a third of observations to the benchmark's publication calendar
is a worse trade than a flagged approximation: a benchmark date with no published rate carries
the last published business day's rate forward, with `benchmark_is_carried_forward = true` and
`benchmark_age_days` set to how many days stale it is. This is never silent, never applied to a
provider's own quote (only to the benchmark side), and never applied more than however many
consecutive non-business days actually elapsed — it does not paper over a genuine multi-day
outage in the source, it only bridges the calendar gap the source itself declares (a weekend, a
holiday), and `benchmark_age_days` makes exactly how far it reached visible in the data, not
buried in a script.

**Matching a quote to a benchmark — change of definition, maintainer decision 2026-12-11
(v0.11, `reports/09-fees-timing.md`).** Until v0.10 a quote was compared with the benchmark
for the **UTC date** of its `collected_at`. In the Pacific that is wrong: Tonga is UTC+13, so a
quote collected at 12:02 UTC on 10 December, already 01:02 on 11 December in Tonga, was
treated as a same-day comparison. The rule is now:

1. A quote is compared with **the most recent benchmark rate published at or before its
   `collected_at`**, using the benchmark's own publication time where the source states one.
2. No benchmark source used so far states a time, only a date. For a date-only rate, the
   publication counts as available from **its first sighting in our store** (the earliest
   `collected_at` of any row holding that rate for that stated date), **capped at the end
   of its stated date in the publisher's own time zone** (`Pacific/Tongatapu` for NRBT,
   `Pacific/Fiji` for RBF). The cap is the earliest moment we can show the rate existed,
   never earlier. A rate seen only years later in a backfill is available from 24:00 local
   time on its own date. The date is the one the publisher states, read as written and never
   converted from UTC, not the date we happened to collect it.
3. `benchmark_is_carried_forward` / `benchmark_age_days` now compare the matched rate's stated
   date with the **quote's own date in the publisher's time zone**. A quote made before the
   day's rate is published (or on a weekend or holiday) is compared with an earlier day's rate
   and is flagged as such. The 10-day limit is unchanged.
4. **Quotes recorded only as a date keep date matching** (the 2023 manual audit, whose
   `collected_at` is always 00:00 UTC standing in for a date). Their result is flagged
   `benchmark_match_basis = date`, against `time` for every other quote. Date-only status is
   declared per connector, never inferred from a midnight timestamp.
5. If the store holds **two different rates for one stated date** and currency, a quote that
   resolves to that date gets no benchmark, with the reason. Neither rate is picked
   (CLAIMS H6).

This changes derived figures only. No stored observation is rewritten. The old rule remains
available as `python -m normalise.reference.cost --match utc-date`, for comparison and to keep
Round 4's published figures pinned. On the store as of 2026-12-11, **0 of 1,191 computed cost
figures change in value**: the 1,188 audit rows are on date matching, and BNZ's 3 rows match the
same NRBT rate as before but are now flagged as one day old. Had the audit's midnight-UTC dates
been read as instants, 768 of 1,188 would have moved (mean 0.36 pp, maximum 1.09 pp), which is
why they are not.

**Benchmark choice materially shifts cost *levels*, not *rankings* — a quantified property, not
just an expectation.** Round 4's Task C compared `cost_pct` computed from the NRBT benchmark
against the 2023 audit's own independently-computed cost figure (a different, undocumented
benchmark), across the 780 matched rows: Pearson correlation 0.988, 97.7% agreement on sign,
**100% agreement on which provider was cheapest** across all 110 date×corridor groups with 2+
providers, mean within-day Spearman rank correlation 0.998 — but a **systematic mean gap of
about 0.44 percentage points** (NRBT-based figures running lower), consistent in direction
across the sample (median −0.47, std 0.85). In other words: which benchmark you choose barely
moves who looks cheapest on a given day, but it does move the absolute cost percentage you'd
report for any one provider by a small, consistent, non-trivial amount. Cite this finding, with
these numbers, before treating a headline cost percentage as benchmark-independent — it isn't,
even though the ranking mostly is.

**The benchmark *day* can move a cost by more than the benchmark *source* does — a quantified
observation, 2026-12-12 (v0.13).** Between Round 9's local run (2026-12-10 21:31 UTC) and the
first scheduled run (2026-12-11 09:35 UTC), OrbitRemit's new-customer first-transfer cost to
Tonga (fee 0, §2.5) fell by 1.14–1.37 percentage points across A$/NZ$500–10,000. The earlier
quote was matched with NRBT's 10 December rate, the later with its 11 December rate (time
matching above), and NRBT's MID moved −0.87% (TOP per AUD) and −0.69% (TOP per NZD) between
the two days. Re-pricing the later quotes against the 10 December rate splits the change:

| Corridor | Total change | From the benchmark day | From OrbitRemit's own rate |
|---|---|---|---|
| AUD→TOP | −1.14 to −1.19 pp | −0.81 to −0.85 pp | −0.33 to −0.35 pp |
| NZD→TOP | −1.31 to −1.37 pp | −0.64 to −0.67 pp | −0.67 to −0.70 pp |

So one day's movement in the benchmark moved the cost by **0.64–0.85 pp, more than the 0.44 pp
mean gap between benchmark sources** above. The two are different quantities: Round 4's figure
is an average across 780 audit rows; this is a single day pair in two corridors. Even so, the
consequence is general. **A change in cost from one day to the next can be driven by the
benchmark rather than the provider**, and under first-sighting matching which day's rate a quote
gets also depends on when our collector ran (CLAIMS G7). Before reading a day-to-day change in
`cost_pct` as a change in a provider's price, compare the provider's own `amount_received` for
the same amount, and the benchmark rate and date the cost was computed against
(`benchmark_source_date`). Evidence: `scratch/round-09/benchmark-day-decomposition.txt`,
computed from the stored rows of the two runs (CLAIMS I9).

**Benchmark quality flag — DECIDED, 2026-12-16 (v0.14), going forward only.** NRBT's history
file has ten days on which its NZD row alone moved 3–11% while its AUD and USD rows were flat,
each reversing on the next published day (CLAIMS H3, `scratch/round-12/nrbt-nzd-history.md`).
These look like errors in one row of the bank's table rather than market moves, and one landing
in the live series could move a day's cost by several points with nothing marking it. So each
live benchmark connector checks every page it collects:

- **Rule.** A benchmark row is *flagged* when its rate moved **3% or more** from that bank's
  **last unflagged published day**, while **every other currency** the same bank publishes on
  both days (US dollar included, read from the archived pages, not only the stored rows) moved
  **under 1%**. Moves are log changes in percent on the figures as the bank publishes them.
- **One bad day, one flag.** Comparing with the last *unflagged* day, not simply the previous
  day, means the day a rate returns to its earlier level is compared with that level and is not
  flagged. Its `status_detail` names the day it was compared with and why.
- **Not checkable** (flag null, reason in `status_detail`): no earlier published day from the
  same live connector is stored; the last unflagged published day is more than **7 calendar
  days** earlier; that day's archived page cannot be read; or no other currency appears on both
  days. History rows (the NRBT backfill) are never used as the earlier day.
- **What a flag does.** `benchmark_quality_flag = true` and one sentence in `status_detail` on
  the benchmark row; the derived cost and scenario results carry the matched benchmark row's
  flag in `benchmark_quality_flag`; the health check opens an issue (not red). **What it never
  does:** correct, drop, smooth or exclude the rate. `cost_pct` and `cost_status` are computed
  exactly as before, with the flag beside them. Substituting another bank's rate would be
  CLAUDE.md §6.5, and is not done.
- **Known limit.** If one row stays wrong for more than 7 calendar days, the days after the
  seventh are not checkable and become the comparison point, so the day the rate returns can be
  flagged although it is the correct figure. On NRBT's history this would have happened once,
  for 19 May – 4 June 2025 (12 published days). Each such flag still opens an issue, and the
  page itself is archived, so a person can see it.
- **Before v0.14** no row was checked: `benchmark_quality_flag` is empty on every earlier row,
  which means *not checked*, never *clean*.

### 2.4 FX margin

```
fx_margin_pct ≈ 1 − (provider_rate / benchmark_rate)
```

Sign and quote orientation must be standardised and documented per currency pair. Keep both
raw rates so others can construct their own definition.

### 2.5 Fees

Store the amount, the currency, whether it is included in the send amount, whether it is
promotional or waived, and whether a recipient-side or intermediary fee is excluded.

**A zero advertised fee is never a zero cost.**

**A fee statement that does not fit the quote is recorded, not applied — decided,
2026-12-11.** A provider may publish a fee on a page other than the quote, for a different
customer or condition than the quote describes. Example: OrbitRemit's country page states "$4
per transaction" to Tonga, while its converter shows new-customer rates, and a new customer's
first transfer is fee-free. Such wording is archived on every run and stored verbatim in
`fee_statement` (schema v0.6), with its own archived artefact. It is never parsed into `fee`,
which stays `null`, and total cost stays unclosed. A fee is never moved from one customer type
to another, never given a currency or payment method the source does not state, and never
applied to rows collected before the statement was first archived.

**Labelled scenarios — decided, 2026-12-11.** Where the provider's own archived pages state
both the rate and the fee for one named kind of customer, the reference implementation
(`normalise/reference/scenarios.py`) may compute total cost for that customer as a
**scenario**: derived from stored rows plus the archived statement, never stored as an
observation, always shown under its label, never as "the provider's cost", and never averaged
or merged with other prices (CLAUDE.md §6.2). A scenario is built only when the archived pages
support every part of it. Current scenarios:

- *OrbitRemit, new customer, first transfer, paid by bank transfer or PayID:* the published
  rate and a fee of 0 ("The fee-free promotion is valid on your first transfer only and applies
  when you pay via bank transfer or PayID"). The rate is promotional up to $500 (in the
  currency sent) and a published blend above that. It is a once-only promotional price.
- *OrbitRemit, returning customer:* **not built.** No page states the rate a returning
  customer gets (above $500 the table is a blend for new customers), and "$4" is not given a
  currency or payment method.

## 3. Collection methods — never mixed silently

```
published_tariff     reconstructed from a public FX table + public fee schedule,
                      read directly from the page's own server-rendered HTML
client_api           reconstructed the same way, but the number comes from a public
                      JSON/XHR endpoint the page's own client-side script calls,
                      fetched directly rather than rendering the page — added
                      v0.3, 2026-09-09, see CLAUDE.md section 3 and section 1.5's
                      "what is and is not a workaround"
public_quote         returned by a public calculator for fixed inputs, in the
                      response a plain HTTP client receives
rendered_quote       returned by a public calculator for fixed inputs, read from the
                      page rendered in an automated browser -- added v0.15, 2026-12-21,
                      see CLAUDE.md sections 1.5 and 3
manual_audit         hand-collected (the 2023 vintage)
```

`published_tariff` and `client_api` are both Tier 1 (CLAUDE.md §3: reachable without
defeating anything) but are never folded into one `collection_method` value — a `client_api`
observation carries a different brittleness profile (an undocumented endpoint can change
shape without any visible page redesign to warn of it) and that difference must stay visible
in the data, not just in a connector's source comments.

`rendered_quote` is never folded into `public_quote` either. Its brittleness profile: it depends
on the page's own scripts and layout, which can change without notice; it is more likely to be
blocked from cloud servers than a plain request; and the browser version is part of the
method, so it is pinned and recorded in every archived artefact. Where the price arrives in a
network response the page receives, that response is archived and the price is parsed from it,
exactly as for `client_api`; the rendered HTML and a screenshot are archived only for triage and
for runs that fail or are blocked. A browser that meets a challenge records `blocked` and stops
(CLAUDE.md §1.5).

Every release states the method mix. Any statistic combining methods says so.

## 4. Freshness — four distinct concepts

```
collected_at              when we fetched
provider_quote_timestamp  when the provider says the price was set, if disclosed
source_last_updated       when the source page says it last changed, if disclosed
quote_validity            how long it holds, if disclosed
```

Never collapse these. Unknown is `null`, never the collection time.

**A source that states only a date — decided, 2026-12-11.** All four fields are ISO 8601
date-times with a UTC offset, and `normalise.validate` enforces this (it refuses to run if it
cannot). When a source states a date but no time (NRBT's "Last Updated: 10 December 2026"),
the value is stored as **00:00 on that date in the source's own time zone**
(`2026-12-10T00:00:00+13:00` for Tonga). The source's own words are kept verbatim in
`status_detail`. **That midnight is a storage convention, not an observed time.** It
carries no information about when in the day the source published, and nothing downstream
may use it as a publication time (§2.3 uses the date only). If the stated date cannot be
parsed, the field is `null` with the reason, never a guessed date and never the fetch date.
Rows stored before this rule as page text (54 live NRBT rows, 2026-09-09 to 2026-12-10) are
kept as stored and listed one by one in `normalise/format_exemptions.csv` (CLAIMS H5).

**Collection cadence drifts — decided, 2026-09-11.** The daily collector runs on GitHub
Actions' scheduled (`cron`) trigger, which GitHub documents as best-effort. The first
scheduled run confirmed this concretely: targeted for 19:00 UTC, it actually started at
21:25:49 UTC, about 2h26m late (`CLAIMS.md` G7). `collected_at` is the only trustworthy
record of when an observation actually happened — never assume a fixed daily collection
time from the cron schedule, only a fixed daily collection *attempt*. Any downstream
analysis that buckets or aligns observations by time of day, not just by date, must use
`collected_at` and expect it to drift.

**Collection outages — decided, 2026-12-10.** When the collector does not run, or runs but
writes nothing, there are no observations for that period. That is a fact about the
collector, not about the market. It is never a period of "no prices", "no change" or "no
service". Every known outage is listed in `docs/collection-outages.csv` (first and last missed
scheduled slot, connectors affected, cause, reference); an empty `last_missed_slot_utc` means
the outage is still open. Rules:

- No value is ever interpolated, carried forward or bridged across an outage, in the store,
  in a release or on the website (CLAUDE.md §1.1). Charts show an outage as a visible gap,
  labelled, never a line drawn across it. The benchmark carry-forward exception (§2.3) covers
  a source's own non-publication days; it never covers our outage.
- Observations missed during an outage are not recoverable for providers' live quotes. A
  benchmark source's own published history may be backfilled later, as new rows with a new
  `collection_run_id`, never presented as collected on the day.
- Any statistic over a window that overlaps an outage states the outage alongside it.

First entry, O1: from the 2026-10-03 scheduled run until collection resumed, every connector
wrote nothing, because a dependency release broke the collector's imports and every check
reported success (`CLAIMS.md` G8, H1; `reports/07-site.md` §3.5).

## 5. Rankings

**Option-level:** the actual consumer choice.
**Provider-level:** cheapest valid option per provider under stated constraints.

Both are published. The rule is explicit and selectable, never implicit.

## 6. Coverage

Every release publishes an observability map: which providers are Tier 1, 2 and 3 on that
date, and which corridor/amount cells were successfully observed.

**OPEN:** whether headline statistics should be computed on a balanced panel of consistently
observable providers, or on all observed providers with coverage stated. The former is
comparable over time; the latter reflects the market. Probably publish both.

## 7. Corridor exceptions

**OPEN (E5):** Niue shares a banking system with New Zealand, making free bank transfers
available and cheapest-provider rankings misleading. Cook Islands and Tokelau may be similar.
Decide an exclusion or annotation rule before publication.

## 8. Archive publication — DECIDED, 2026-09-10

**`archive/` is published in full, alongside `store/` and every release.** Not excerpted, not
summarised, not gated behind a request process. Three reasons, each sufficient on its own:

1. **The content is factual rate data.** A daily FX table, a fee schedule, a provider's own
   comparison-table rate — none of it is personal, sensitive, or anything other than a public
   institution or company's own published pricing information, fetched from a public page with
   no account and no credential (CLAUDE.md §1.4/§1.5). There is nothing in `archive/` that
   redistribution could harm in the way it could for, say, survey microdata.
2. **Reproducibility requires the raw bytes, not a description of them.** CLAUDE.md §1.2:
   "Normalisation is a pure function of an archived file." A referee, a future maintainer, or
   this project's own repair loop (§4.1) needs to be able to open the exact file a number came
   from and re-derive it — a summary or a hash alone doesn't let anyone check the parser against
   reality. Withholding the archive would make every other transparency commitment in this
   project performative.
3. **Full publication is standard practice for a research web archive.** Comparable
   institutional projects (the Internet Archive's own holdings, academic web-archiving
   corpora) publish captured pages in full for exactly this reason — the archive *is* the
   evidence, not a description of it.

**What this does not cover:** the 2023 manual audit's *source* data (`archive/manual-audit-2023/`)
is the audit CSVs themselves, already factual rate/fee/provider data with no household or
individual-level content — the same reasoning applies. It does not extend to anything under
`hm-ds/`, which was never part of this project's archive and was relocated out of the repository
tree entirely (Round 6, `reports/06-live.md`) rather than published in any form.

**Takedown.** If a provider or platform believes a specific archived page shouldn't be
published (a technical error on their end swept up in a fetch, for instance — not a request to
suppress an unfavourable price), open an issue on the GitHub repository (https://github.com/ryanbarclayedwards/pacific-remittance-observatory/issues),
giving the specific file path and the reason. No email address is published. A takedown removes the file from future releases; it does not retroactively alter
already-published git history or already-tagged releases, per this project's append-only
design (CLAUDE.md §1.3) — a correction is a new, dated entry, the same as any other correction
in this project, not an edit to the historical record.

## 9. Versioning

This document is versioned. A change to any definition above requires a version bump, a
`CHANGELOG.md` entry, and a note in the affected releases. Historical observations are never
recomputed silently under a new definition.
