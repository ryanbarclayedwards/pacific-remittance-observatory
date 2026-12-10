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
