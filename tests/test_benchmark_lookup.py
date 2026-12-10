"""Golden tests for the benchmark carry-forward resolver (Round 6, reports/06-live.md, Task C).

Synthetic weekend/holiday gaps, not real store data -- fast, offline, and lets each edge case
be constructed precisely rather than hoping the real store happens to contain one.
"""
from __future__ import annotations

import csv
from datetime import date, timedelta

import pytest

from collect.benchmark_lookup import (
    MAX_CARRY_FORWARD_DAYS,
    resolve_benchmark_rate,
    load_published_rates_from_store,
)

# A small synthetic week: Friday 2026-09-04 published, Sat/Sun not, Monday 2026-09-07 published.
RATES = {
    (date(2026, 9, 4), "NZD"): (1.40, "obs-fri-nzd"),
    (date(2026, 9, 4), "AUD"): (1.65, "obs-fri-aud"),
    (date(2026, 9, 7), "NZD"): (1.41, "obs-mon-nzd"),
}


def test_returns_the_direct_rate_when_published_that_day():
    r = resolve_benchmark_rate(date(2026, 9, 4), "NZD", RATES)
    assert r is not None
    assert r.rate == 1.40
    assert r.is_carried_forward is False
    assert r.age_days == 0
    assert r.source_observation_id == "obs-fri-nzd"
    assert r.source_date == date(2026, 9, 4)


def test_carries_forward_across_a_single_weekend_day():
    r = resolve_benchmark_rate(date(2026, 9, 5), "NZD", RATES)  # Saturday
    assert r is not None
    assert r.rate == 1.40
    assert r.is_carried_forward is True
    assert r.age_days == 1
    assert r.source_observation_id == "obs-fri-nzd"
    assert r.source_date == date(2026, 9, 4)


def test_carries_forward_across_a_full_weekend():
    r = resolve_benchmark_rate(date(2026, 9, 6), "NZD", RATES)  # Sunday
    assert r is not None
    assert r.rate == 1.40  # still Friday's rate
    assert r.is_carried_forward is True
    assert r.age_days == 2
    assert r.source_date == date(2026, 9, 4)


def test_currencies_are_resolved_independently():
    # AUD has no Monday rate in this fixture -- only NZD does. Confirms the resolver doesn't
    # cross-contaminate currencies when walking backward.
    r_nzd = resolve_benchmark_rate(date(2026, 9, 7), "NZD", RATES)
    r_aud = resolve_benchmark_rate(date(2026, 9, 7), "AUD", RATES)
    assert r_nzd.is_carried_forward is False  # Monday NZD is directly published
    assert r_aud.is_carried_forward is True  # Monday AUD carries Friday forward
    assert r_aud.age_days == 3
    assert r_aud.source_observation_id == "obs-fri-aud"


def test_returns_none_when_nothing_within_the_lookback_window():
    target = date(2026, 9, 4) + timedelta(days=MAX_CARRY_FORWARD_DAYS + 5)
    r = resolve_benchmark_rate(target, "NZD", RATES)
    assert r is None


def test_never_carries_forward_from_a_carry_forward_two_gaps_in_a_row():
    # Two separate one-day gaps, each with its own real publication before it -- the resolver
    # must always land on a genuinely published rate, never chain through a hypothetical
    # carried-forward one (there's no such thing stored, by design).
    rates = {
        (date(2026, 1, 1), "NZD"): (1.30, "obs-a"),
        (date(2026, 1, 3), "NZD"): (1.35, "obs-b"),
    }
    r = resolve_benchmark_rate(date(2026, 1, 2), "NZD", rates)  # gap day, between a and b
    assert r.source_observation_id == "obs-a"  # the nearest *prior* real publication
    assert r.age_days == 1

    r2 = resolve_benchmark_rate(date(2026, 1, 3), "NZD", rates)  # directly published
    assert r2.is_carried_forward is False
    assert r2.source_observation_id == "obs-b"


def _write_store_csv(path, rows, columns):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row.get(c, "") for c in columns])


def test_load_published_rates_from_store_prefers_provider_quote_timestamp(tmp_path):
    columns = [
        "observation_id", "provider_id", "availability_status", "origin_currency",
        "provider_fx_rate", "provider_quote_timestamp", "collected_at",
    ]
    _write_store_csv(
        tmp_path / "2026-09.csv",
        [
            {
                "observation_id": "backfill-row",
                "provider_id": "nrbt",
                "availability_status": "observed",
                "origin_currency": "NZD",
                "provider_fx_rate": "1.39",
                "provider_quote_timestamp": "2026-09-04T00:00:00+00:00",
                "collected_at": "2026-09-09T11:30:00+00:00",  # the backfill's real fetch date
            },
            {
                "observation_id": "live-row",
                "provider_id": "nrbt",
                "availability_status": "observed",
                "origin_currency": "NZD",
                "provider_fx_rate": "1.42",
                "provider_quote_timestamp": "",
                "collected_at": "2026-09-10T11:00:00+00:00",  # live connector: same-day
            },
            {
                "observation_id": "orbitremit-row",  # a non-NRBT row -- must be ignored
                "provider_id": "orbitremit",
                "availability_status": "observed",
                "origin_currency": "AUD",
                "provider_fx_rate": "1.73",
                "provider_quote_timestamp": "",
                "collected_at": "2026-09-10T11:00:00+00:00",
            },
            {
                "observation_id": "error-row",  # not "observed" -- must be ignored
                "provider_id": "nrbt",
                "availability_status": "error",
                "origin_currency": "NZD",
                "provider_fx_rate": "",
                "provider_quote_timestamp": "",
                "collected_at": "2026-09-11T11:00:00+00:00",
            },
        ],
        columns,
    )

    rates = load_published_rates_from_store(store_dir=tmp_path)

    # Backfill row: dated by its own historical date (2026-09-04), not its fetch date.
    assert rates[(date(2026, 9, 4), "NZD")] == (1.39, "backfill-row")
    # Live row: no provider_quote_timestamp, falls back to collected_at (2026-09-10).
    assert rates[(date(2026, 9, 10), "NZD")] == (1.42, "live-row")
    # Non-NRBT and non-observed rows excluded.
    assert (date(2026, 9, 10), "AUD") not in rates
    assert len(rates) == 2


# ---- Round 9: time basis (METHODOLOGY §2.3 v0.11) -------------------------------------------
from datetime import datetime, timezone  # noqa: E402

from collect.benchmark_lookup import PUBLISHER_TZ, end_of_local_day  # noqa: E402

TONGA = PUBLISHER_TZ["nrbt"]
FIELDS = ["observation_id", "provider_id", "availability_status", "provider_fx_rate", "origin_currency",
          "collected_at", "provider_quote_timestamp", "source_last_updated"]


def _store(tmp_path, rows):
    with (tmp_path / "2026-12.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS} | {"provider_id": "nrbt", "availability_status": "observed",
                                                           "origin_currency": r.get("origin_currency", "NZD")})
    return load_published_rates_from_store(store_dir=tmp_path, basis="time")


def _utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


def test_time_basis_uses_a_rate_only_from_its_first_sighting(tmp_path):
    # Rate for 10 Dec, first seen 08:04 UTC on 10 Dec (21:04 Tonga time); rate for 9 Dec seen earlier.
    pubs = _store(tmp_path, [
        {"observation_id": "d9", "provider_fx_rate": "1.30", "collected_at": "2026-12-09T08:00:00+00:00",
         "source_last_updated": "2026-12-09T00:00:00+13:00"},
        {"observation_id": "d10", "provider_fx_rate": "1.34", "collected_at": "2026-12-10T08:04:00+00:00",
         "source_last_updated": "10 December 2026"},  # connector 0.1.0 text form is read too
    ])
    before = resolve_benchmark_rate(_utc(2026, 12, 10, 7, 0), "NZD", pubs, publisher_tz=TONGA)
    assert before.source_observation_id == "d9" and before.is_carried_forward and before.age_days == 1
    after = resolve_benchmark_rate(_utc(2026, 12, 10, 9, 0), "NZD", pubs, publisher_tz=TONGA)
    assert after.source_observation_id == "d10" and not after.is_carried_forward and after.age_days == 0
    assert after.available_from == _utc(2026, 12, 10, 8, 4)


def test_time_basis_bnz_case_after_tonga_midnight_is_previous_day_flagged(tmp_path):
    # BNZ quote at 12:02 UTC on 10 Dec = 01:02 on 11 Dec in Tonga: 10 Dec's rate, one day old.
    pubs = _store(tmp_path, [{"observation_id": "d10", "provider_fx_rate": "1.34",
                              "collected_at": "2026-12-10T08:04:00+00:00",
                              "source_last_updated": "2026-12-10T00:00:00+13:00"}])
    r = resolve_benchmark_rate(_utc(2026, 12, 10, 12, 2), "NZD", pubs, publisher_tz=TONGA)
    assert r.source_date == date(2026, 12, 10) and r.is_carried_forward and r.age_days == 1


def test_time_basis_backfilled_rate_is_available_from_the_end_of_its_local_day(tmp_path):
    # Seen years later (backfill): capped at 24:00 Tonga time on its stated date = 11:00 UTC.
    pubs = _store(tmp_path, [{"observation_id": "b", "provider_fx_rate": "1.4",
                              "collected_at": "2026-09-09T11:30:00+00:00",
                              "provider_quote_timestamp": "2023-03-28T00:00:00+00:00"}])
    assert pubs[(date(2023, 3, 28), "NZD")].available_from == end_of_local_day(date(2023, 3, 28), TONGA)
    assert resolve_benchmark_rate(_utc(2023, 3, 28, 10, 59), "NZD", pubs, publisher_tz=TONGA) is None
    r = resolve_benchmark_rate(_utc(2023, 3, 28, 11, 0), "NZD", pubs, publisher_tz=TONGA)
    assert r.source_date == date(2023, 3, 28) and r.age_days == 1  # 29 March in Tonga


def test_time_basis_reads_the_stated_date_as_written_not_converted_from_utc(tmp_path):
    # "2026-12-10T00:00:00+00:00" is RBF's / the backfill's local date written as UTC midnight.
    # The date is taken from the string as written (the 10th), never by converting the instant
    # to another zone, which for a zone west of UTC would move it to the 9th.
    pubs = _store(tmp_path, [{"observation_id": "x", "provider_fx_rate": "1.4",
                              "collected_at": "2026-12-10T08:00:00+00:00",
                              "provider_quote_timestamp": "2026-12-10T00:00:00+00:00"}])
    assert set(pubs) == {(date(2026, 12, 10), "NZD")}


def test_time_basis_conflicting_rates_for_one_date_give_no_benchmark(tmp_path):
    pubs = _store(tmp_path, [
        {"observation_id": "a", "provider_fx_rate": "1.40", "collected_at": "2026-09-09T11:30:00+00:00",
         "provider_quote_timestamp": "2021-08-09T00:00:00+00:00"},
        {"observation_id": "b", "provider_fx_rate": "1.45", "collected_at": "2026-09-09T11:30:00+00:00",
         "provider_quote_timestamp": "2021-08-09T00:00:00+00:00"},
        {"observation_id": "c", "provider_fx_rate": "1.39", "collected_at": "2026-09-09T11:30:00+00:00",
         "provider_quote_timestamp": "2021-08-06T00:00:00+00:00"},
    ])
    # never a silent pick, and never a fall-back to the older date
    assert resolve_benchmark_rate(_utc(2021, 8, 10, 2, 0), "NZD", pubs, publisher_tz=TONGA) is None


def test_time_basis_needs_an_aware_datetime_and_a_zone():
    with pytest.raises(ValueError):
        resolve_benchmark_rate(datetime(2026, 12, 10, 9, 0), "NZD", {}, publisher_tz=TONGA)
    with pytest.raises(ValueError):
        resolve_benchmark_rate(_utc(2026, 12, 10, 9, 0), "NZD", {})


def test_date_basis_lookup_is_unchanged_by_default():
    lookup = load_published_rates_from_store()
    assert all(isinstance(v, tuple) and len(v) == 2 for v in list(lookup.values())[:50])
