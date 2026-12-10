"""normalise.reference.scenarios (Round 9): the new-customer first-transfer scenario is derived
from stored rows plus archived evidence, only for rows that carry an archived fee statement, and
is never written to store/. There is no returning-customer scenario."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import pandas as pd
import pytest

from normalise.reference import scenarios

FIX = Path(__file__).parent / "fixtures" / "orbitremit"


def _archive(root: Path, name: str, body: str) -> str:
    rel = f"archive/orbitremit/2026/12/10/{name}.json.gz"
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(root / rel, "wt", encoding="utf-8") as f:
        json.dump({"url": "x", "encoding": "utf-8", "body": body}, f)
    return rel


def _store(tmp_path, *, with_statement=True, country_body=None):
    conv = _archive(tmp_path, "c" * 64, (FIX / "nzd-to-top-2026-12-10.html").read_text(encoding="utf-8"))
    country = _archive(tmp_path, "d" * 64, country_body or (FIX / "country-tonga-2026-12-10.html").read_text(encoding="utf-8"))
    base = dict(provider_id="orbitremit", availability_status="observed", origin_currency="NZD",
                destination_currency="TOP", connector_id="orbitremit.nzd_top", rate_is_promotional="true",
                collected_at="2026-12-10T21:00:00+00:00", raw_payload_path=conv, fee="")
    rows = [
        {**base, "observation_id": "small", "amount_sent": "500", "amount_received": "650.12"},
        {**base, "observation_id": "large", "amount_sent": "1000", "amount_received": "1269.27"},
        {"observation_id": "nrbt", "provider_id": "nrbt", "connector_id": "benchmarks.nrbt",
         "availability_status": "observed", "origin_currency": "NZD", "destination_currency": "TOP",
         "provider_fx_rate": "1.3440860215053763", "collected_at": "2026-12-10T08:04:25+00:00",
         "source_last_updated": "2026-12-10T00:00:00+13:00"},
    ]
    if with_statement:
        for r in rows[:2]:
            r.update(fee_statement="...", fee_statement_raw_payload_path=country,
                     fee_statement_raw_payload_sha256="d" * 64)
    store = tmp_path / "store"
    store.mkdir()
    pd.DataFrame(rows).to_csv(store / "2026-12.csv", index=False)
    return store


def test_new_customer_scenario_fee_zero_cost_against_nrbt(tmp_path):
    out = scenarios.compute_scenarios(_store(tmp_path), repo_root=tmp_path).set_index("observation_id")
    assert list(out.index) == ["small", "large"]
    assert set(out.scenario) == {"new_customer_first_transfer"}
    assert (out.fee_assumed == 0).all()
    assert out.loc["small", "rate_basis"] == "promotional"
    assert out.loc["large", "rate_basis"] == "blended promotional and standard"
    assert "bank transfer or PayID" in out.loc["small", "fee_basis"]
    # cost = 1 - received / (sent * benchmark), with no fee
    exp = (500 * 1.3440860215053763 - 650.12) / (500 * 1.3440860215053763) * 100
    assert out.loc["small", "cost_pct"] == pytest.approx(exp)
    assert out.loc["small", "benchmark_match_basis"] == "time"


def test_rows_without_an_archived_statement_never_get_a_scenario(tmp_path):
    assert scenarios.compute_scenarios(_store(tmp_path, with_statement=False), repo_root=tmp_path).empty


def test_no_scenario_if_the_archived_page_lacks_the_fee_free_sentence(tmp_path):
    body = (FIX / "country-tonga-2026-12-10.html").read_text(encoding="utf-8").replace(
        "The fee-free promotion is valid on your first transfer only", "Fees apply")
    assert scenarios.compute_scenarios(_store(tmp_path, country_body=body), repo_root=tmp_path).empty


def test_there_is_no_returning_customer_scenario():
    assert not hasattr(scenarios, "returning_customer_scenario")
    assert "not shown" in scenarios.RETURNING_CUSTOMER_NOT_BUILT
