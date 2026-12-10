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
written as the round proceeds: **Task A is complete as of this version; Task B sections are
marked "pending" and will be filled in when that work is done.** One deliberate deviation from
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
13. Updated `CLAIMS.md` (G2, G7; new G8 for the selectolax release) and wrote this report.
    **No connector, workflow or requirements file was changed** (per the brief).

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

### 5.4–5.x Task B decisions

*Pending.*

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

Nothing under `archive/`, `store/` or `release/` was touched. No code, workflow or
requirements file was changed.

*Task B changes: pending.*

---

## 8. Claims register delta

| Claim | Before | After |
|---|---|---|
| G2 | Threshold VERIFIED; whether the workflow's own commits count as activity UNCHECKED | **RESOLVED (empirically)**: schedule still `active` about 89 days after the last human activity, with only bot `PushEvent`s in between (§3.2) |
| G7 | REFUTED on one data point (2h26m) | REFUTED on 89 data points: drift 1.08–20.47 h, median rising from 2.91 h (Sept) to 6.58 h (Dec) (§3.1) |
| G8 | (new) | VERIFIED: selectolax 1.0.0 (PyPI, 2026-10-03T15:23:41Z) replaced `selectolax.parser` with a module that raises `ImportError`, and 1.0.1/1.0.2 keep it (§3.5) |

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

---

## 10. Recommended next round

*Pending: written at the end of Task B.* Already clear from Task A: restart collection (§5.2)
before anything else, because every day costs unrecoverable data.
