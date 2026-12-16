"""OrbitRemit AUD -> WST and NZD -> WST (Round 11): golden tests against the pages fetched in
triage on 2026-12-14 (scratch/round-11/triage/orbitremit/). Same parser as the other corridors;
Samoa's "$2 per transaction" is recorded verbatim and never applied (CLAIMS I5, I6); the
labelled first-transfer scenario is computed against the Central Bank of Samoa only."""
from __future__ import annotations

import gzip
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

import collect.archive as archive_mod
import collect.orbitremit.corridor as corridor_mod
import collect.orbitremit.fee_statement as fs_mod
from collect.archive import FetchResult
from collect.orbitremit import aud_wst, nzd_wst
from collect.orbitremit.corridor import parse_comparison_table, parse_promotion
from collect.orbitremit.fee_statement import parse_fee_statement
from normalise.reference import scenarios
from normalise.validate import build_validator, load_schema

FIX = Path(__file__).parent / "fixtures" / "orbitremit"
NZD_WST = (FIX / "nzd-to-wst-2026-12-14.html").read_text(encoding="utf-8")
AUD_WST = (FIX / "aud-to-wst-2026-12-14.html").read_text(encoding="utf-8")
SAMOA = (FIX / "country-samoa-2026-12-14.html").read_text(encoding="utf-8")

TABLES = {
    ("NZD", NZD_WST): {5.0: 7.68, 10.0: 15.35, 25.0: 38.38, 50.0: 76.76, 100.0: 153.53,
                       500.0: 767.63, 1000.0: 1510.74, 5000.0: 7455.66},
    ("AUD", AUD_WST): {5.0: 9.3, 10.0: 18.61, 25.0: 46.52, 50.0: 93.05, 100.0: 186.09,
                       500.0: 930.47, 1000.0: 1831.22, 5000.0: 9037.26},
}


@pytest.mark.parametrize("src,html", list(TABLES))
def test_tables_exact_and_promotion_stated(src, html):
    assert parse_comparison_table(html, src, "WST") == TABLES[(src, html)]
    assert parse_promotion(html) == (True, 500.0)


def test_samoa_statement_is_verbatim_and_same_shape_as_tonga():
    s = parse_fee_statement(SAMOA, "Samoa")
    assert s.startswith("Sending WST from Australia or New Zealand with OrbitRemit costs just $2 per transaction, "
                        "and transfers over $10,000 are fee-free.")
    assert s.endswith("First transfer is fee-free: The fee-free promotion is valid on your first transfer "
                      "only and applies when you pay via bank transfer or PayID.")
    assert parse_fee_statement(SAMOA, "Tonga") is None


def _fake_fetch(pages, tmp_path):
    def fetch(provider, url, expected=None):
        path = tmp_path / "archive" / provider / f"{abs(hash(url)):064x}"[:64]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")
        return FetchResult(url=url, status_code=200, headers={}, body_text=pages[url], sha256="b" * 64,
                           archive_path=path, fetched_at=datetime(2026, 12, 14, 4, tzinfo=timezone.utc),
                           challenge=None)
    return fetch


@pytest.mark.parametrize("mod,html,iso3", [(nzd_wst, NZD_WST, "NZL"), (aud_wst, AUD_WST, "AUS")])
def test_run_records_statement_never_sets_fee(mod, html, iso3, tmp_path, monkeypatch):
    for m in (archive_mod, corridor_mod, fs_mod):
        monkeypatch.setattr(m, "ARCHIVE_ROOT", tmp_path / "archive")
    pages = {mod.SOURCE_URL: html, "https://www.orbitremit.com/samoa": SAMOA}
    monkeypatch.setattr(corridor_mod, "fetch_and_archive", _fake_fetch(pages, tmp_path))
    monkeypatch.setattr(fs_mod, "fetch_and_archive", _fake_fetch(pages, tmp_path))
    rows = mod.run("run-test")
    v = build_validator(load_schema())
    assert len(rows) == 8
    for r in rows:
        v.validate(r)
        assert (r["destination_currency"], r["destination_country_iso3"], r["origin_country_iso3"]) == ("WST", "WSM", iso3)
        assert r["fee"] is None and r["fee_currency"] is None
        assert "$2 per transaction" in r["fee_statement"]
        assert r["fee_statement_source_url"] == "https://www.orbitremit.com/samoa"


def _archive(root, name, body):
    rel = f"archive/orbitremit/2026/12/14/{name}.json.gz"
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(root / rel, "wt", encoding="utf-8") as f:
        json.dump({"url": "x", "encoding": "utf-8", "body": body}, f)
    return rel


def test_first_transfer_scenario_uses_cbs_and_nothing_else(tmp_path):
    conv = _archive(tmp_path, "c" * 64, NZD_WST)
    country = _archive(tmp_path, "d" * 64, SAMOA)
    base = dict(provider_id="orbitremit", availability_status="observed", origin_currency="NZD",
                destination_currency="WST", connector_id="orbitremit.nzd_wst", rate_is_promotional="true",
                collected_at="2026-12-15T15:00:00+00:00", raw_payload_path=conv, fee="",
                fee_statement="...", fee_statement_raw_payload_path=country,
                fee_statement_raw_payload_sha256="d" * 64)
    cbs_rate = 1 / 0.65252
    rows = [
        {**base, "observation_id": "small", "amount_sent": "500", "amount_received": "767.63"},
        # an NRBT NZD rate for the same day must never be used for WST
        {"observation_id": "nrbt", "provider_id": "nrbt", "connector_id": "benchmarks.nrbt",
         "availability_status": "observed", "origin_currency": "NZD", "destination_currency": "TOP",
         "provider_fx_rate": "1.33", "collected_at": "2026-12-15T08:00:00+00:00",
         "source_last_updated": "2026-12-15T00:00:00+13:00"},
    ]
    store = tmp_path / "store"
    store.mkdir()
    pd.DataFrame(rows).to_csv(store / "2026-12.csv", index=False)
    out = scenarios.compute_scenarios(store, repo_root=tmp_path).set_index("observation_id")
    assert out.loc["small", "cost_status"] == "no_benchmark"
    rows.append({"observation_id": "cbs", "provider_id": "cbs", "connector_id": "benchmarks.cbs",
                 "availability_status": "observed", "origin_currency": "NZD", "destination_currency": "WST",
                 "provider_fx_rate": str(cbs_rate), "collected_at": "2026-12-15T14:34:04+00:00",
                 "provider_quote_timestamp": "2026-12-15T00:00:00+00:00"})
    pd.DataFrame(rows).to_csv(store / "2026-12.csv", index=False)
    out = scenarios.compute_scenarios(store, repo_root=tmp_path).set_index("observation_id")
    r = out.loc["small"]
    assert r["scenario"] == "new_customer_first_transfer" and r["fee_assumed"] == 0
    assert r["benchmark_source"] == "cbs" and r["rate_basis"] == "promotional"
    assert r["cost_pct"] == pytest.approx((500 * cbs_rate - 767.63) / (500 * cbs_rate) * 100)
