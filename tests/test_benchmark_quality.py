"""Benchmark quality flag (METHODOLOGY v0.14 section 2.3; collect/benchmark_quality.py).

The thresholds are tested against NRBT's real archived history workbook, and the store/archive
lookup against a temporary store and archive -- never the repository's own store.
"""
import csv
import io
import json
from datetime import date

import pandas as pd
import pytest

import collect.archive as archive_mod
from collect.archive import archive_bytes, read_archived_bytes
from collect.backfill_nrbt_historical import CURRENCY_OFFSETS, MID_BLOCK_START
from collect.benchmark_quality import MAX_GAP_DAYS, annotate, move_check, published_date
from normalise.validate import build_validator, load_schema

BASE = {"AUD": 0.6290, "NZD": 0.7475, "USD": 0.4061, "FJD": 0.9308}


def scaled(**pct):
    return {c: v * (1 + pct.get(c, 0) / 100) for c, v in BASE.items()}


# --- the pure rule -----------------------------------------------------------------------

def test_one_row_moving_alone_is_flagged():
    r = move_check(scaled(NZD=-9.5), BASE, "NZD")
    assert r.status == "flagged" and r.move_pct == pytest.approx(-9.98, abs=0.01)
    assert set(r.others) == {"AUD", "USD", "FJD"}


def test_whole_table_moving_together_is_clean():
    """26 January 2017: AUD, NZD and USD all fell about 14% together (CLAIMS H3 update)."""
    r = move_check(scaled(AUD=-13, NZD=-13, USD=-13, FJD=-13), BASE, "NZD")
    assert r.status == "clean"


@pytest.mark.parametrize("move,expected", [(2.9, "clean"), (-2.9, "clean"), (3.0, "flagged"), (-3.0, "flagged")])
def test_three_percent_threshold(move, expected):
    import math
    cur = dict(BASE, NZD=BASE["NZD"] * math.exp(move / 100))  # an exact log move
    assert move_check(cur, BASE, "NZD").status == expected


def test_another_currency_moving_one_percent_or_more_makes_it_clean():
    import math
    cur = dict(BASE, NZD=BASE["NZD"] * 0.9, USD=BASE["USD"] * math.exp(0.01))
    assert move_check(cur, BASE, "NZD").status == "clean"
    cur["USD"] = BASE["USD"] * math.exp(0.0099)
    assert move_check(cur, BASE, "NZD").status == "flagged"


def test_no_shared_other_currency_is_not_checkable():
    assert move_check({"NZD": 0.6}, {"NZD": 0.7, "AUD": 0.6}, "NZD").status == "not_checkable"
    assert move_check({"AUD": 0.6}, {"AUD": 0.6}, "NZD").status == "not_checkable"


def test_published_date_reads_iso_and_old_nrbt_page_text():
    assert published_date({"provider_quote_timestamp": "2026-12-16T00:00:00+00:00"}) == date(2026, 12, 16)
    assert published_date({"source_last_updated": "2026-12-16T00:00:00+13:00"}) == date(2026, 12, 16)
    assert published_date({"source_last_updated": "10 December 2026"}) == date(2026, 12, 10)  # CLAIMS H5
    assert published_date({}) is None


# --- the thresholds against NRBT's archived history ----------------------------------------

HIST = "archive/nrbt/2026/09/09/0bca3100bd6ac8a784b2d8f7fbace9588aaee644770905c603802fc9e06f0962.json.gz"


def _history():
    book = pd.read_excel(io.BytesIO(read_archived_bytes(archive_mod.ARCHIVE_ROOT.parent / HIST)),
                         sheet_name=None, header=None)
    days = {}
    for sheet, df in book.items():
        lo, hi = (int(x) for x in sheet.split(" to "))
        for idx, d in pd.to_datetime(df.iloc[6:, 0], errors="coerce").items():
            if pd.isna(d) or not lo <= d.year <= hi:
                continue
            v = {c: pd.to_numeric(df.iloc[idx, MID_BLOCK_START + CURRENCY_OFFSETS[c]], errors="coerce")
                 for c in ("AUD", "NZD", "USD")}
            if all(pd.notna(x) for x in v.values()):
                days[d.date()] = {c: float(x) for c, x in v.items()}  # last row wins on a repeated date
    return sorted(days.items())


def _simulate(days, origin):
    """The rule as annotate() applies it: compare with the last day not flagged (a not-checkable
    day counts as not flagged), not checkable beyond MAX_GAP_DAYS."""
    ref, out = None, {}
    for d, rates in days:
        if ref is None:
            ref = (d, rates)
            continue
        if (d - ref[0]).days > MAX_GAP_DAYS:
            out[d] = "not_checkable"
            ref = (d, rates)
            continue
        res = move_check(rates, ref[1], origin)
        out[d] = res.status
        if res.status != "flagged":
            ref = (d, rates)
    return out


def test_history_flags_the_h3_nzd_spikes_and_never_aud():
    days = _history()
    nzd = {d for d, s in _simulate(days, "NZD").items() if s == "flagged"}
    aud = {d for d, s in _simulate(days, "AUD").items() if s == "flagged"}
    assert aud == set()
    # each one-day spike raises exactly one flag; the day the rate returns is clean
    for spike, back in [((2023, 11, 27), (2023, 11, 28)), ((2024, 2, 2), (2024, 2, 5)),
                        ((2025, 3, 14), (2025, 3, 17)), ((2026, 9, 7), (2026, 9, 8))]:
        assert date(*spike) in nzd and date(*back) not in nzd
    assert date(2025, 5, 19) in nzd
    assert date(2017, 1, 26) not in nzd  # the whole table moved together


# --- annotate(): store and archive lookup on a temporary store ------------------------------

COLS = ["observation_id", "connector_id", "origin_currency", "availability_status", "collected_at",
        "provider_quote_timestamp", "source_last_updated", "raw_payload_path", "benchmark_quality_flag",
        "status_detail"]


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path / "archive")
    store = tmp_path / "store"
    store.mkdir()
    rows = []

    def add(day, rates, flag=""):
        _, path = archive_bytes("bank", "https://example.test", 200, {}, json.dumps(rates).encode())
        rows.append({"observation_id": f"o{len(rows)}", "connector_id": "benchmarks.test", "origin_currency": "NZD",
                     "availability_status": "observed", "collected_at": f"{day}T09:00:00+00:00",
                     "provider_quote_timestamp": f"{day}T00:00:00+00:00", "source_last_updated": "",
                     "raw_payload_path": str(path.relative_to(tmp_path)), "benchmark_quality_flag": flag,
                     "status_detail": ""})
        with (store / "2026-12.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, COLS)
            w.writeheader()
            w.writerows(rows)

    def check(day, rates):
        row = {"connector_id": "benchmarks.test", "origin_currency": "NZD", "availability_status": "observed",
               "status_detail": "Published."}
        annotate([row], current_rates=rates, today=date.fromisoformat(day), rates_from_body=json.loads,
                 bank="Test bank", store_dir=store, archive_root_parent=tmp_path)
        return row

    return add, check


def test_annotate_flags_and_never_touches_the_rate(env):
    add, check = env
    add("2026-12-14", BASE)
    row = check("2026-12-15", scaled(NZD=-9.9))
    assert row["benchmark_quality_flag"] is True
    assert row["status_detail"].startswith("Published. Benchmark quality check")
    assert "FLAGGED" in row["status_detail"] and "not corrected" in row["status_detail"]
    assert "provider_fx_rate" not in row  # annotate never writes a rate


def test_one_bad_day_raises_one_flag(env):
    add, check = env
    add("2026-12-14", BASE)
    add("2026-12-15", scaled(NZD=-9.9), flag="true")
    row = check("2026-12-16", scaled(NZD=0.2))  # back to the level of the 14th
    assert row["benchmark_quality_flag"] is False
    assert "Compared with 2026-12-14, the last unflagged published day, because 2026-12-15 was flagged" in row["status_detail"]


def test_clean_day_and_repeated_date(env):
    add, check = env
    add("2026-12-14", BASE)
    add("2026-12-15", scaled(NZD=0.3))
    row = check("2026-12-15", scaled(NZD=0.3))  # the page still shows the 15th: compared with the 14th
    assert row["benchmark_quality_flag"] is False and "from 2026-12-14" in row["status_detail"]


def test_gap_beyond_seven_days_is_not_checkable(env):
    add, check = env
    add("2026-12-01", BASE)
    row = check(f"2026-12-{1 + MAX_GAP_DAYS + 1:02d}", scaled(NZD=-9.9))
    assert row["benchmark_quality_flag"] is None and "not checkable" in row["status_detail"]
    row = check(f"2026-12-{1 + MAX_GAP_DAYS:02d}", scaled(NZD=-9.9))
    assert row["benchmark_quality_flag"] is True


def test_no_earlier_day_and_unreadable_page_are_not_checkable(env, tmp_path):
    add, check = env
    row = check("2026-12-15", BASE)
    assert row["benchmark_quality_flag"] is None and "no earlier published day" in row["status_detail"]
    add("2026-12-14", BASE)
    (tmp_path / "archive").rename(tmp_path / "moved")
    row = check("2026-12-15", BASE)
    assert row["benchmark_quality_flag"] is None and "could not be read" in row["status_detail"]


def test_other_connectors_and_history_rows_are_never_the_earlier_day(env, tmp_path):
    add, check = env
    add("2026-12-14", BASE)
    path = tmp_path / "store" / "2026-12.csv"
    text = path.read_text().replace("benchmarks.test", "benchmarks.test.historical_backfill")
    path.write_text(text)
    row = check("2026-12-15", scaled(NZD=-9.9))
    assert row["benchmark_quality_flag"] is None


def test_error_rows_are_left_alone(env):
    _, _ = env
    row = {"connector_id": "benchmarks.test", "origin_currency": "NZD", "availability_status": "error", "status_detail": "x"}
    annotate([row], current_rates=BASE, today=date(2026, 12, 15), rates_from_body=json.loads, bank="b")
    assert "benchmark_quality_flag" not in row and row["status_detail"] == "x"


def test_flag_field_is_in_schema_and_validates():
    schema = load_schema()
    assert schema["properties"]["benchmark_quality_flag"]["type"] == ["boolean", "null"]
    assert list(schema["properties"])[-1] == "benchmark_quality_flag"  # appended, never inserted (schema $comment)
    build_validator(schema)  # schema still loads


# --- the derived cost carries the matched benchmark row's flag -----------------------------

@pytest.mark.parametrize("stored,expected", [("true", True), ("false", False), ("", None), (None, None)])
def test_cost_is_still_computed_and_carries_the_flag(tmp_path, stored, expected):
    from normalise.reference import cost
    cols = ["observation_id", "provider_id", "connector_id", "availability_status", "collected_at",
            "provider_quote_timestamp", "origin_currency", "destination_currency", "amount_sent",
            "amount_received", "fee", "provider_fx_rate"] + ([] if stored is None else ["benchmark_quality_flag"])
    rate = 1 / 0.53716
    rows = [["b1", "cbs", "benchmarks.cbs", "observed", "2026-12-14T19:00:00+00:00", "2026-12-14T00:00:00+00:00",
             "AUD", "WST", "1", str(rate), "", str(rate)],
            ["p1", "x", "x.aud_wst", "observed", "2026-12-14T19:00:00+00:00", "", "AUD", "WST", "100", "180", "0", ""]]
    if stored is not None:
        rows[0].append(stored)
        rows[1].append("")
    pd.DataFrame(rows, columns=cols).to_csv(tmp_path / "2026-12.csv", index=False)
    out = cost.compute_for_store(tmp_path).set_index("observation_id")
    bench = 100 * rate
    assert out.loc["p1", "cost_status"] == "computed"
    assert out.loc["p1", "cost_pct"] == pytest.approx((bench - 180) / bench * 100, rel=1e-9)  # unchanged by the flag
    got = out.loc["p1", "benchmark_quality_flag"]
    assert (got is None or pd.isna(got)) if expected is None else bool(got) is expected
