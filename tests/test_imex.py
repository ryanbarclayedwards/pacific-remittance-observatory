"""Golden tests for the IMEX connector (Round 14, Phase C), offline against the responses of
2026-12-23 (scratch/round-14/direct/imex-rates.json, imex-config.json)."""
from datetime import datetime, timezone
from pathlib import Path

import pytest

import collect.imex.connector as imex
from collect.archive import FetchResult
from normalise.reference import cost
from normalise.validate import build_validator, load_schema

FX = Path(__file__).parent / "fixtures" / "imex"
RATES = (FX / "currency_rates-2026-12-23.json").read_text(encoding="utf-8")
CONFIG = (FX / "config-2026-12-23.json").read_text(encoding="utf-8")
NOW = datetime(2026, 12, 23, 0, tzinfo=timezone.utc)
VALIDATE = build_validator(load_schema()).validate


def test_parse_exact():
    rates = imex.parse_rates(RATES)
    assert rates["TOP"] == {"rate": 1.29, "max": 9100.0}
    assert rates["WST"] == {"rate": 1.54, "max": 11500.0}
    assert rates["NZD"]["max"] == 2900.0
    assert imex.parse_fee(CONFIG) == 7.0


def _build(currency="TOP", **kw):
    args = dict(currency=currency, rates=imex.parse_rates(RATES), fee=imex.parse_fee(CONFIG), fee_problem=None,
                sha256="c" * 64, archive_path=imex.ARCHIVE_ROOT / "imex" / "r.json.gz",
                fee_sha256="d" * 64, fee_archive_path=imex.ARCHIVE_ROOT / "imex" / "f.json.gz",
                collected_at=NOW, collection_run_id="run-test")
    args.update(kw)
    return imex.build_observations(**args)


@pytest.mark.parametrize("currency,rate,iso3", [("TOP", 1.29, "TON"), ("WST", 1.54, "WSM")])
def test_rows_reconstructed_valid_fee_on_top(currency, rate, iso3):
    rows = _build(currency)
    assert [r["amount_sent"] for r in rows] == [200.0, 500.0, 1000.0]
    for r in rows:
        VALIDATE(r)
        assert r["availability_status"] == "observed" and r["collection_method"] == "client_api"
        assert "RECONSTRUCTED" in r["status_detail"]
        assert r["amount_received"] == pytest.approx(r["amount_sent"] * rate)
        assert r["provider_fx_rate"] == rate and r["destination_country_iso3"] == iso3
        assert r["fee"] == 7.0 and r["fee_currency"] == "NZD"
        assert r["amount_sent_includes_fee"] is False            # stated by the widget, METHODOLOGY 2.2
        assert r["fee_schedule_date"] is None
        assert r["fee_source_url"] == imex.CONFIG_URL and r["fee_raw_payload_sha256"] == "d" * 64
        assert r["provider_id"] == "imex" and r["provider_type"] == "corridor_specialist"


def test_tc_cap_conflict_stated_on_1000_rows_only():
    for currency in ("TOP", "WST"):
        rows = {r["amount_sent"]: r for r in _build(currency)}
        assert "TOP 1200 / WST 1500" in rows[1000.0]["status_detail"]
        assert "NZ$ 2900" in rows[1000.0]["status_detail"] and "CLAIMS I16" in rows[1000.0]["status_detail"]
        assert "T&Cs cap" not in rows[200.0]["status_detail"] and "T&Cs cap" not in rows[500.0]["status_detail"]


def test_amount_above_live_limit_is_no_service_not_a_quote():
    rates = imex.parse_rates(RATES)
    rates["NZD"]["max"] = 600.0
    rows = {r["amount_sent"]: r for r in _build("TOP", rates=rates)}
    assert rows[500.0]["availability_status"] == "observed"
    r = rows[1000.0]
    VALIDATE(r)
    assert r["availability_status"] == "no_service" and r["amount_received"] is None and r["fee"] is None


def test_config_failure_keeps_rate_fee_null_and_includes_fee_unstated():
    for r in _build("WST", fee=None, fee_problem="HTTP 503"):
        VALIDATE(r)
        assert r["fee"] is None and r["fee_currency"] is None and r["amount_sent_includes_fee"] is None
        assert "HTTP 503" in r["status_detail"]


def test_negative_or_missing_fee_is_an_error():
    with pytest.raises(imex.ParseError):
        imex.parse_fee('{"SENDING_FEE": -1}')
    with pytest.raises(imex.ParseError):
        imex.parse_fee('{"OTHER": 7}')


def test_missing_currency_is_an_error():
    with pytest.raises(imex.ParseError, match="WST not in"):
        _build("WST", rates={k: v for k, v in imex.parse_rates(RATES).items() if k != "WST"})


def test_cost_counts_the_fee_on_top(tmp_path):
    """METHODOLOGY v0.16 section 2.2's worked example, end to end through the reference cost:
    the connector's own NZ$1,000 TOP row against an NRBT rate of 1.33583."""
    import pandas as pd
    row = _build("TOP")[2]
    row["collected_at"] = "2026-12-10T20:00:00+00:00"
    bench = {"observation_id": "b1", "provider_id": "nrbt", "connector_id": "benchmarks.nrbt",
             "availability_status": "observed", "collected_at": "2026-12-10T19:00:00+00:00",
             "origin_currency": "NZD", "destination_currency": "TOP", "amount_sent": 1,
             "amount_received": 1.33583, "provider_fx_rate": 1.33583}
    cols = sorted(set(row) | set(bench))
    pd.DataFrame([bench, row], columns=cols).to_csv(tmp_path / "2026-12.csv", index=False)
    out = cost.compute_for_store(tmp_path).set_index("observation_id")
    res = out.loc[row["observation_id"]]
    assert res["cost_status"] == "computed"
    assert res["cost_pct"] == pytest.approx(4.13, abs=0.005)            # with the NZ$7
    assert cost.cost_pct_value(1000.0, 1290.0, 1.33583) == pytest.approx(3.43, abs=0.005)  # without


def _res(url, **kw):
    return FetchResult(url=url, status_code=kw.get("status", 200), headers={}, body_text=kw.get("body", ""),
                       sha256="e" * 64, archive_path=imex.ARCHIVE_ROOT / "imex" / "x.json.gz",
                       fetched_at=NOW, challenge=kw.get("challenge"), connection_error=kw.get("conn"))


def test_run_end_to_end_offline(monkeypatch):
    bodies = {imex.SOURCE_URL: RATES, imex.CONFIG_URL: CONFIG}
    monkeypatch.setattr(imex, "fetch_and_archive", lambda slug, url, **k: _res(url, body=bodies[url]))
    rows = imex.run("run-test")
    assert len(rows) == 6 and {r["availability_status"] for r in rows} == {"observed"}


@pytest.mark.parametrize("kw,status,needle", [
    ({"conn": "ReadTimeout: timed out"}, "error", "connection failed"),
    ({"challenge": "Cloudflare"}, "blocked", "challenge page"),
    ({"status": 403}, "error", "HTTP 403"),
    ({"body": "<html></html>"}, "error", "not the expected JSON"),
])
def test_rate_failures_give_one_honest_row_per_corridor(monkeypatch, kw, status, needle):
    monkeypatch.setattr(imex, "fetch_and_archive", lambda slug, url, **k: _res(url, **kw))
    rows = imex.run("run-test")
    assert [r["destination_currency"] for r in rows] == ["TOP", "WST"]
    for r in rows:
        VALIDATE(r)
        assert r["availability_status"] == status and needle in r["status_detail"] and r["amount_received"] is None
