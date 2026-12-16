# Plan: benchmark quality flag, going forward only

Maintainer request, 2026-12-16. **Plan only. Waiting for approval.**

The request text arrived cut off at "Bump the". I have assumed it continues "methodology
version" (and the schema version, since this plan adds a field). Please confirm, or tell me the
rest.

## 1. What and why

CLAIMS H3, as updated in Round 12: NRBT's history file has 10 days on which the NZD row alone
moved 3–11%, with AUD and USD flat, and each move reversed on the next published day (one after
12 days). These look like errors in one row, not market moves. If one landed in the live series,
a day's cost could be off by several points with nothing marking it.

**Rule.** A benchmark row is flagged when both of these hold:

- its rate moved **3% or more** from that bank's previous published day; and
- every *other* currency the same bank publishes moved **under 1%**.

**What a flag does:**

- marks the row in `status_detail`;
- sets a structured flag that the derived cost carries;
- opens an issue, without turning the run red.

**What a flag never does:** the rate is **never corrected, dropped or excluded**. The cost is
still computed.

## 2. Design

### 2.1 Detection, at collection time

New module: `collect/benchmark_quality.py`, holding pure functions with no I/O in the core.

- `move_check(current, previous, origin)` takes two `{currency: rate}` dicts holding **every**
  currency the bank publishes that day. That means NRBT 5, RBF 6 and CBS 9, not only AUD and
  NZD. It returns `flagged`, `clean` or `not_checkable`, with the moves in %.
  - The moves are log changes, as in the Round 12 analysis.
  - `not_checkable` means: no other currency is present in both days, or no previous day was
    found (§2.2).
- **The "other currencies" include USD.** USD is not stored as a row. It is read by the
  connector's own parser from the archived page, so the check works even when AUD and NZD move
  together.

### 2.2 The previous published day

This is the most recent **stored, observed** row from the same bank whose own stated
publication date is **earlier** than today's.

- That row's `raw_payload_path` is opened and parsed with the same connector's parser. This
  gives the full currency set from an archived artefact (CLAUDE.md §1.2), with no new fetch.
- If today's page repeats the previous date, as at weekends or when the bank has not yet
  updated, the comparison is against the same earlier day. The result then repeats too, which
  is consistent, because the row repeats the same rate.
- **Gap limit:** if that previous publication is more than **7 calendar days** earlier (after an
  outage, for example), the result is `not_checkable`. Over weeks, a genuine 3% move is
  plausible. *(Question 2.)*
- **History rows are not compared against.** A backfilled NRBT history row comes from one
  workbook with no per-day page, so only live connector rows count as previous days. The first
  live row of each bank after this change compares with the last live row.

### 2.3 What is written on the benchmark row

- **New schema field `benchmark_quality_flag`**: `true`, `false` or null.
  - `true` / `false`: checked, flagged or clean.
  - null: not checked. That covers every row before this change, history rows,
    `not_checkable` rows, and provider rows.
  - Schema v0.6 → **v0.7**. The store's month-file header widens with blanks for older rows,
    using the existing mechanism in `collect/store.py` (the v0.6 precedent). No existing value
    changes.
- **`status_detail` gains one sentence** when flagged, for example: *"Benchmark quality flag:
  the NZD rate moved −9.91% from this bank's previous published day (16 May 2025) while its
  other currencies moved under 1% (AUD +0.13%, USD +0.07%, …). Recorded exactly as published;
  not corrected."*
  - A `not_checkable` result also gets one short sentence saying why, so a null flag is never
    unexplained on a new row.

### 2.4 The derived cost

- `normalise/reference/cost.py`: `CostResult` gains `benchmark_quality_flag`, copied from the
  matched benchmark row (it already holds `benchmark_observation_id`).
- `normalise/reference/scenarios.py`: the same.
- `cost_status` and `cost_pct` are unchanged. A flagged benchmark still gives a computed cost,
  with the flag beside it.

### 2.5 The issue

`collect/report_failures.py check` gains one condition: "a benchmark row written this run has
`benchmark_quality_flag = true`".

- It opens an issue, and the job stays green, exactly like the existing "benchmark unchanged for
  3 business days" condition.
- Title: `[collector] benchmark quality flag: <bank> <currency> <publication date>`.
- Deduplicated by title, as now: a repeat on the next run comments instead of opening a second
  issue.
- **No change to `.github/workflows/`.** The step already runs with `--open-issues` and
  `issues: write`.

### 2.6 Site (its own push, after the data change)

- **Latest and Over time:** a flagged cost shows a note next to it, for example "Benchmark
  flagged: the bank's rate moved alone by −9.9% that day (possible publication error); shown as
  published".
- **The benchmark table on Latest** shows the same note on the flagged row.
- No cost is hidden.

## 3. The day after a spike (Question 1)

The rule as written also flags the **reversal** day. Every H3 spike would produce two flagged
days, for example 27 and 28 November 2023, but the second day's rate is the correct one.

- **(a) Flag both**, as the rule says. This is simple, and the issue on day 2 explains itself.
- **(b) Don't flag a reversal.** If the previous published day was itself flagged, and today's
  rate is within 1% of the last *unflagged* day before it, record it as clean, with a
  `status_detail` sentence saying it returns to the level before the flagged day.

**My recommendation is (b).** Flagging a correct rate would mark a correct cost as doubtful.

## 4. Versions and documents

- **Schema** v0.6 → v0.7: adds `benchmark_quality_flag`.
- **METHODOLOGY** v0.13 → **v0.14**, new §2.3 paragraph covering:
  - the rule, its thresholds and the 7-day gap limit;
  - that a flag never changes or excludes a rate;
  - that it applies going forward only;
  - the evidence: CLAIMS H3 and I14.
- **`CHANGELOG.md`** entry, with a migration note: a new nullable column; existing rows are
  blank (= not checked).
- **Connector versions:** NRBT 0.2.0 → 0.3.0, RBF 0.1.0 → 0.2.0 and CBS 0.1.0 → 0.2.0, with the
  registry updated to match. Their `METHODOLOGY_VERSION` becomes 0.14.

## 5. Tests

- **`move_check` units:**
  - an NZD-only −9.91% move with AUD and USD flat is flagged;
  - AUD, NZD and USD all moving −14% together (26 January 2017) is clean;
  - a 2.9% move is clean;
  - 3.0% is flagged;
  - another currency moving 1.0% or more makes the row clean;
  - no shared other currency gives `not_checkable`;
  - a reversal follows whichever option you choose in §3.
- **Thresholds against history:** run against the archived NRBT workbook, the check flags
  exactly the Round 12 list of NZD days, and never AUD.
- **Previous-day lookup:**
  - repeated dates;
  - the gap limit;
  - history rows ignored;
  - the payload parsed from the archive (temporary store and archive).
- **Connectors:** golden tests for NRBT, RBF and CBS still pass on their historical fixtures. On
  a fixture pair with an injected NZD change, the row is flagged and the rate is unchanged.
- **cost and scenarios:** a flagged benchmark gives a computed cost with the flag carried.
  Existing figures are unchanged: recompute all and diff, expecting 0 changed values.
- **report_failures:** a flagged row opens one issue and leaves the job green. A second run
  comments instead of duplicating.

## 6. Pushes

1. **Data change.** `collect/`, `normalise/`, the schema, METHODOLOGY, CHANGELOG and tests, as
   one concern. This changes the schema version, so it is **outside the standing approval (§4
   condition 4)**. I will show you the diff summary and the test results, and push only on your
   yes.
2. **Site notes.** Within the standing approval.
3. **After the next scheduled run:** confirm that the three benchmarks' new rows carry `false`
   (or a flag), and that nothing else changed.

## Questions

1. **Reversal day:** (a) flag it, or (b) don't. *Recommend (b).*
2. **Gap limit:** 7 calendar days, beyond which the result is `not_checkable`. *Recommend 7.*
3. **Thresholds:** 3% and 1%, as you gave them. On the history file (AUD, NZD and USD rows) they catch all 10 NZD days
   and no AUD or USD day. *Keep as given.*
4. **Confirm the end of your message:** "Bump the methodology version" (plus schema v0.7)?
