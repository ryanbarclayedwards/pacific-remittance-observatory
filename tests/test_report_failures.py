"""collect/report_failures.py: every condition that hid the 2026-10-03 outage now alerts."""
from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from collect import report_failures as rf

NOW = datetime(2026, 12, 10, 20, 0, tzinfo=timezone.utc)
CIDS = ["benchmarks.nrbt", "orbitremit"]
OK_STEPS = {"tests": "success", "collect": "success", "validate": "success"}


def _row(cid, status, ts="2026-12-10T19:30:00+00:00"):
    return {"connector_id": cid, "availability_status": status, "collected_at": ts,
            "status_detail": "detail", "raw_payload_path": "archive/x.json.gz"}


def _write(store, name, rows):
    store.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(store / name, index=False)


def _eval(store, before, steps=OK_STEPS):
    return rf.evaluate(store, before, connectors=CIDS, steps=steps, now=NOW)


def test_healthy_run_has_no_alerts(tmp_path):
    store = tmp_path / "s"
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"), _row("orbitremit", "observed")])
    assert _eval(store, {}) == []


def test_zero_new_rows_is_red_even_with_fresh_history(tmp_path):
    store = tmp_path / "s"
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"), _row("orbitremit", "observed")])
    alerts = _eval(store, rf.snapshot(store))
    assert [a.title for a in alerts] == ["[collector] run collected zero observations"]
    assert alerts[0].red


def test_only_this_runs_rows_are_judged(tmp_path):
    """The old stub re-read the last stored run forever; an old healthy run must not mask today."""
    store = tmp_path / "s"
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"), _row("orbitremit", "observed")])
    before = rf.snapshot(store)
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"), _row("orbitremit", "observed"),
                                  _row("benchmarks.nrbt", "observed"), _row("orbitremit", "error")])
    alerts = _eval(store, before)
    assert [(a.title, a.red) for a in alerts] == [("[collector] orbitremit: error", False)]


def test_connector_writing_nothing_is_red(tmp_path):
    store = tmp_path / "s"
    # history: a fresh orbitremit observation (so it isn't stale); this run: nrbt only
    _write(store, "2026-12.csv", [_row("orbitremit", "observed", "2026-12-09T19:00:00+00:00"),
                                  _row("benchmarks.nrbt", "observed")])
    alerts = _eval(store, {"2026-12.csv": 1})
    titles = {a.title: a.red for a in alerts}
    assert titles["[collector] orbitremit: wrote no rows"] is True


def test_staleness_over_three_days_is_red(tmp_path):
    store = tmp_path / "s"
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"),
                                  _row("orbitremit", "observed", "2026-12-06T19:00:00+00:00"),
                                  _row("orbitremit", "error")])
    before = {"2026-12.csv": 1}
    titles = {a.title: a.red for a in _eval(store, before)}
    assert titles["[collector] orbitremit: stale (no observed row for more than 3 days)"] is True
    assert titles["[collector] orbitremit: error"] is False


def test_never_observed_counts_as_stale(tmp_path):
    store = tmp_path / "s"
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"), _row("orbitremit", "blocked")])
    titles = [a.title for a in _eval(store, {})]
    assert "[collector] orbitremit: stale (no observed row for more than 3 days)" in titles
    assert "[collector] orbitremit: blocked" in titles


def test_failed_step_is_red(tmp_path):
    store = tmp_path / "s"
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"), _row("orbitremit", "observed")])
    alerts = _eval(store, {}, steps={**OK_STEPS, "tests": "failure"})
    assert [(a.title, a.red) for a in alerts] == [("[collector] workflow step failing: tests", True)]


def test_check_exit_code(tmp_path, monkeypatch):
    store = tmp_path / "s"
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"), _row("orbitremit", "observed")])
    before = tmp_path / "before.json"
    rf.main(["snapshot", "--out", str(before), "--store-dir", str(store)])
    # nothing appended since the snapshot -> red
    assert rf.main(["check", "--before", str(before), "--store-dir", str(store),
                    "--now", NOW.isoformat()]) == 1


def test_open_issues_without_token_is_red_not_silent(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    store = tmp_path / "s"
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"), _row("orbitremit", "error"),
                                  _row("orbitremit", "observed")])
    before = tmp_path / "before.json"
    before.write_text("{}")
    assert rf.main(["check", "--before", str(before), "--store-dir", str(store),
                    "--now", NOW.isoformat(), "--open-issues"]) == 1


# --- source-freshness: a benchmark whose values have not moved (2026-12-13) -----------------
# 2026-12-09 Wed, 10 Thu, 11 Fri, 12 Sat, 13 Sun, 14 Mon.

UNCHANGED = "[collector] benchmarks.rbf: source values unchanged for 3+ business days"


def _bm(cid, day, cur, rate):
    return {"connector_id": cid, "availability_status": "observed",
            "collected_at": f"2026-12-{day:02d}T10:00:00+00:00", "origin_currency": cur,
            "provider_fx_rate": rate, "provider_quote_timestamp": f"2026-12-{day:02d}T00:00:00+00:00",
            "status_detail": "detail", "raw_payload_path": "archive/x.json.gz"}


def _freshness(tmp_path, rows, cids=("benchmarks.rbf",)):
    store = tmp_path / "s"
    _write(store, "2026-12.csv", rows)
    return [a for a in rf.evaluate(store, {}, connectors=list(cids), steps=OK_STEPS,
                                   now=datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc))
            if "unchanged" in a.title]


def test_moving_benchmark_has_no_freshness_alert(tmp_path):
    rows = [_bm("benchmarks.rbf", d, c, r) for d, rs in [(9, "1.50"), (10, "1.51"), (11, "1.52")]
            for c, r in [("AUD", rs), ("NZD", rs + "9")]]
    assert _freshness(tmp_path, rows) == []


def test_identical_three_business_days_opens_issue_not_red(tmp_path):
    rows = [_bm("benchmarks.rbf", d, c, r) for d in (9, 10, 11) for c, r in [("AUD", "1.5"), ("NZD", "1.2")]]
    alerts = _freshness(tmp_path, rows)
    assert [(a.title, a.red) for a in alerts] == [(UNCHANGED, False)]


def test_weekend_repeat_is_only_two_business_days(tmp_path):
    """The RBF pattern seen 11-14 Dec: Fri's rate repeated Sat and Sun, a new rate is not
    required for the weekend. Thu moved, so Thu/Fri/Mon are not all identical."""
    rows = [_bm("benchmarks.rbf", 10, c, "1.4") for c in ("AUD", "NZD")]
    rows += [_bm("benchmarks.rbf", d, c, "1.5") for d in (11, 12, 13, 14) for c in ("AUD", "NZD")]
    assert _freshness(tmp_path, rows) == []


def test_one_currency_moving_is_enough(tmp_path):
    rows = [_bm("benchmarks.rbf", d, "AUD", "1.5") for d in (9, 10, 11)]
    rows += [_bm("benchmarks.rbf", d, "NZD", r) for d, r in [(9, "1.2"), (10, "1.21"), (11, "1.22")]]
    assert _freshness(tmp_path, rows) == []


def test_provider_connectors_are_not_freshness_checked(tmp_path):
    rows = [_bm("orbitremit", d, "AUD", "1.5") for d in (9, 10, 11)]
    assert _freshness(tmp_path, rows, cids=("orbitremit",)) == []


def test_fewer_than_three_business_days_has_no_freshness_alert(tmp_path):
    rows = [_bm("benchmarks.rbf", d, c, "1.5") for d in (10, 11) for c in ("AUD", "NZD")]
    assert _freshness(tmp_path, rows) == []


def test_flagged_benchmark_row_opens_an_issue_not_red(tmp_path):
    """METHODOLOGY v0.14 section 2.3: one issue per bank, currency and publication date; green."""
    store = tmp_path / "s"
    flagged = {**_row("benchmarks.nrbt", "observed"), "benchmark_quality_flag": "true", "provider_name_raw": "NRBT",
               "origin_currency": "NZD", "source_last_updated": "2026-12-10T00:00:00+13:00",
               "observation_id": "b1", "status_detail": "Benchmark quality check: FLAGGED."}
    clean = {**flagged, "benchmark_quality_flag": "false", "origin_currency": "AUD", "observation_id": "b2"}
    _write(store, "2026-12.csv", [flagged, clean, _row("orbitremit", "observed")])
    alerts = _eval(store, {})
    assert [(a.title, a.red) for a in alerts] == [("[collector] benchmark quality flag: NRBT NZD 2026-12-10", False)]
    assert "FLAGGED" in alerts[0].body and "never corrected" in alerts[0].body


def test_rows_without_the_flag_column_raise_no_flag_alert(tmp_path):
    store = tmp_path / "s"
    _write(store, "2026-12.csv", [_row("benchmarks.nrbt", "observed"), _row("orbitremit", "observed")])
    assert _eval(store, {}) == []


# --- watched provider rates unchanged day to day (IMEX, maintainer decision 2026-12-24) ------

def _imex(day, cur, rate):
    return {"connector_id": "imex", "availability_status": "observed",
            "collected_at": f"2026-12-{day:02d}T23:40:00+00:00", "origin_currency": "NZD",
            "destination_currency": cur, "provider_fx_rate": rate,
            "status_detail": "detail", "raw_payload_path": "archive/x.json.gz"}


def _watch(tmp_path, rows, now_day):
    store = tmp_path / "s"
    _write(store, "2026-12.csv", rows)
    return [a for a in rf.evaluate(store, {}, connectors=["imex"], steps=OK_STEPS,
                                   now=datetime(2026, 12, now_day, 23, 50, tzinfo=timezone.utc))
            if "identical to the previous day" in a.title]


def test_imex_moving_rates_no_alert(tmp_path):
    rows = [_imex(10, "TOP", "1.29"), _imex(10, "WST", "1.54"), _imex(11, "TOP", "1.30"), _imex(11, "WST", "1.54")]
    assert _watch(tmp_path, rows, 11) == []


def test_imex_identical_to_previous_day_alerts_not_red_with_streak(tmp_path):
    rows = [_imex(d, c, r) for d in (9, 10, 11) for c, r in [("TOP", "1.29"), ("WST", "1.54")]]
    rows = [_imex(8, "TOP", "1.28"), _imex(8, "WST", "1.54")] + rows
    alerts = _watch(tmp_path, rows, 11)
    assert len(alerts) == 1 and not alerts[0].red
    assert alerts[0].title == "[collector] imex: rates identical to the previous day's"
    assert "3 consecutive collection days" in alerts[0].body and "a week" not in alerts[0].body


def test_imex_a_week_unchanged_says_tell_the_maintainer(tmp_path):
    rows = [_imex(d, c, r) for d in range(1, 9) for c, r in [("TOP", "1.29"), ("WST", "1.54")]]
    body = _watch(tmp_path, rows, 8)[0].body
    assert "8 consecutive collection days" in body and "before any `imex` cost is shown" in body


def test_imex_single_day_no_alert(tmp_path):
    assert _watch(tmp_path, [_imex(24, "TOP", "1.29"), _imex(24, "WST", "1.54")], 24) == []
