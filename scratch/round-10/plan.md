# Round 10 plan: Wise and ANZ (Australia) connectors, awaiting maintainer approval

Requested 2026-12-13. Triage: `reports/08-expansion.md` §3.1, `scratch/round-08/triage/{wise,anzau}/`,
and the PROVIDERS.md "approved for a later round" table. Nothing is built yet.

Two PRs, one per connector, then `reports/10-providers.md`. Each connector touches `collect/`
plus its golden tests and fixtures in `tests/`, adds its `CONNECTORS` entry, and updates its
PROVIDERS.md row. No schema, METHODOLOGY or workflow change is expected. If one turns out to
be needed, I stop and ask. Each push goes under the standing rule only after the tests and
the strict validator pass. Before writing either connector I re-check robots.txt live.

## 1. Wise (Tier 2, `public_quote`), AUD→FJD and NZD→TOP

- **Source.** `https://wise.com/au/currency-converter/aud-to-fjd-rate` and
  `https://wise.com/nz/currency-converter/nzd-to-top-rate`, one plain GET each. The page's
  `__NEXT_DATA__` JSON holds `props.pageProps.model.comparisonTable`, with `sendAmount: 1000`
  and a `quotes` list.
- **Wise's own quote only.** The parser selects exactly one entry, where `alias == "wise"`. It
  reads only `rate`, `fees`, `receivedAmount` and `dateCollected` from it. Every other entry
  (WU, Remitly, CBA, ANZ, BNZ, Kiwibank and others) is never read into a variable, stored or
  used (CLAUDE.md §1.4). The `comparisonTable` header is used only to confirm `sendAmount ==
  1000` and the currencies. Zero matching entries, or more than one, gives a parse error and an
  error row, never a fallback. A test asserts that no competitor value reaches any output field.
- **Amount: 1,000 only.** The page's amount parameter is not tried.
- **Row.** amount_sent 1000, fee = `fees` in the sending currency, amount_sent_includes_fee =
  true, and amount_received = `receivedAmount`. Coherence is checked at parse time: (1000 −
  fee) × rate ≈ received, as triage found (1451.06). Mismatch gives an error row.
  provider_quote_timestamp = Wise's own `dateCollected`. funding_method is **null**, because
  the page doesn't state a pay-in method.
- **Golden fixtures.** The two Round 8 triage bodies.

## 2. ANZ (Australia) (Tier 1, `client_api`), AUD→FJD and AUD→TOP

- **Source.** The rates come from `https://www.anz.com/productdata/fxrates/fxrates.asp`, an
  unauthenticated JSONP feed that the page's own script calls, with no key or token. Robots
  has no rule against it. The fees come from `https://www.anz.com.au/content/dam/anzcomau/configs/tools/fx.js`.
  Both are archived. TT sell is used, with the feed's `effectiveDate` as
  provider_quote_timestamp.
- **Option.** Internet Banking, sent **in foreign currency**, under A$10k, with fee A$0 from
  `fx.js`. The A$7 "sent in AUD" option has no published rate (the receiving bank converts),
  so it cannot be reconstructed. It is recorded in PROVIDERS.md, not collected, and never
  averaged with the other option (§6 item 2).
- **Fee date.** `fee_schedule_date` is **null**. The file's `"effectiveDate": "2016/12/19"`
  is never used as the schedule's date. It is noted in status_detail as the file's own field.
- **Amounts.** 200, 500 and 1,000, BNZ's convention, so the bank sits on Wise's 1,000 point.
  Reconstructed, not live: same wording as BNZ.
- **Golden fixtures.** The Round 8 triage feed and `fx.js`.

## Decisions for you

1. **ANZ AUD→WST (Samoa).** The approved row lists it, but the project has no Samoa benchmark,
   so cost could never be computed and Samoa would be a new corridor. **I recommend FJD and
   TOP now, and WST only alongside a Samoa benchmark in a later round.** Say if you want WST
   now regardless, as rows with cost "not computed: no benchmark".
2. **Wise's archived page contains the competitors' quotes.** §1.2 requires the raw response
   archived as-is, and `archive/` is public in git. So every Wise run republishes Wise's data
   about other firms as a by-product, though nothing reads it. **I recommend archiving the full
   raw page.** Trimming it would break the "pure function of the archived file" guarantee.
   Record this in PROVIDERS.md and the report. The alternative is not to build Wise.
3. **Reachability from Actions (the BNZ finding).** Neither source has been fetched from
   GitHub Actions. The first scheduled run after each push is the test, and the usual three
   strikes apply. ANZ is the explicit test of the "banks from a cloud collector" finding:
   whichever way it goes, I record it in CLAIMS I10 and PROVIDERS.md. To learn this sooner,
   the collect workflow has a manual trigger. Running it needs `gh` logged in, or you clicking
   "Run workflow". Otherwise I wait for the schedule.

## Report

`reports/10-providers.md`: what was built and the evidence; the competitor-data rule and how it
is tested; the undated fee table; the first scheduled run's result for each; and what this
round did not do.
