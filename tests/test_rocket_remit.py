"""Golden tests for the Rocket Remit connector (Round 14, Phase C), offline against the six
corridor responses of 2026-12-24 (scratch/round-14/direct/rocket-remit-*-20261224.json)."""
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

import collect.rocket_remit.connector as rr
from collect.archive import FetchResult
from normalise.reference import cost
from normalise.validate import build_validator, load_schema

FX = Path(__file__).parent / "fixtures" / "rocket-remit"
BODY = {(o, d): (FX / f"corridor-{o.lower()}-{d.lower()}-2026-12-24.json").read_text(encoding="utf-8")
        for o, d in rr.CORRIDORS}
NOW = datetime(2026, 12, 24, 0, tzinfo=timezone.utc)
VALIDATE = build_validator(load_schema()).validate


def _parsed(o="AU", d="TO", body=None):
    return rr.parse_corridor(body or BODY[(o, d)], rr.ORIGINS[o][1], rr.DESTINATIONS[d][1])


def _build(o="AU", d="TO", parsed=None):
    return rr.build_observations(origin=o, dest=d, parsed=parsed or _parsed(o, d), sha256="c" * 64,
                                 archive_path=rr.ARCHIVE_ROOT / "rocket-remit" / "r.json.gz",
                                 collected_at=NOW, collection_run_id="run-test")


def test_parse_exact():
    p = _parsed("AU", "TO")
    assert p["rate"] == 1.5035404799999998 and p["fee_minor"] == 399
    assert (p["min_minor"], p["max_minor"]) == (2500, 100000)
    assert p["discount"] == {"rate": 1.58184988, "fee_minor": 0, "type": "FIRST_TIME"}
    assert _parsed("NZ", "WS")["fee_minor"] == 0 and _parsed("AU", "FJ")["rate"] == 1.3911166730000002


def test_wrong_currency_pair_is_an_error():
    with pytest.raises(rr.ParseError, match="currency pair"):
        rr.parse_corridor(BODY[("AU", "FJ")], "AUD", "TOP")


@pytest.mark.parametrize("o,d", rr.CORRIDORS)
def test_standard_and_first_transfer_rows_fee_deducted(o, d):
    rows = _build(o, d)
    data = json.loads(BODY[(o, d)])
    assert [(r["option_id"], r["amount_sent"]) for r in rows] == [
        ("standard", 200.0), ("standard", 500.0), ("standard", 1000.0),
        ("first-transfer", 200.0), ("first-transfer", 500.0), ("first-transfer", 1000.0)]
    for r in rows:
        VALIDATE(r)
        promo = r["option_id"] == "first-transfer"
        rate = data["discount"]["fxRate"] if promo else data["fxRate"]
        fee = (data["discount"]["fee"] if promo else data["fee"]) / 100
        assert r["availability_status"] == "observed" and "RECONSTRUCTED" in r["status_detail"]
        assert r["provider_fx_rate"] == rate and r["fee"] == fee and r["fee_currency"] == rr.ORIGINS[o][1]
        assert r["amount_received"] == pytest.approx((r["amount_sent"] - fee) * rate)   # main.js: (n-effectiveFee)*effectiveRate
        assert r["amount_sent_includes_fee"] is True
        assert r["rate_is_promotional"] is promo
        assert (r["promotion_detail"] is not None) is promo
        assert r["source_url"] == rr.corridor_url(o, d) and r["fee_raw_payload_sha256"] == "c" * 64


def test_fee_promotional_only_where_the_discount_changes_it():
    au = {r["option_id"]: r for r in _build("AU", "TO") if r["amount_sent"] == 200}
    nz = {r["option_id"]: r for r in _build("NZ", "TO") if r["amount_sent"] == 200}
    assert au["first-transfer"]["fee_is_promotional"] is True and au["standard"]["fee_is_promotional"] is False
    assert nz["first-transfer"]["fee_is_promotional"] is False      # 0 -> 0


def test_no_discount_block_gives_standard_rows_only():
    body = json.loads(BODY[("AU", "TO")]); del body["discount"]
    rows = _build(parsed=_parsed(body=json.dumps(body)))
    assert {r["option_id"] for r in rows} == {"standard"}


def test_promotional_row_never_alone():
    for o, d in rr.CORRIDORS:
        ids = [r["option_id"] for r in _build(o, d)]
        assert "first-transfer" not in ids or "standard" in ids


def test_amount_outside_send_limit_is_no_service():
    p = _parsed(); p["max_minor"] = 60000
    rows = {(r["option_id"], r["amount_sent"]): r for r in _build(parsed=p)}
    r = rows[("standard", 1000.0)]
    VALIDATE(r)
    assert r["availability_status"] == "no_service" and r["amount_received"] is None
    assert rows[("standard", 500.0)]["availability_status"] == "observed"


def test_missing_fee_is_an_error_not_a_zero():
    body = json.loads(BODY[("AU", "TO")]); del body["fee"]
    with pytest.raises(rr.ParseError, match="fee missing"):
        _build(parsed=_parsed(body=json.dumps(body)))


def test_cost_counts_the_deducted_fee(tmp_path):
    """A$200 AUD->TOP standard: received = (200 - 3.99) x 1.50354048; cost against NRBT 1.5949."""
    row = [r for r in _build("AU", "TO") if r["option_id"] == "standard" and r["amount_sent"] == 200][0]
    row["collected_at"] = "2026-12-23T20:00:00+00:00"
    bench = {"observation_id": "b1", "provider_id": "nrbt", "connector_id": "benchmarks.nrbt",
             "availability_status": "observed", "collected_at": "2026-12-23T19:00:00+00:00",
             "origin_currency": "AUD", "destination_currency": "TOP", "amount_sent": 1,
             "amount_received": 1.5949, "provider_fx_rate": 1.5949}
    pd.DataFrame([bench, row], columns=sorted(set(row) | set(bench))).to_csv(tmp_path / "2026-12.csv", index=False)
    res = cost.compute_for_store(tmp_path).set_index("observation_id").loc[row["observation_id"]]
    expected = (200 * 1.5949 - (200 - 3.99) * 1.5035404799999998) / (200 * 1.5949) * 100
    assert res["cost_status"] == "computed" and res["cost_pct"] == pytest.approx(expected)
    assert "charged on top" not in str(res["cost_reason"])          # not the v0.16 fee-on-top path


def _res(url, **kw):
    return FetchResult(url=url, status_code=kw.get("status", 200), headers={}, body_text=kw.get("body", ""),
                       sha256="e" * 64, archive_path=rr.ARCHIVE_ROOT / "rocket-remit" / "x.json.gz",
                       fetched_at=NOW, challenge=kw.get("challenge"), connection_error=kw.get("conn"))


def test_run_end_to_end_offline(monkeypatch):
    by_url = {rr.corridor_url(o, d): BODY[(o, d)] for o, d in rr.CORRIDORS}
    monkeypatch.setattr(rr, "fetch_and_archive", lambda slug, url, **k: _res(url, body=by_url[url]))
    rows = rr.run("run-test")
    assert len(rows) == 36 and {r["availability_status"] for r in rows} == {"observed"}


@pytest.mark.parametrize("kw,status,needle", [
    ({"conn": "ReadTimeout: timed out"}, "error", "connection failed"),
    ({"challenge": "Cloudflare"}, "blocked", "challenge page"),
    ({"status": 403}, "error", "HTTP 403"),
    ({"body": "<html></html>"}, "error", "not JSON"),
])
def test_failures_give_one_honest_row_per_corridor(monkeypatch, kw, status, needle):
    monkeypatch.setattr(rr, "fetch_and_archive", lambda slug, url, **k: _res(url, **kw))
    rows = rr.run("run-test")
    assert [(r["origin_currency"], r["destination_currency"]) for r in rows] == [
        (rr.ORIGINS[o][1], rr.DESTINATIONS[d][1]) for o, d in rr.CORRIDORS]
    for r in rows:
        VALIDATE(r)
        assert r["availability_status"] == status and needle in r["status_detail"] and r["amount_received"] is None
