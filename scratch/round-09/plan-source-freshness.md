# Plan: source-freshness check for benchmarks

**Status: APPROVED by the maintainer 2026-12-13 and built** (`collect/report_failures.py`,
`tests/test_report_failures.py`). Holiday false alarms accepted (see below).

Requested 2026-12-13. The current staleness gate only asks whether we collected an observed row
in the last 3 days. It does not ask whether the source moved. A stuck page, or a connector
reading a static block, would pass it indefinitely.

## Change (one PR, one concern)

`collect/report_failures.py`: add a condition to `evaluate()`.

- **Scope:** benchmark connectors only (`connector_id` starting `benchmarks.`, currently
  `benchmarks.nrbt` and `benchmarks.rbf`). Provider quotes are out of scope. A promotional rate
  can legitimately sit still, and nobody asked for that.
- **Rule:** for each benchmark connector, take its `observed` rows from the whole store and
  group them by UTC collection date. Keep only Monday to Friday, and take the last value per
  day for each `origin_currency`. If the connector's **three most recent business days have
  identical `provider_fx_rate` for every origin currency it publishes**, raise an alert.
  - Every currency must be identical, not just one. A whole published table stuck at one value
    is the failure we are looking for, and this guards against one currency happening to round
    to the same four decimals.
  - Business days are Monday to Friday with no holiday calendar. Christmas, Boxing Day and New
    Year will produce a false alarm in a short-week year. One issue, deduplicated by title,
    seemed a cheaper failure than maintaining two public-holiday calendars. **Maintainer
    decision 2026-12-13: accepted.** Expect a possible alert around 25-28 December and
    1 January; check the archived payload's published date and close it.
- **Effect:** opens an issue (`[collector] <cid>: source values unchanged for 3+ business
  days`). It does **not** turn the run red, matching how an honest error row is treated. The
  body lists the dates, the published date the source states (`provider_quote_timestamp`), the
  values, and the artefact paths, so the maintainer can tell "page stuck" from "connector
  reading the wrong thing".
- The docstring's condition table gains one row.

`tests/test_report_failures.py`: new cases on synthetic store frames.
1. Values move daily, so no alert.
2. Identical on Wed, Thu, Fri, so alert.
3. Identical Fri, Sat, Sun, Mon is only two business days, so no alert. This is the case seen
   on 11–13 Dec with RBF.
4. One currency identical and the other moving, so no alert.
5. A provider connector (`orbitremit`) with identical values is ignored.
6. Fewer than 3 business days of history, so no alert.

No change to the schema, METHODOLOGY, workflows, store or archive. On approval it qualifies for
the standing push rule (CLAUDE.md §4), which I would use only after the tests and the strict
validator pass.

## Not in this plan

- **Fiji site flag ("benchmark of unconfirmed freshness").** You asked for it "until this is
  resolved". The RBF investigation (`scratch/round-09/rbf-freshness.txt`) found no fault: the
  source date is recorded, the values moved from 10 to 11 December, and the repeat is the
  weekend. The suspicion came from my own misreading in `connector-health-20261213.md`, which
  is now corrected. So I recommend not adding the flag. It would put an unfounded doubt on the
  public site. If you still want it, it is a separate site/ PR.
