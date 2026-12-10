# Round 7 — three-month health check, then a public Quarto site

**Date:** 2026-12-10
**Scope:** (Task A) establish from the store, the commit log and GitHub's public API whether the
scheduled collector ran unattended from 2026-09-10 to today, settle CLAIMS G2 empirically, and
record per-connector status and any OrbitRemit page/promotion change; (Task B) build a Quarto
site in `site/`, deployed by GitHub Actions to GitHub Pages, preceded by promoting Round 4's
cost_pct code into `normalise/reference/`.

**Explicitly out of scope:** fixing any connector (breakage is a finding this round, not a
task); enabling Pages or pushing the deploy workflow before the maintainer has previewed the
site locally and approved it.

This report follows `docs/REPORTING.md` and assumes no memory of this session. It is being
written as the round proceeds. **This version covers Task A, the maintainer's mid-round
second brief (restart collection, then make silent failure impossible, then record the
outage), cost_pct, and the site up to local preview.** Deploying the site waits for the
maintainer's approval of the local preview. One deliberate deviation from
REPORTING.md's structure: a §0 holding the approved plan, at the maintainer's request, so the
plan sits next to its outcome rather than in a session scratch directory that will not survive.

**Outcome of Task A in one line:** the workflow fired on 89 of 90 scheduled days and every run
reported `success`, **but real collection stopped after the 2026-10-02 run.** From the next run
onwards, every run committed only a heartbeat. The cause: `requirements.txt` is unpinned, and
selectolax 1.0.0 (released 2026-10-03 15:23 UTC) made `from selectolax.parser import
HTMLParser` raise `ImportError`. That import is at the top of the NRBT connector, which
`collect/run.py` imports at module level, so the whole collector failed to start. Four separate
layers then hid the failure. G2 is resolved: the workflow's own commits do keep the schedule
alive.

---

## 0. Plan, as approved 2026-12-10

Copied from the session scratchpad (`plan-round-07.md`) so it survives. The text below is what
the maintainer approved. The maintainer's answers follow it.

### 0.1 Things found while planning that change the brief

1. **There is no Python reference implementation of cost_pct.** `normalise/reference/` is
   empty, and nothing in the repository computes cost_pct. The formula exists only as text in
   METHODOLOGY §2.2. The brief says the site must use the existing implementation and must not
   do new arithmetic, so the site cannot show cost_pct until a reference implementation
   exists.
2. **`release/` is empty.** No release has been cut, so the Data page can only link to the
   store CSVs (and the schema). It will say plainly that there is no tagged release yet.
3. **Coverage is thin, and the site will show that.** The local store's connectors were
   OrbitRemit AUD→TOP (`public_quote`), the NRBT benchmark, the NRBT historical backfill and the
   2023 manual audit import. `collect/anz_nz/` and `collect/providers/` are empty, so "Latest
   prices" will probably show one provider. Home and Coverage will say so up front.
4. **Quarto 1.11.9 is already installed** at `/usr/local/bin/quarto`.
5. `gh` is not on this shell's PATH, and git is now 2.50.1 (it was 2.24.3 in Round 6).

### 0.2 Task A — health check (read-only except this report)

1. `git pull`.
2. Runs, from two sources checked against each other: the commit log (every `collect:` and
   `heartbeat:` commit by `pro-collector`), and GitHub's public, unauthenticated REST API
   (`actions/workflows` for the `state` field; `actions/runs` for start time and conclusion).
   Compute the runs completed, the first and last dates, each missing day, and cron drift
   (G7).
3. G2: if commits run unbroken to today, record that the workflow's own commits count as
   activity; if they stop, record when and that they do not.
4. Per connector: observed / error / blocked counts, and the first date of any status change.
5. OrbitRemit: compare archived payloads over the period, covering table structure, promo rate
   and promo threshold.
6. Stop and send the headline before building anything for Task B.

### 0.3 Task B — the Quarto site in `site/`

Six pages: Home, Latest prices, Over time, Coverage, Data, Methodology. Methodology is an
`{{< include >}}` of `docs/METHODOLOGY.md`, not a copy. `site/prep.sh` byte-copies `store/`
CSVs and `schema/` into a gitignored `site/_data/`. The OJS cells only read, filter and sort;
they do no arithmetic on prices. Charts use Observable Plot through Quarto's built-in OJS,
which loads Plot and d3 from the jsDelivr CDN in the visitor's browser. Latest prices shows
amount received first, then the fee as recorded (a null shows as "not stated by source", never
0), then cost_pct, collection method, collected_at and the promotional flag. Benchmarks get
their own table. Non-observed rows show their status. Over time shows the 2023 manual audit
and the 2026 automated series as distinct series with a labelled break, faceted by corridor.
The Coverage claim ("the cheapest corridor specialists in 2023 are largely unobservable now")
is checked against the audit data and PROVIDERS.md and entered in CLAIMS.md before it appears
on the page.

**Rebuild trigger:** a separate `.github/workflows/site.yml` on `workflow_run` of `collect`
(success only), plus `workflow_dispatch` and `push` on `site/**`. It is not a job in
`collect.yml`, so a Quarto or Pages failure can never turn a collection run red, delay its
commit or trip its failure step, and `collect.yml` stays as it ran. Trade-off: `workflow_run`
only fires from the copy on the default branch, and stops if the schedule is disabled.
**Held back until the maintainer approves the local preview:** `site.yml` is not pushed and
Pages is not enabled. PRE-PUBLICATION-CHECK.md runs in full before publishing.

**Quarto on this Mac (Intel, no Homebrew):** already present. To install fresh, download the
macOS `.pkg` from https://quarto.org/docs/download/ and run it, then run `quarto check`.
Preview with `cd site && ./prep.sh && quarto preview`.

### 0.4 Maintainer's answers

- **Q1 — cost_pct: option (b), build it first.** Round 4 Task C already computed cost_pct
  for the 780 matched audit rows and compared it to the audit's own figures (0.988
  correlation, 110/110 cheapest-provider agreement). Find that code and promote it into
  `normalise/reference/` as the canonical implementation, with Round 4's reported results as
  the regression fixture. It goes in a separate commit from the site. **If Round 4's code
  can't be found or doesn't reproduce those numbers, stop and report — do not rewrite from
  METHODOLOGY §2.2.** Where the fee is null (OrbitRemit), cost_pct stays uncomputed and the
  site says why. Where the benchmark is carried forward, the site shows the flag.
- **Q2 — commit straight to `main`**, small and single-concern.
- **Q3 — citation:** Edwards, Ryan Barclay (2026). *Pacific Remittance Observatory*
  [dataset]. Development Policy Centre, Crawford School of Public Policy, Australian National
  University. https://github.com/ryanbarclayedwards/pacific-remittance-observatory. Accessed
  [date]. Add the commit hash or release tag to cite alongside the access date, and a
  `CITATION.cff` in the repo root.
- **GitHub API check approved**: unauthenticated, read-only, mind the 60-requests-an-hour
  limit, and archive the responses as evidence.

---

## 2. What I did

1. Read `CLAUDE.md` v2, `CLAIMS.md` v2, `reports/06-live.md`, `docs/REPORTING.md` and
   `docs/PRE-PUBLICATION-CHECK.md`, then wrote the plan (§0) and waited for approval.
2. `git pull`: fast-forward from `53b8e86` to `3a569ca`, 89 new commits.
3. Classified every commit since `53b8e86` (evidence: `scratch/round-07/commit-log.txt`).
4. Queried GitHub's public REST API without a token: the workflows list, two pages of runs,
   issues, jobs for three runs, repository events, and two `rate_limit` reads. That is 9
   rate-limited requests of the 60/hour allowance (`rate_limit` reads are not counted). Raw
   responses are saved under `scratch/round-07/evidence/github-api/`, hashed in its
   `SHA256SUMS`. The user agent was `pacific-remittance-observatory-healthcheck
   (+https://github.com/ryanbarclayedwards/pacific-remittance-observatory)`.
5. Computed each run's scheduled slot, cron drift and duration
   (`scratch/round-07/runs-analysis.txt`).
6. Found that archive and store rows stop after 2026-10-02 although runs continue. Tried to
   read the Collect step's log; GitHub returns `403` for job logs without authentication (§6).
7. Read `collect/run.py`, `collect/archive.py`, both connectors and
   `collect/report_failures.py` to work out how a run can produce nothing at all and still
   report `success`.
8. Checked PyPI's public JSON API for releases of every package in `requirements.txt` (plus
   `httpcore` and `numpy`) between 2026-09-25 and 2026-10-04. Only `selectolax` 1.0.0
   (2026-10-03T15:23:41Z) and a `pandas` 3.1.0rc0 pre-release (not installed by plain pip)
   fall in the window.
9. Downloaded the selectolax 0.4.13, 1.0.0 and 1.0.2 CPython 3.12 manylinux wheels (no
   install, listing only) into the session scratchpad. In 1.0.0, the compiled `parser`
   extension is gone, replaced by a pure-Python `selectolax/parser.py` that raises
   `ImportError` unconditionally. The same is true in 1.0.2. The shim files are saved under
   `scratch/round-07/evidence/pypi/`.
10. **Reproduced the failure:** in a fresh Python 3.12 venv (session scratchpad), `pip install
    -r requirements.txt` resolved `selectolax 1.0.2` and `httpx 0.29.0`, and `python -c
    "import collect.run"` failed with the `ImportError` quoted in §6. The import only defines
    things, so no collection ran and nothing in the repository was written
    (`scratch/round-07/import-repro.txt`).
11. Parsed all 26 archived OrbitRemit payloads (2026-09-09 to 2026-10-02) with the connector's
    own pure `parse_comparison_table()`. I checked table shape, promotional rate, cap and the
    page's promotional wording, and cross-checked each payload's store rows
    (`scratch/round-07/orbitremit-archive-comparison.txt`, `orbitremit-promo.txt`).
12. Counted store rows by connector, status and day from 2026-09-10 onwards
    (`scratch/round-07/connector-status.txt`).
13. Updated `CLAIMS.md` (G2, G7; new G8 for the selectolax release) and wrote this report's
    Task A sections (commit `7e0d53b`). **During Task A, no connector, workflow or
    requirements file was changed** (per the brief). The maintainer pushed it with the new
    token after a stale Keychain credential was cleared (§6).

*Second brief (maintainer, after Task A): "pin everything, then make silence impossible, then
record the outage, then cost_pct, then the site."*

14. **Pinned every requirement** (`278c816`). The CI run logs need authentication, so the
    versions the 2 October run installed are not recoverable. I did not extract the Keychain
    token to read them: it was given to git, not to this session. Instead I pinned the newest
    versions verified together in a clean Python 3.12 venv with `selectolax<1.0`
    (`httpx==0.29.0`, `jsonschema==4.26.0`, `openpyxl==3.1.5`, `pandas==3.1.2`,
    `pyarrow==26.0.1`, `pyreadstat==1.3.8`, `pytest==9.2.0`, `selectolax==0.4.13`). The test
    suite passed 50/50 and `collect.run` imported. The full transitive freeze is in
    `scratch/round-07/pip-freeze-py312.txt`. Pushed from this session's shell: the Keychain
    supplied the new token without a prompt.
15. **Connector imports isolated** (`29daaee`). `collect/run.py` imports each connector inside
    its own guard. An import or run-time failure archives the traceback as an artefact and
    writes an `error` row that traces to it. A run that writes zero rows exits 1.
16. **Health gate** (`6925b41`). `collect/report_failures.py` was rewritten, `collect.yml` was
    updated, and pytest now runs in the collect job. Details in §3.6.
17. **pytest on every push** (`tests.yml`) and **an alert self-test** (`alert-selftest.yml`),
    both in `cb182fb`. Pushing them ran both on GitHub: the self-test went green and opened
    issues #1 and #2 as `github-actions[bot]`; the test runs passed (§3.6).
18. **Outage and defect recorded** (`098c523`). METHODOLOGY v0.7 → v0.8 ("Collection
    outages", §4), new `docs/collection-outages.csv`, CLAIMS H1 (the outage) and H2 (the
    `promotion_detail` defect), and CHANGELOG notes.
19. **cost_pct** (`310b713`). Found Round 4's code, re-ran it, confirmed it reproduces every
    published number, and promoted its arithmetic unchanged into
    `normalise/reference/cost.py`, with the committed Round 4 output as the regression
    fixture (§3.7).
20. **Coverage claim checked before use**: CLAIMS C5 (`fd95ed3`). **CITATION.cff**
    (`259e75e`).
21. **The site** (`d3fd534`, committed locally, **not pushed**). Rendered locally with Quarto
    1.11.9. The Chrome extension was not connected, so I checked every page by running Chrome
    headless against a local static server: screenshots, and the rendered DOM scanned for
    OJS errors (none). I fixed what the screenshots showed: clipped chart labels, a too-tall
    cost column, and the Home outage text cut to one sentence (§3.8).
22. Wrote `.github/workflows/site.yml`. It is **not committed and not pushed** (§3.8, §5.4).
23. Ran `docs/PRE-PUBLICATION-CHECK.md` over the tracked tree and the rendered site (§3.9).

---

## 3. Findings

### 3.1 Scheduled runs, 2026-09-10 to 2026-12-10

The cron is `0 19 * * *` (19:00 UTC daily). A run's **slot** is the most recent 19:00 UTC at
or before its start. GitHub never fires early, so a run can only belong to its own slot or an
earlier one.

| Measure | Value | Source |
|---|---|---|
| Workflow `state` at 2026-12-10 | **`active`** | `actions/workflows` |
| Runs recorded (all event `schedule`) | **89** | `actions/runs`, `total_count: 89` |
| Conclusions | **89 × `success`** (0 failure, 0 cancelled) | `actions/runs` |
| First run | `34532136518`, started 2026-09-10T21:25:49Z (slot 2026-09-10) | `actions/runs` |
| Last run | `48225094786`, started 2026-12-09T04:00:07Z (slot 2026-12-08) | `actions/runs` |
| Slots 2026-09-10 to 2026-12-08 | 90 | arithmetic |
| Slots with no run | **1**, between 2026-12-01 and 2026-12-03; which one cannot be determined (see below) | `actions/runs` |
| Slot 2026-12-09 (19:00 UTC on 9 Dec) | Not yet run at 2026-12-10T06:07Z. Pending, not counted as a gap: drift has reached 20.5 h | `actions/runs` |
| Commits since `53b8e86` | 89: 22 `collect:` + 66 `heartbeat:` by `pro-collector`, plus 1 `Update README.md` by the maintainer (2026-09-11T09:24+10:00, made via GitHub's web UI) | `git log` |
| Runs that produced data | **23** (slots 2026-09-10 to 2026-10-02; the 09-10 run's `collect:` commit predates `53b8e86`) | commit log + store |
| Runs that produced only a heartbeat | **66** (slots 2026-10-03 to 2026-12-08, less the missing slot) | commit log |
| Issues ever opened | **0** | `issues?state=all` |

**The one missing slot.** Runs `46914998291` (started 2026-12-02T15:28:25Z) and `47191970391`
(started 2026-12-03T20:04:31Z) can each be assigned to either of two adjacent slots. The first
is either 20.5 h late for the 12-01 slot or impossible for 12-02, since it started before
19:00 on 12-02. So it belongs to 12-01, and the slot with no run is 12-02, *unless* the second
run was a 25-hour-late 12-02 run and the 12-03 slot was the one dropped. The API does not say
which slot a run was queued for. Either way: one slot, no run, early December.

**Commit-message dates are not slot dates.** The Commit step writes `$(date -u +%Y-%m-%d)` at
commit time. Once drift pushed runs past midnight UTC (from October onwards, increasingly
often), a message's date is the day *after* the slot. For example, `heartbeat: 2026-12-02` is
the 12-01 slot's run. Anything that counts days from commit messages will double-count or skip
days near midnight; count from `collected_at` or the API's `run_started_at` instead.

**Cron drift (adds to G7):**

| Month (by slot) | Runs | Min drift | Median | Max | Runs > 6 h late |
|---|---|---|---|---|---|
| 2026-09 | 21 | 2.18 h | 2.91 h | 4.73 h | 0 |
| 2026-10 | 31 | 2.25 h | 3.67 h | 6.12 h | 1 |
| 2026-11 | 30 | 3.49 h | 5.44 h | 13.85 h | 13 |
| 2026-12 | 7 | 1.08 h | 6.58 h | 20.47 h | 4 |

Drift grew over the period. Every run took 44–106 seconds once started.

### 3.2 G2 — settled: the workflow's own commits keep the schedule alive

Per GitHub's docs (CLAIMS G2), a public repository's scheduled workflows are disabled after 60
days with no repository activity. The last activity by a person was the maintainer's README
edit on **2026-09-11** (09:24 AEST, i.e. 2026-09-10T23:24Z). Sixty days after that is
**2026-11-09/10**. The schedule kept firing every day through 2026-12-09, about **89 days** after
the last human activity. The API reports the workflow `active`, not `disabled_inactivity`. The
repository events API (which returned events back to 2026-11-10) shows 23 events, all
`PushEvent` by `github-actions[bot]`, and nothing else.

**Conclusion: G2 RESOLVED.** Commits pushed by the scheduled workflow itself, with
`GITHUB_TOKEN`, count as repository activity for the inactivity clock. Caveat: commits and the
runs that produced them always happened together here, so this test cannot say whether the
*commit* or the *run* is what resets the clock. It shows only that "a daily run that pushes a
daily commit" is enough. The heartbeat step guarantees that combination.

### 3.3 Per connector, 2026-09-10 onwards (store rows)

| Connector | observed | error | blocked | First non-observed | Last row |
|---|---|---|---|---|---|
| `orbitremit` | 216 | 0 | 0 | — | 2026-10-02 |
| `benchmarks.nrbt` | 44 | 2 | 0 | 2026-09-29 | 2026-10-02 |
| *every connector, from 2026-10-03* | 0 | 0 | 0 | **no rows at all** | — |

Both `error` rows are network timeouts, quoted in full in §6. NRBT recovered on the next run
each time (2026-09-30, 2026-10-02). From 2026-10-03 **neither connector wrote any row, not even
an error row, and no archive artefact was written**. The archive's last files are dated
2026-10-02 for both providers. This is not an upstream change at either provider. Both stopped
on the same day for one shared reason (§3.5).

Per-day detail (2026-09-10 to 2026-10-02): OrbitRemit 9 `observed` rows each day (18 on 09-10,
when there were two runs); NRBT 2 `observed` rows (AUD→TOP, NZD→TOP) each day, except 09-29 and
10-01 (1 `error` row each). One `collection_run_id` per day, except 2026-09-10 (2). On weekends
the NRBT page still shows Friday's rates. Those rows are recorded `observed` with
`source_last_updated` = the Friday date. That is a faithful re-observation of what the page
displayed, not a carry-forward. `benchmark_is_carried_forward` is null on every row: Round 6's
resolver is not wired into the connector, as Round 6 recorded.

### 3.4 OrbitRemit — structure and promotion unchanged through 2026-10-02

All 26 archived payloads (two each on 09-09 and 09-10 from manual runs) parse without error.
The same nine amounts appear every day (5, 10, 25, 50, 100, 500, 1000, 5000, 10000 AUD), the
page title is unchanged, and the page always carries its promotional wording ("promotional",
"new customer", "first $500"). The number of `self.__next_f.push` streaming chunks alternates
between 4 and 5 from day to day. The parser handles both, so I read this as serialisation
noise, not a redesign.

**The promotion's structure is exactly constant:** for every payload, the standard rate implied
by the 1000, 5000 and 10000 AUD rows (`(received(N) − received(500)) / (N − 500)`) is identical
to four decimals. That confirms the 500 AUD cap held. And the promotional rate (the 500 AUD
row) is **exactly 5.00% above** that standard rate on every one of the 26 days. Only the level
moved, with the AUD/TOP market:

| Date | Promo rate (≤500 AUD) | Implied standard rate | Premium |
|---|---|---|---|
| 2026-09-09 (first) | 1.7348 | 1.6522 | 5.00% |
| 2026-09-16 | 1.7026 | 1.6215 | 5.00% |
| 2026-09-23 | 1.6911 | 1.6105 | 5.00% |
| 2026-09-30 | 1.6684 | 1.5889 | 5.00% |
| 2026-10-02 (last) | 1.6710 | 1.5914 | 5.00% |

These are derived from archived payloads for this report only; they are not stored
observations. Every day is in `scratch/round-07/orbitremit-promo.txt`. Nothing is known about
the page after 2026-10-02: no collection ran.

**A data-quality defect this exposed (recorded, not fixed).** Every OrbitRemit row's
`promotion_detail` text quotes fixed figures: "~1.7336 TOP/AUD" for the promotional rate and
"~1.6511 TOP/AUD" for the standard rate. They are literals in
`collect/orbitremit/connector.py` (`_promotion_fields`), taken from the 2026-09-10 table, and
are not recomputed from each day's payload. By 2026-10-02 the actual rates were 1.6710 and
1.5914. The free-text field therefore carries numbers that did not come from that row's
archived artefact, which is the substance of CLAUDE.md §1.1, even though the numeric columns
(`amount_received`, `provider_fx_rate`) are correct. The boolean `rate_is_promotional` is right
on every row. See §5.3.

### 3.5 Why collection stopped: a four-layer silent failure

**Layer 1: an unpinned dependency broke import.** `requirements.txt` lists bare package names
with no versions. `collect/benchmarks/nrbt/connector.py` line 28 is `from selectolax.parser
import HTMLParser`. selectolax 1.0.0 (PyPI upload 2026-10-03T15:23:41Z, between the last good
run at 2026-10-02T22:49Z and the first heartbeat run at 2026-10-03T21:59Z) removed that
backend. `selectolax/parser.py` is now a stub whose only executable statement is `raise
ImportError(DEPRECATION_MESSAGE)`. 1.0.1 (2026-10-17) and 1.0.2 (2026-10-22) keep the stub.
Reproduced locally (§2.10).

**Layer 2: the per-connector guard doesn't cover import time.** `collect/run.py` imports
*both* connectors at module level, before its per-connector `try/except` runs. So the NRBT
connector's import error also took OrbitRemit down, although OrbitRemit doesn't use selectolax.
`python -m collect.run --all` died before any fetch, so no archive file and no error row were
written. That is also why the `except` branch's message ("recording as an error and
continuing") never printed. It is also inaccurate: that branch records nothing.

**Layer 3: the job stays green.** The Collect step has `continue-on-error: true`. The API
reports such a step's conclusion as `success` (all 11 steps show `success` in the jobs data for
runs `37074501725`, 10-02, good; `37156925646`, 10-03, first silent run; and `48225094786`,
12-08). Validate passes trivially when there is nothing new to validate. The Commit step
then wrote a heartbeat, which is indistinguishable at a glance from a healthy idle day.

**Layer 4: failure reporting can't see it.** `collect/report_failures.py` is a Round 2 stub. It
reads the newest store CSV, takes the *last* `collection_run_id` in it, and prints that run's
non-`observed` rows. It never opens an issue (its own docstring says so). Because no new rows
were written, it re-examined the 2026-10-02 run every day and printed "no failures".

**Net effect:** 66 consecutive days with no observation, no error row, no red run and no
issue. CLAUDE.md §4.1's repair loop never received a failure. **The local test suite would
not have caught it:** the local Python 3.8 environment has selectolax 0.3.29, and `pytest` does
not run in `collect.yml` at all.

### 3.6 Silence made impossible: what now happens on each failure

| Failure | Before (2026-10-03 to 2026-12-10) | Now |
|---|---|---|
| A connector cannot import | Whole collector dead; nothing written | That connector: archived traceback + `error` row; others run normally |
| A connector raises at run time | Logged to stderr; nothing written | Archived traceback + `error` row |
| A connector writes an error/blocked row | Printed only if it was in the *last stored* run | Issue opened or commented; run not red |
| A registered connector writes no row | Invisible | Issue + **red** |
| The run writes zero rows | Heartbeat commit; green | Heartbeat (G2 only, message says "COLLECTION PRODUCED NOTHING") + issue + **red**; `collect.run` also exits 1 |
| No observed row for a connector in more than 3 days | Invisible | Issue + **red** |
| Tests, Collect or Validate step fails | Collect masked by `continue-on-error` | Issue + **red** (collection still runs) |
| Issue delivery itself fails | n/a | **Red** |

"This run's rows" is computed against a snapshot of per-file row counts taken before Collect.
The store is append-only, so new rows are always at the end of a file. Issues are deduplicated
by title: an open issue with the same title gets a comment. They are opened with the
workflow's own `GITHUB_TOKEN` (`issues: write`), with no other credential.

**Verified on GitHub, not only locally:** `alert-selftest.yml` ran on push (run `48491436685`,
`success`). It used a fixture store (`tests/fixtures/alert-selftest/`), never `store/`: no fake
row entered the append-only data, so there was nothing to revert. It forced (1) a connector
error, which opened issue #1 "[collector self-test] orbitremit: error" with the run not red,
and (2) a zero-observation run, which opened issue #2 "[collector self-test] run collected
zero observations" with exit code 1, as asserted. `tests.yml` passed on GitHub's Python 3.12 for
`cb182fb`, `098c523` and `310b713`. New tests: `tests/test_run.py` (import isolation, schema
validity of failure rows, registry metadata vs connector constants) and
`tests/test_report_failures.py` (every condition above). The suite went from 50 to 73 tests,
all passing.

**Not yet verified:** a real collect run with all of this in place. No collect run has started
since the pins were pushed: the 2026-12-09 slot had not fired by about 07:10 UTC on 12-10, and
the next slot is 19:00 UTC on 2026-12-10. See §10.

### 3.7 cost_pct: Round 4's code found, reproduced exactly, promoted unchanged

Round 4's code was `scratch/round-04/task_c_comparison.py`, with its committed row-level output
`scratch/round-04/task_c_full_comparison.csv`. Run unchanged against today's store (a copy
writing to the session scratchpad, since the original overwrites its committed output):

| Round 4 reported | Re-run 2026-12-10 |
|---|---|
| 780 of 1,188 rows matched a same-day NRBT rate | 780 / 1,188 |
| Pearson vs the audit's own Cost_PP: 0.988 | 0.9878 |
| Both positive: 97.7% | 0.9769 |
| Mean difference −0.44 pp (median −0.47, std 0.85) | −0.4439 (median −0.4683, std 0.8489) |
| Same cheapest provider in 110/110 date×corridor groups | 110 / 110 |
| Mean within-day Spearman 0.998 | 0.9979 (needs `scipy`, not a project dependency; installed in the scratch venv only) |
| Row-level `cost_pct_nrbt` | identical for all 1,188 rows (same nulls; max absolute difference 0.0) |

`normalise/reference/cost.py`: `cost_pct_value()` is `compute_row`'s arithmetic verbatim.
Around it are only (a) closure gates returning `None` plus a status and plain-English reason
(`not_observed`, `amount_received_missing`, `fee_unknown`, `no_benchmark`), and (b) the
benchmark join through Round 6's resolver. With carry-forward off, the join is exactly Round
4's. With it on (the default), the 408 weekend and holiday audit rows resolve, every one
flagged `benchmark_is_carried_forward = true` with `benchmark_age_days` ≥ 1. Today's store
gives 1,188 computed (780 same-day + 408 carried forward) and 226 `fee_unknown` (every
OrbitRemit row). Derived values are written to a file the caller names (the site writes
`site/_data/cost.csv`), never to `store/`. Regression fixture:
`tests/golden/round04_task_c_cost_pct.csv`, extracted unchanged from Round 4's committed CSV.
`tests/test_reference_cost.py` (8 tests) pins the module to it row by row and to the headline
statistics.

The `fee_unknown` gate was not in Round 4's code (every audit row has a fee), so it changes no
validated figure. The maintainer's brief required it.

### 3.8 The site

Six pages, in `site/`. The site displays data and never creates it:

- `site/prep.sh` byte-copies `store/observations/*.csv`, `schema/observation.schema.json` and
  `docs/collection-outages.csv` into a gitignored `site/_data/`. It then runs
  `python -m normalise.reference.cost` to produce `cost.csv`, and writes a manifest (file
  names, the commit hash and the build time). That is all it does.
- The Observable JS cells read, filter, sort, group and join. The only computations are on
  dates (days old, which segment of consecutive days a point belongs to) and counts (days a
  provider delivered the most). Nothing is computed on a price.
- Methodology and the provider register are `{{< include >}}`d from `docs/METHODOLOGY.md` and
  `PROVIDERS.md` at build time.

Page by page:
- **Home:** what it is and is not; last updated (newest `collected_at` and newest observed
  row); build commit; the outage in one sentence. The sentence changes automatically once
  `docs/collection-outages.csv` gets an end date.
- **Latest prices:** collection status per provider (last attempt, result, age of the newest
  price; "68 days old" today). Then the newest observed row per provider × corridor × amount
  × option × method. Columns: amount received (bold, the headline); fee ("Not stated by
  source" when null); cost_pct ("Not computed: fee not stated", with the full reason on hover
  and in a note; the carried-forward flag when it applies); collection method in words;
  collected_at with age; promotional yes / no / not recorded. `promotion_detail`'s numbers are
  deliberately not shown (H2). The NRBT benchmark is in its own table. 2023 audit rows are
  excluded from "latest" and point to Over time.
- **Over time:** quoted exchange rate. 2023 audit as blue hollow circles; 2026 OrbitRemit as
  orange filled circles and lines, at an amount the user chooses; the NRBT benchmark as a grey
  line. There is a dashed "Methodological break" rule and a grey outage band. Lines are drawn
  only between consecutive days, so nothing bridges the outage or the 2023 wave gap. Also a
  cost_pct panel (2023 audit only; carried-forward days as hollow diamonds) and table views
  for both charts.
- **Coverage:** plain-language tiers; the C5 finding, with its table computed live from the
  store (who delivered the most on how many audit days) and each provider's current status;
  what that implies (the figures shown probably overstate what a well-informed sender pays;
  hence no market average); then `PROVIDERS.md` in full.
- **Data:** links to every monthly CSV (site copy, and the same file at the build commit on
  GitHub), the outage register, `cost.csv` (labelled derived), and the schema. "Releases:
  none yet." "Licence: none chosen yet." A dictionary generated from the schema. A citation
  carrying the build commit.
- **Methodology:** METHODOLOGY v0.8, included.

Chart colours use the reference palette's slots 1 and 2 (blue and orange). Those slots are
documented as passing all-pairs colour-vision checks in light and dark mode. The palette
validator script could not be run because Node is not installed. Light-mode orange is below
3:1 contrast, which is why every chart has a table view and a legend.

**Rebuild trigger chosen: a separate `site.yml` on `workflow_run` of `collect`**, plus
`workflow_dispatch` and `push` to `main` on the site's own inputs. It is not a job in
`collect.yml`: the collector must survive unattended, so a Quarto or Pages failure must never
turn a collection run red, delay its commit or trip its health gate. It rebuilds on any
collect conclusion, not only success. Since Round 7, a collect run can commit data *and* go red
(for example one connector stale), and the site must then show that data with its age. The
workflow checks out `main` rather than the triggering SHA, so it gets the collector's own new
commit. It pins Quarto 1.11.9, the previewed version. Trade-offs, also noted in the file:
`workflow_run` only fires from the default branch's copy, and it stops if the schedule is
disabled.

### 3.9 Pre-publication check (`docs/PRE-PUBLICATION-CHECK.md`), run 2026-12-10 before any site publication

Full output: `scratch/round-07/prepub-check.txt`.

| Check | Result |
|---|---|
| Inventory: new tracked files since `53b8e86` outside archive/store | Only this round's files (report, evidence, collector hardening, workflows, tests and fixtures, reference module, docs, CITATION.cff, site source) |
| Named individuals / correspondence markers | None (one hit is the checklist's own command) |
| Internal strategy language | Only previously-reviewed hits (the Round 6 removal note in CHANGELOG; the EMPR review's "no exit strategy" finding, B12) |
| Credentials | None. New hits are references to the workflow's own `secrets.GITHUB_TOKEN` and an `Authorization: Bearer {token}` header template in `report_failures.py`; no token value anywhere. No token-shaped string (`ghp_…`, `github_pat_…`) in any tracked file |
| Absolute paths | No new `/Users/` path. `reports/07-site.md` and `scratch/round-07/import-repro.txt` contain a `/private/tmp/...` session-scratch path in a quoted traceback: reveals nothing, and left as a verbatim record |
| Unrelated data | None (no `hm-ds/`, `.dta`, `.do`) |
| Rendered site (`site/_site/`) | No tokens or local paths. The only email addresses are copyright notices of open-source authors inside Quarto's bundled OJS runtime, which licences require to stay |
| Personal email in evidence | `scratch/round-07/evidence/github-api/runs_p1.json` includes the maintainer's address as the author of the 2026-09-11 README commit. It is already public in this repository's commit metadata (G6), so this is not a new disclosure |
| Push target | `https://github.com/ryanbarclayedwards/pacific-remittance-observatory.git` |

### 3.10 Further findings made while building (recorded, not fixed)

1. **Unexplained jumps in the NRBT NZD historical series.** Day-to-day changes above 3%, all
   parsed from one archived backfill file
   (`archive/nrbt/2026/09/09/0bca3100….json.gz`), for example: 2023-11-27 1.4999 (next day
   1.4265); 2024-02-02 1.5117; 2025-03-14 1.4533; **2025-05-19 to 2025-06-05 at about 1.551**
   (then 1.4212); 2026-09-07 1.5473 (next day 1.3897). Not investigated. They could be NRBT's
   own publication errors or a backfill parsing problem. None falls in the 2023 audit
   windows, so §3.7's validation is unaffected. The site shows them as stored, with a note.
2. **The schema's `collection_method` enum lacks `client_api`** (`published_tariff`,
   `public_quote`, `manual_audit` only), though METHODOLOGY v0.3 and CLAUDE.md §3 define it.
   Any future `client_api` connector would fail validation. Surfaced by the site's dictionary.
3. **Only 2 of the schema's 48 fields carry a written description.** There is no data
   dictionary beyond types. The site says so plainly rather than inventing definitions.
4. **The benchmark loader keys live NRBT rows by the UTC date of `collected_at`**
   (`load_published_rates_from_store`, Round 6). The live connector re-observes Friday's rate
   on weekends, and runs land around 21:00–06:00 UTC (the next morning in Tonga). So a live
   weekend row is treated as "published that day", not as a carry-forward. No displayed
   cost_pct is affected today (every 2026 provider row is `fee_unknown`), but it will matter
   once a 2026 provider has a stated fee. Keying by `source_last_updated` would be the
   natural fix (§5.7).
5. **No licence file.** The data and code are public but unlicensed.

---

## 4. Decisions I made

1. **Did not fix anything** (no pin, no import change, no workflow change), as the brief
   requires. *Reversible; it is inaction.* The collector is still down as of this report: every
   future 19:00 UTC run will be another heartbeat until something changes. See §5.1.
2. **Archived API evidence under `scratch/round-07/evidence/`, not `archive/`.** *Reversible.*
   `archive/` holds collection payloads that observations trace to (CLAUDE.md §2.1, §1.2), and
   these are not observations. `scratch/round-NN/` is where earlier rounds kept evidence for
   claims (e.g. `scratch/round-01/claims/`). Each file is sha256-hashed in a `SHA256SUMS`
   alongside it.
3. **Attributed runs to slots by "most recent 19:00 UTC before start".** *Reversible.* This is
   the only rule consistent with GitHub never firing early. §3.1 shows where it leaves a real
   ambiguity.
4. **Reproduced the failure by import only, in a throwaway venv outside the repository.** *N/A,
   a verification method.* Running `collect.run` itself, even locally, would have fetched,
   archived and appended to the store, which is collection, not a health check.
5. **Counted the OrbitRemit promotion's 5.00% premium and cap from the archive for this
   report only.** *Reversible.* No such figure was written to `store/`.
6. **Pinned the newest verified versions rather than the 2 October versions**, because the
   latter are only in authenticated logs. *Reversible.* Pinning top-level packages only;
   transitive dependencies (`httpcore`, `numpy` and others) still float (§5.5).
7. **Health gate thresholds:** a single connector `error`/`blocked` row alerts but does not
   turn the run red; everything that means silence or staleness does. *Reversible.* An honest
   error row is the system working, and a red X every time NRBT times out would train
   everyone to ignore red. Three days of errors trips staleness, which is red.
8. **Proved alert delivery with a fixture-store self-test instead of "force a failure, then
   revert".** *Reversible.* It is a deviation from the brief's wording, not its intent. A
   forced failure in a real run would have written a deliberate error row into the
   append-only store permanently. The self-test exercises the same issue-opening code with the
   same token and permissions, can be re-run any time, and leaves nothing to revert.
9. **The heartbeat still commits when nothing was collected** (it keeps G2's keepalive), but
   now says so in the commit message, and the run fails red.
10. **cost_pct's default is carry-forward on**, per CLAUDE.md §1.1's benchmark exception, with
    the flag carried on every result. Round 4's same-day join is one flag away
    (`--no-carry-forward`). *Reversible.*
11. **The site loads the store in the visitor's browser**: all monthly files for Over time
    from 2023, and 2026-09 onwards for Latest. That is a few MB, with no server.
    *Reversible.*
12. **Committed the site locally but did not push it or `site.yml`.** That keeps everything
    site-related going out together after the maintainer's preview approval. The urgent
    collector fixes were pushed immediately.

---

## 5. Decisions I did not make

### 5.1 Did the collector run unattended for three months, and if not, when and why did it stop?

**The workflow ran unattended for three months; the collector did not.** GitHub fired the
schedule on 89 of the 90 days from 2026-09-10 to 2026-12-08, never disabled it, and recorded
every run as `success`. But **collection stopped after the 2026-10-02 run**: 23 days of real
data (2026-09-10 to 2026-10-02), then 66 runs that each committed only a heartbeat. **Why:**
`requirements.txt` is unpinned. selectolax 1.0.0, released on PyPI at 2026-10-03 15:23 UTC,
turned `selectolax.parser` into a module that raises `ImportError`. The NRBT connector imports
it, and `collect/run.py` imports every connector at module level, so the collector could not
start at all and OrbitRemit died with it. `continue-on-error`, the heartbeat commit and a
failure reporter that only re-reads the last stored run then hid this for 66 days (§3.5).

**Longest unbroken run of daily observations in the store:** 24 consecutive calendar days,
2026-09-09 to 2026-10-02, for OrbitRemit. For NRBT the streak breaks at the 2026-09-29 and
2026-10-01 timeouts.

The gap from 2026-10-03 onwards is permanent for OrbitRemit: a live quote cannot be observed
retrospectively, and CLAUDE.md §1.1 forbids filling it. For NRBT, a later backfill could add
rows with a new `collection_run_id` if NRBT's historical series covers those dates, as Round 4
did for 2017–2026.

### 5.2 How, and when, to restart collection

The brief says not to fix connectors this round, and I haven't. But every day this waits is
another day of OrbitRemit data that can never be recovered, so it is the most time-sensitive
decision in this report. Options:

- **(a) Pin `selectolax<1.0` in `requirements.txt`, as its own commit, now.** One line, no
  connector code touched, and it restores tonight's run. Dependency pinning arguably sits
  outside "fixing a connector". Downside: it defers the move to lexbor, and the pin goes
  stale.
- **(b) Swap the NRBT connector to `selectolax.lexbor.LexborHTMLParser`**, with golden tests
  against historical NRBT fixtures (CLAUDE.md §4.1 steps 1–4). This is the proper repair, but
  it is a connector change, so it needs its own round or explicit approval.
- **(c) Both:** (a) now, (b) as the next repair-loop round.

**Recommendation: (c).** Alongside it, pin *every* package in `requirements.txt` to the
versions last known good. Then fix the silent-failure layers, each as its own small commit:
per-connector imports inside the `try` (so one connector's import cannot kill the others); an
error row per connector when it raises; `report_failures` judging today's run rather than the
last stored run; and a Collect step whose failure is visible, for example a run that writes
zero rows for every connector failing the job after the commit. None of this has been done.

### 5.3 OrbitRemit's frozen `promotion_detail` figures

Options: (a) the connector computes the promotional and implied standard rates from each day's
table, as new code going forward; (b) drop the numbers from the text and keep only the
qualitative description and the boolean; (c) in either case, issue correction rows for
2026-09-11 to 2026-10-02 (`supersedes` + `correction_reason`, never in-place edits).
**Recommendation: (b) going forward**, because a derived "implied standard rate" is itself an
unobserved estimate. Correction rows are a maintainer call. Meanwhile the site will show
`rate_is_promotional` and **not** reproduce `promotion_detail`'s numbers (§9).

### 5.4 Approve the site, then deploy

After previewing locally (instructions in the chat reply), the maintainer either approves or
asks for changes. On approval: push `d3fd534` and `site.yml` (the push will need the
`workflow` scope, which the new token has), then set Settings → Pages → Source to "GitHub
Actions". The first deploy can then be started from Actions → site → Run workflow.
**Recommendation:** approve once the outage wording and the Coverage page read as intended.
Those are the two places where the site makes a statement rather than showing a row.

### 5.5 Pin transitive dependencies too?

Today only the eight top-level packages are pinned. A breaking release of a transitive
dependency (`httpcore`, `numpy`, `anyio`…) could still break collection. The health gate would
now catch it within a day, though. Options: (a) leave as is; (b) commit the full freeze
(`scratch/round-07/pip-freeze-py312.txt`) as a `constraints.txt` used by CI.
**Recommendation: (b)**, in its own commit.

### 5.6 NZD benchmark jumps (§3.10.1)

Options: (a) check the archived backfill table by hand for those dates; (b) compare against
another public source for NZD/TOP on those dates (a check, not a substitution: CLAUDE.md §6.5);
(c) leave them as published. **Recommendation: (a) first.** If the parse is wrong, it is a
backfill bug to repair with new rows; if NRBT published those numbers, record it as a source
finding.

### 5.7 Benchmark date keying (§3.10.4) and the `client_api` enum (§3.10.2)

Both are small changes with contract implications: the first changes which rows count as
carried forward; the second is a schema change needing a version bump and a CHANGELOG
migration note (§1.6). **Recommendation:** do both before the next connector is built, each
as its own commit.

### 5.8 A data dictionary and a licence

The site cannot do better than "type only" for 46 of 48 fields until definitions are written.
Writing them is a schema/docs change (§1.6). The licence is an institutional decision (ANU) the
maintainer should make before the site is promoted.

---

## 6. Errors and anomalies

**The import failure, reproduced** (Python 3.12, `pip install -r requirements.txt` resolving
selectolax 1.0.2; last three lines of the traceback):
```
  File "/private/tmp/claude-501/s/425984598729/scratchpad/venv312/lib/python3.12/site-packages/selectolax/parser.py", line 13, in <module>
    raise ImportError(DEPRECATION_MESSAGE)
ImportError: Modest backend is deprecated since selectolax 1.0. The engine has not been updated since 2021, while lexbor has been available since 2021 and is actively developed. Modest is outdated, not maintained, contains bugs and does not follow modern HTML5 standards. Please use lexbor backend instead: `from selectolax.lexbor import LexborHTMLParser`. The APIs are nearly identical, so in most projects swapping the import is all that's needed.
```
selectolax 1.0.0's `parser.py`, in full except blank lines (the 1.0.0 message is shorter than
1.0.2's):
```
"""Removed Modest backend."""
DEPRECATION_MESSAGE = (
    "Modest backend is deprecated since selectolax 1.0. "
    "It's outdated, not maintained, contains bugs and does not follow modern HTML5 standards. "
    "Please use lexbor backend instead: "
    "`from selectolax.lexbor import LexborHTMLParser`."
)
raise ImportError(DEPRECATION_MESSAGE)
```

**Job logs need authentication.** `GET /repos/.../actions/jobs/{job_id}/logs` for the
2026-10-03 run's job returned `logs http 403` without a token. So the CI-side traceback was not
read directly. The maintainer can confirm it by opening run `37156925646` → job `collect` →
step "Collect" in a signed-in browser.

**The two NRBT `error` rows**, `status_detail` verbatim:
```
2026-09-29T22:51:00Z  connection failed fetching https://www.reservebank.to/index.php/financial-system/financial-markets/exchange-rates: ConnectTimeout: timed out
2026-10-01T23:00:37Z  connection failed fetching https://www.reservebank.to/index.php/financial-system/financial-markets/exchange-rates: ConnectTimeout: timed out
```

**Local PyPI check, first attempt:** Python 3.8's `urllib` failed TLS verification
(`ssl.SSLCertVerificationError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed:
unable to get local issuer certificate (_ssl.c:1108)`). It is a local Python.org-installer
certificate issue, not a PyPI problem. I re-fetched with `curl`.

---

## 7. Repository changes

| File | Change | Why |
|---|---|---|
| `reports/07-site.md` | Created | This report |
| `CLAIMS.md` | Edited: G2, G7; new G8 | §8 |
| `scratch/round-07/commit-log.txt` | Created | Every commit `53b8e86..3a569ca`, hash/date/author/subject |
| `scratch/round-07/runs-analysis.txt` | Created | Per-run slot, start, drift, duration, conclusion |
| `scratch/round-07/connector-status.txt` | Created | Store counts by connector/status/day |
| `scratch/round-07/orbitremit-archive-comparison.txt`, `orbitremit-promo.txt` | Created | Per-payload parse, shape, promo analysis |
| `scratch/round-07/import-repro.txt` | Created | Reproduced traceback |
| `scratch/round-07/evidence/github-api/*` | Created | Raw API responses + `SHA256SUMS` |
| `scratch/round-07/evidence/pypi/*` | Created | selectolax PyPI metadata, 1.0.0/1.0.2 `parser.py` stubs + `SHA256SUMS` |

Task A: nothing under `archive/`, `store/` or `release/` was touched, and no code, workflow
or requirements file was changed. After the second brief:

| File | Change | Why |
|---|---|---|
| `requirements.txt` | Exact pins | §2.14, G8 |
| `scratch/round-07/pip-freeze-py312.txt` | Created | Full transitive freeze of the verified environment |
| `collect/run.py` | Rewritten | Per-connector import isolation; failure → archived traceback + error row; exit 1 on zero rows |
| `collect/report_failures.py` | Rewritten | Health gate (§3.6) |
| `.github/workflows/collect.yml` | Edited | pytest step; store snapshot; health gate with `--open-issues`; `issues: write`; heartbeat message |
| `.github/workflows/tests.yml` | Created | pytest + store validation on every push/PR |
| `.github/workflows/alert-selftest.yml` | Created | Proves alert delivery against a fixture store |
| `tests/test_run.py`, `tests/test_report_failures.py` | Created | 15 tests for the above |
| `tests/fixtures/alert-selftest/2026-12.csv` | Created | Self-test fixture, clearly marked, outside `store/` |
| `docs/METHODOLOGY.md` | v0.7 → v0.8 | §4 "Collection outages" |
| `docs/collection-outages.csv` | Created | Machine-readable outage register (O1, open) |
| `CHANGELOG.md` | Edited | Migration notes |
| `CLAIMS.md` | Edited | C5; section H (H1, H2) |
| `normalise/reference/__init__.py`, `normalise/reference/cost.py` | Created | Canonical cost_pct (§3.7) |
| `tests/test_reference_cost.py`, `tests/golden/round04_task_c_cost_pct.csv` | Created | Regression against Round 4 |
| `CITATION.cff` | Created | Maintainer's citation; GitHub "Cite this repository" |
| `site/*` | Created (committed, not pushed) | The website (§3.8) |
| `.gitignore` | Edited | `site/_data/`, `site/_site/`, `site/.quarto/` |
| `.github/workflows/site.yml` | Written, **not committed** | Held for approval |
| `scratch/round-07/*` | Created | Evidence: API responses after the push, site data recon, pre-publication check output |

Still untouched: `archive/`, `store/`, `release/`. No stored row was modified.

---

## 8. Claims register delta

| Claim | Before | After |
|---|---|---|
| G2 | Threshold VERIFIED; whether the workflow's own commits count as activity UNCHECKED | **RESOLVED (empirically)**: schedule still `active` about 89 days after the last human activity, with only bot `PushEvent`s in between (§3.2) |
| G7 | REFUTED on one data point (2h26m) | REFUTED on 89 data points: drift 1.08–20.47 h, median rising from 2.91 h (Sept) to 6.58 h (Dec) (§3.1) |
| G8 | (new) | VERIFIED: selectolax 1.0.0 (PyPI, 2026-10-03T15:23:41Z) replaced `selectolax.parser` with a module that raises `ImportError`, and 1.0.1/1.0.2 keep it (§3.5) |
| C5 | (new) | VERIFIED WITH A CORRECTION: every 2023 cheapest provider is unobservable now; on AU→Tonga it was mostly Ria (a global MTO), not a corridor specialist (§3.8) |
| H1 | (new) | OPEN: outage O1 from the 2026-10-03 slot until collection resumes |
| H2 | (new) | OPEN known defect: OrbitRemit `promotion_detail` quotes frozen 2026-09-10 figures; fix forward only |

---

## 9. Confidence flags

- **The CI-side cause is inferred from strong circumstantial evidence plus a local
  reproduction, not read from the CI log** (403 without a token). The timing fits to within
  hours, the stub raises unconditionally, a clean 3.12 install reproduces it, and nothing else
  in `requirements.txt` released in the window. I am confident, but the log is the direct
  evidence, and it is one browser click away for the maintainer.
- **Which early-December slot was dropped** (12-02 or 12-03) is not determinable from the API
  (§3.1).
- **G2's mechanism**: the test cannot separate "the bot's commit counts" from "the run counts",
  because they always co-occurred (§3.2). The events API window began at 2026-11-10, so
  2026-09-11 to 2026-11-09 relies on the commit log alone for "no other activity". Stars,
  forks and watchers would not appear in the commit log; the events that were visible were bot
  pushes only.
- **OrbitRemit's 4-vs-5 streaming chunks** are read as serialisation noise because the parse is
  unaffected. I did not diff the payloads' HTML beyond that.
- **The promotional premium "exactly 5.00%"** is to two decimals of a ratio of rounded table
  values. It is an observation about the table, not a claim about OrbitRemit's pricing policy.
- **The fix is unverified in a real collect run.** Pins, isolation and the health gate are
  tested locally (73/73) and on GitHub (tests.yml, the self-test), but no scheduled or manual
  collect run has executed them yet.
- **The site was checked headlessly, not in an interactive browser.** Screenshots and DOM
  showed no OJS errors, but hover tooltips, the radio/select inputs and dark mode were not
  exercised interactively. Plot marks use fixed light-mode hex colours, so dark mode shows the
  light palette on a dark surface. That is legible, but not the palette's dark steps.
- **Coverage page provider statuses are hand-transcribed** from `PROVIDERS.md` (checked
  2026-09-09) into the page's status map. They will drift if `PROVIDERS.md` changes without
  the page being updated; the counts beside them are computed live.
- **The palette validator was not run** (no Node). The two slots used are the documented
  passing pair.
- **The NZD benchmark jumps' cause is unknown** (§3.10.1).

---

## 10. Recommended next round

1. **Confirm collection has resumed**: the first collect run after `278c816`. Either wait for
   19:00 UTC on 2026-12-10, or run Actions → collect → Run workflow now. Expect a green run,
   new `archive/` files and observed rows for both connectors, and no `[collector]` issue. One
   exception to expect: if NRBT times out on that run, it will raise an NRBT error issue *and*
   a red staleness issue, because its newest observed row would still be 2026-10-02.
   Then record O1's end in `docs/collection-outages.csv` and CLAIMS H1 from that run's
   `collected_at`.
2. **Deploy the site** on approval (§5.4).
3. **Repair-loop round:** move the NRBT connector to `selectolax.lexbor` (with golden tests
   against historical fixtures), then lift the `<1.0` pin. Fix H2 forward.
4. Constraints file for transitive pins (§5.5); the NZD jump investigation (§5.6); benchmark
   keying and the `client_api` enum (§5.7).
5. Maintainer decisions: a data dictionary and a licence (§5.8).

**Deliberately left undone:** no connector repaired (NRBT still on the old selectolax
backend, pinned), no stored row corrected (H2 is fix-forward only), no backfill of NRBT for the
outage, no Stata `.do` for cost_pct, the site not deployed and Pages not enabled.
