"""Golden tests for the ANZ (Australia) connector (Round 10), offline against raw fixtures."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

import collect.anz_au.connector as anz
from collect.archive import FetchResult
from normalise.validate import build_validator, load_schema

FX = Path(__file__).parent / "fixtures" / "anz-au"
RATES_10 = (FX / "fxrates-2026-12-10.jsonp").read_text(encoding="utf-8")
RATES_13 = (FX / "fxrates-2026-12-13.jsonp").read_text(encoding="utf-8")
FEES = (FX / "fx-2026-12-13.js").read_text(encoding="utf-8")
NOW = datetime(2026, 12, 13, 10, tzinfo=timezone.utc)


@pytest.mark.parametrize("text,eff,fjd,top", [
    (RATES_10, "2026/12/09 19:34:12 UTC", 1.4793, 1.5662),   # reports/08-expansion.md section 3.1
    (RATES_13, "2026/12/10 19:30:15 UTC", 1.4618, 1.5469),
])
def test_rates_exact(text, eff, fjd, top):
    rates, e = anz.parse_rates(text)
    assert e == eff and rates["FJD"]["ttsel"] == fjd and rates["TOP"]["ttsel"] == top


def test_fees_exact_and_file_date_is_not_the_schedule_date():
    assert anz.parse_fees(FEES, "fiji", "FJD")[:2] == (0.0, 0.0)
    assert anz.parse_fees(FEES, "tonga", "TOP")[:2] == (0.0, 0.0)
    assert anz.parse_fees(FEES, "samoa", "WST")[:2] == (0.0, 0.0)  # Round 11
    assert anz.fee_file_effective(FEES) == "2016/12/19 19:21:03 UTC"


def _build(currency="TOP", **kw):
    rates, eff = anz.parse_rates(RATES_13)
    _, country = anz.CORRIDORS[currency]
    args = dict(currency=currency, rates=rates, effective_text=eff,
                fees=anz.parse_fees(FEES, country, currency), fee_problem=None,
                fee_file_date=anz.fee_file_effective(FEES),
                sha256="c" * 64, archive_path=anz.ARCHIVE_ROOT / "anz-australia" / "r.json.gz",
                fee_sha256="d" * 64, fee_archive_path=anz.ARCHIVE_ROOT / "anz-australia" / "f.json.gz",
                collected_at=NOW, collection_run_id="run-test")
    args.update(kw)
    return anz.build_observations(**args)


@pytest.mark.parametrize("currency,rate,iso3", [("FJD", 1.4618, "FJI"), ("TOP", 1.5469, "TON"), ("WST", 1.7194, "WSM")])
def test_rows_reconstructed_valid_and_traced_to_both_files(currency, rate, iso3):
    rows = _build(currency)
    assert [r["amount_sent"] for r in rows] == [200.0, 500.0, 1000.0]
    for r in rows:
        build_validator(load_schema()).validate(r)
        assert r["collection_method"] == "client_api" and "RECONSTRUCTED" in r["status_detail"]
        assert r["amount_received"] == pytest.approx(r["amount_sent"] * rate)
        assert r["provider_fx_rate"] == rate and r["destination_country_iso3"] == iso3
        assert r["fee"] == 0.0 and r["fee_currency"] == "AUD"
        assert r["fee_schedule_date"] is None                # never fx.js's 2016 field
        assert "2016/12/19" in r["status_detail"] and "not taken as the fee schedule's date" in r["status_detail"]
        assert r["amount_sent_includes_fee"] is None         # METHODOLOGY section 2.2
        assert r["fee_source_url"] == anz.FEES_URL and r["fee_raw_payload_sha256"] == "d" * 64
        assert r["source_last_updated"] == "2026-12-10T19:30:15+00:00"
        assert r["provider_id"] == "anz-australia" and r["option_name_raw"] == anz.OPTION_NAME


def test_correspondent_fee_is_applied_as_anz_applies_it():
    """If ANZ's estimated correspondent fee ever becomes non-zero, it is deducted from the amount
    received (its converter's estimatedReceivedAmount), and the transfer fee is recorded as fee."""
    rows = _build("TOP", fees=(3.0, 2.0, "test"))
    r = rows[0]
    assert r["fee"] == 3.0 and r["amount_received"] == pytest.approx(200 * 1.5469 - 2.0)


def test_fee_failure_keeps_rate_but_fee_is_null():
    rows = _build("FJD", fees=None, fee_problem="HTTP 503", fee_file_date=None)
    for r in rows:
        build_validator(load_schema()).validate(r)
        assert r["fee"] is None and r["fee_currency"] is None and "HTTP 503" in r["status_detail"]


def test_not_offered_currency_is_an_error():
    rates, eff = anz.parse_rates(RATES_13)
    rates = dict(rates, TOP=dict(rates["TOP"], ttsel=-1))
    with pytest.raises(anz.ParseError, match="not offered"):
        _build("TOP", rates=rates)


def test_unknown_correspondent_entry_is_an_error_not_a_zero():
    cfg = json.loads(FEES)
    cfg["correspondentFeeTable"]["correspondentFee"] = [
        e for e in cfg["correspondentFeeTable"]["correspondentFee"] if e["destinationCountry"] != "tonga"]
    with pytest.raises(anz.ParseError, match="correspondent-fee"):
        anz.parse_fees(json.dumps(cfg), "tonga", "TOP")


def _res(url, **kw):
    return FetchResult(url=url, status_code=kw.get("status", 200), headers={}, body_text=kw.get("body", ""),
                       sha256="e" * 64, archive_path=anz.ARCHIVE_ROOT / "anz-australia" / "x.json.gz",
                       fetched_at=NOW, challenge=kw.get("challenge"), connection_error=kw.get("conn"))


def test_run_end_to_end_offline(monkeypatch):
    bodies = {anz.SOURCE_URL: RATES_13, anz.FEES_URL: FEES}
    monkeypatch.setattr(anz, "fetch_and_archive", lambda slug, url, **k: _res(url, body=bodies[url]))
    rows = anz.run("run-test")
    assert sorted({(r["destination_currency"], r["availability_status"]) for r in rows}) == [
        ("FJD", "observed"), ("TOP", "observed"), ("WST", "observed")]
    assert len(rows) == 9


@pytest.mark.parametrize("kw,status,needle", [
    ({"conn": "ReadTimeout: timed out"}, "error", "connection failed"),
    ({"challenge": "Incapsula"}, "blocked", "challenge page"),
    ({"status": 403}, "error", "HTTP 403"),
    ({"body": "<html></html>"}, "error", "not a getFxRates"),
])
def test_rate_feed_failures_give_one_honest_row_per_corridor(monkeypatch, kw, status, needle):
    monkeypatch.setattr(anz, "fetch_and_archive", lambda slug, url, **k: _res(url, **kw))
    rows = anz.run("run-test")
    assert [r["destination_currency"] for r in rows] == ["FJD", "TOP", "WST"]
    for r in rows:
        assert r["availability_status"] == status and needle in r["status_detail"]
        assert r["amount_received"] is None
        build_validator(load_schema()).validate(r)
