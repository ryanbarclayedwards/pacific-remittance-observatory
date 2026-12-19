# Plan: site improvements before publishing

Maintainer request, 2026-12-19. **Plan only. Waiting for approval.** Nothing deploys: Pages
stays off and `site.yml` is not run. One push per page, each under the standing rule (site files
and `prep.sh` only; no workflow, schema or methodology change).

## 0. Shared changes (go out with the first page that needs them)

`site/common.js` gains these:

- **Local times.** `fmtTs` stops printing UTC and shows the time in both origin countries, for
  example "17 Dec 2026, 9:39 am AEDT / 11:39 am NZDT". The browser's `Intl` does this, using
  `Australia/Sydney` and `Pacific/Auckland`, so daylight saving is handled.
  - Dates the bank states, which have no time, are shown as dates only, for example
    "16 December 2026".
  - Ages ("3 days old") stay as they are.
  - *(Question 6: which Australian zone.)*
- **Plain names.** One lookup turns internal labels into words. Raw codes stay in the
  downloads, never in page text.

  | Internal | On the page |
  |---|---|
  | `public_quote` | "Quote from the provider's website" |
  | `client_api` / `published_tariff` | "Calculated from the bank's published rate and fees (not a live quote)" |
  | `nrbt` | "National Reserve Bank of Tonga" ("Tonga's central bank" where space is short) |
  | `rbf` | "Reserve Bank of Fiji" |
  | `cbs` | "Central Bank of Samoa" |
  | `cost_pct` | "Cost, compared with the central bank's rate" |

- **`moreDetail(html, title, body)`**: a `<details>` block, so that every page collapses
  caveats the same way.
- **Responsive tables**: one wrapper with horizontal scroll and a sticky first column
  (provider), so wide tables work at phone width. CSS goes in `styles.css`.

## 1. Latest prices (push 1)

The page's question: **who gives my family the most?**

- **Grouping:** one section per destination (Tonga, Fiji, Samoa), then one table per origin
  ("From Australia", "From New Zealand"). The destination order is fixed (Tonga, Fiji, Samoa)
  and never depends on data values.
- **Headline:** amount received for **A$1,000 / NZ$1,000**, the one amount every provider is
  collected at. It is the first figure column and in bold.
- **Columns, in plain words:**

  | Column | Content |
  |---|---|
  | Provider | name, plus the option where relevant |
  | Your family receives | for 1,000 sent: the headline |
  | Fee | the fee as stated, or "not published" |
  | Cost compared with the central bank's rate | secondary |
  | How we got this price | short plain label |
  | When we checked | local time, and how old it is |

- **OrbitRemit in the same table, one row, clearly labelled.** At A$1,000 its stored rate and
  its first-transfer scenario have the *same* amount received: the converter rate is the
  new-customer rate. The only difference is the fee. So one row, not two:
  - **Label:** "OrbitRemit: new customers' first transfer (fee-free promotion)".
  - **Fee:** "0 on the first transfer".
  - **Cost:** the scenario's.
  - **One line under it:** "Later transfers: a $4 fee (Samoa $2, Fiji $1), at an exchange rate
    OrbitRemit does not publish, so no price is shown for returning customers."
  - The separate OrbitRemit scenario section below the tables goes. Its explanation, and the
    fee wording quoted exactly, move into a "more detail" block.
- **Row order:** alphabetical by provider name, never by amount or cost, until the fortnight
  ends (about 30 December). A sentence above the tables says so.
- **Other amounts** (200, 500, 5,000, 10,000; not every provider has each): one "Other amounts
  sent" `<details>` block per destination, holding the same columns.
- **Central bank reference rates:** kept at the bottom, renamed "Reference rates from the
  central banks", with plain names. The two notes that must sit beside them stay as one line
  each, with detail collapsed:
  - costs compare within one destination, not across destinations;
  - the NZD→Tonga offset.
- **"Collection status by provider"** moves to the **Data** page, under "Is collection working?".
  Latest keeps a one-line freshness statement at the top: "Newest prices checked …".
  *(Question 1.)*
- **Caveats:** one or two lines beside each figure. Here is what stays visible:
  - "Calculated, not a live quote", on ANZ rows;
  - "Excludes any fee the recipient's bank charges", on ANZ rows;
  - "Benchmark flagged", when it is set;
  - "May be overstated by about 1.2 points", on NZD→Tonga costs.

  Everything else (the reading-this-table paragraph, OrbitRemit's fee reasoning, the H2 defect
  note) moves into "more detail".

## 2. Coverage (push 2)

- **The full `PROVIDERS.md` is no longer included.** In its place goes a table generated at
  build time from the same file. `prep.sh` parses the register into `_data/providers.json`:

  | Column | Content |
  |---|---|
  | Provider | name |
  | Type | bank / money transfer company / specialist |
  | From | Australia, New Zealand |
  | Can it be observed? | see the categories below |
  | Reason | see the categories below |
  | Date checked | from the register |

- **"Can it be observed?" and "Reason" are derived by a fixed rule from the register's own
  columns,** never from the free-text Notes, which hold agent instructions and internal
  references:
  - **Collected now:** the connector is in the collector's registry.
  - **Observable, not collected yet:** Tier 1 or 2, not built.
  - **Not observable:**
    - "blocks automated access" (CAPTCHA/bot wall = Y, or Tier 3 with HTTP 403 in its column);
    - "prices only after logging in" (Account required = Y);
    - "the site asks automated collectors not to read it" (robots.txt = N);
    - "unreachable from the collector's cloud server" (BNZ, from the Tier cell).
  - **Unresolved:** anything the rule cannot place shows the register's Tier text as it stands,
    and the build prints a warning listing those rows, so nothing is guessed.

  *(Question 2.)*
- **Benchmark sources** get a short table: the three central banks, what each publishes, and
  the date checked.
- **Links** to the full register (`PROVIDERS.md` on GitHub) for anyone who wants the working
  detail.
- **The existing text** (no NZ bank collected; reachable is not collectable; the 2023 audit) is
  kept, shortened, and without codes: "Tier 3" → "cannot be observed"; "CLAIMS.md B13" →
  "a 2023 review of Send Money Pacific".

## 3. Methodology (push 3)

- **The full `docs/METHODOLOGY.md` is no longer included.** In its place goes a hand-written
  reader summary of about one screen, covering:
  - what is collected and when;
  - "amount received" first;
  - how cost is defined, in one formula and one sentence;
  - benchmarks (each destination's central bank, not comparable across destinations);
  - quotes compared with calculated prices;
  - freshness and gaps (never filled in);
  - the benchmark quality flag;
  - what the project never does.

  Each paragraph links to the section of the full document.
- **Drift guard:** a summary cannot be generated from prose. So `prep.sh` reads the version line
  of `docs/METHODOLOGY.md` into the manifest, and the page compares it with the version the
  summary was written for (v0.14). If they differ, the page shows a visible note: "The full
  methodology has been updated since this summary was written (v0.14 → v0.15); the full
  document is authoritative."
- **A link to the full document** on GitHub.
- **A short glossary:**
  - amount received;
  - benchmark (central bank rate);
  - calculated price;
  - quote;
  - carried forward;
  - flagged benchmark;
  - observable / not observable;
  - promotional rate;
  - first-transfer scenario.

  Other pages link to glossary entries in place of codes.

## 4. Data (push 4)

- **One combined download,** built by `prep.sh` with the reference implementation's output:
  - **Files:** `_data/observations-with-costs.csv` and `_data/observations-with-costs.dta`.
  - **Rows:** every stored row (providers, benchmarks, the 2023 audit and the NRBT history
    import), with the cost columns left-joined on `observation_id`. They are empty for rows that
    have no cost, as now.
  - **Cost column names:** prefixed and shortened to Stata's 32-character limit, for example
    `cost_pct`, `cost_status`, `cost_reason`, `cost_bench_source`, `cost_bench_rate`,
    `cost_bench_date`, `cost_bench_carried_fwd`, `cost_bench_age_days`,
    `cost_bench_match_basis`, `cost_bench_flag`.
  - **Stata 14 format:** pandas `to_stata(version=118)`, with `variable_labels` for every
    variable. Long text fields (`status_detail`, `notes`) are stored as strL. pandas and
    pyreadstat are already in `requirements.txt`, so there is no new dependency.
  - **Value labels:** not in this push, because the categorical fields are strings in the CSV.
    CLAUDE.md asks for them in *releases*. *(Question 4.)*
  - **Scenarios:** OrbitRemit's first-transfer scenarios stay a separate small file
    (`scenarios.csv`), linked beside the combined file. A scenario is not an observation.
    *(Question 3.)*
- **Data dictionary:** a new `docs/DATA-DICTIONARY.csv` with three columns: field, Stata label
  (80 characters or fewer), definition.
  - It has a label for **every** field, which the `.dta` needs.
  - It has **written definitions for about 22 fields**: `observation_id`,
    `collection_run_id`, `collected_at`, `provider_quote_timestamp`, `collection_method`,
    `origin_currency`, `destination_currency`, `amount_sent`, `amount_received`, `fee`,
    `fee_currency`, `provider_fx_rate`, `provider_id` and `provider_name_canonical`,
    `option_name_raw`, `availability_status`, `status_detail`, `rate_is_promotional`,
    `raw_payload_sha256` and `raw_payload_path`, `supersedes`, `benchmark_quality_flag`, and the
    cost columns.
  - The page renders it in place of the schema-only table. The schema-generated table moves
    into "more detail".
  - It is not in the schema, because editing the schema needs a version bump. One source feeds
    both the page and the `.dta` labels.
- **"Is collection working?"** (moved from Latest): the per-connector collection status, the
  run table with times in local time, and outages.
- **Existing links** (monthly files, `cost.csv`, schema, outages) stay, in "more detail".

## 5. Home and Over time (pushes 5 and 6)

- **The same treatment:** codes → plain words, UTC → local, caveats collapsed to one or two
  lines plus "more detail".
- **Over time:**
  - the legend and tooltip read "Quote" / "Calculated" in place of `client_api`;
  - the cost axis is titled "Cost compared with the central bank's rate, %".
- **No chart logic changes.**

## 6. Checks for every push

1. `PYTHON=.venv/bin/python sh site/prep.sh`, then `quarto render`, with no OJS errors on
   any page.
2. Chrome at **desktop (1280 px)** and **phone (390 px)** for the changed page:
   - no horizontal page overflow outside table wrappers;
   - headline readable without scrolling sideways;
   - `<details>` blocks open.
3. A grep of the rendered HTML for `cost_pct`, `public_quote`, `client_api`, `published_tariff`,
   `Tier [123]`, `CLAIMS`, `NRBT`, `RBF`, `CBS` and ` UTC` in reader-facing text. It must
   return nothing outside downloads, "more detail" source notes and the glossary.
4. Every figure shown is unchanged from the current page (spot-check amount received and cost
   against `cost.csv`).
5. Full pytest and `validate --strict`. They are not affected, but they are required for the
   push rule.
6. For the Data push: the `.dta` opens with pyreadstat, with matching row counts, labels present
   and the format version 118. The CSV and `.dta` row counts equal the store's.

## Questions

1. **Collection status:** move it to the Data page, as above, or keep it at the bottom of
   Latest? *I recommend the Data page,* with a one-line freshness statement kept on Latest.
2. **Coverage reasons:** derive them by the fixed rule from the register's columns, with
   unplaceable rows shown as the register states and a build warning? *I recommend yes.* The
   alternative is a new short "reader reason" column in `PROVIDERS.md`. That is cleaner text,
   but it changes a working document's table, all 40-odd rows, by hand.
3. **Combined download:** observations with costs only, and scenarios kept separate? *I
   recommend yes.*
4. **Value labels in the `.dta`:** leave them for the first release? *I recommend yes.*
5. **Code references:** remove them from reader text completely, or keep them only inside
   "more detail" as "source note: CLAIMS.md I14" links for researchers? *I recommend keeping
   them inside "more detail" only.*
6. **Local time:** Sydney time (AEDT/AEST) beside NZ time? Or Australia's other zones? *I
   recommend Sydney plus Auckland.*
