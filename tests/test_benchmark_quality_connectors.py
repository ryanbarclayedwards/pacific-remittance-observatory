"""The benchmark quality flag wired into each benchmark connector's run() (METHODOLOGY v0.14
section 2.3), end to end on real fixture pages, with a temporary store and archive.

For each bank: the earlier stored day is the real fixture page with its date moved back one day
and (where marked) its NZD figure changed by about 10%, so today's real page shows NZD moving
alone. The flagged row's rate must be exactly the page's own figure, inverted: never corrected.
"""
import csv
from datetime import datetime, timezone
from pathlib import Path

import pytest

import collect.archive as archive_mod
import collect.benchmark_quality as bq
import collect.benchmarks.cbs.connector as cbs
import collect.benchmarks.nrbt.connector as nrbt
import collect.benchmarks.rbf.connector as rbf
from collect.archive import FetchResult, archive_bytes
from normalise.validate import build_validator, load_schema

FX = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc)
COLS = ["observation_id", "connector_id", "origin_currency", "availability_status", "collected_at",
        "provider_quote_timestamp", "source_last_updated", "raw_payload_path", "benchmark_quality_flag"]


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    archive = tmp_path / "archive"
    store = tmp_path / "store"
    store.mkdir()
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", archive)
    monkeypatch.setattr(bq, "STORE_DIR", store)
    monkeypatch.setattr(bq, "REPO_ROOT", tmp_path)
    for mod in (nrbt, rbf, cbs):
        monkeypatch.setattr(mod, "ARCHIVE_ROOT", archive)

    def earlier(cid, body, *, pqt="", slu=""):
        _, path = archive_bytes("bank", "https://example.test/old", 200, {}, body.encode())
        with (store / "2026-12.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, COLS)
            w.writeheader()
            for cur in ("AUD", "NZD"):
                w.writerow({"observation_id": f"old-{cur}", "connector_id": cid, "origin_currency": cur,
                            "availability_status": "observed", "collected_at": "2026-12-01T09:00:00+00:00",
                            "provider_quote_timestamp": pqt, "source_last_updated": slu,
                            "raw_payload_path": str(path.relative_to(tmp_path)), "benchmark_quality_flag": ""})

    def run(mod, body):
        _, path = archive_bytes("bank", "https://example.test/new", 200, {}, body.encode())
        res = FetchResult(url="u", status_code=200, headers={}, body_text=body, sha256="e" * 64,
                          archive_path=path, fetched_at=NOW, challenge=None)
        monkeypatch.setattr(mod, "fetch_and_archive", lambda *a, **k: res)
        rows = {r["origin_currency"]: r for r in mod.run("run-test")}
        validator = build_validator(load_schema())
        for r in rows.values():
            validator.validate(r)
        return rows

    return earlier, run


def test_nrbt_nzd_moving_alone_is_flagged_and_stored_as_published(sandbox):
    earlier, run = sandbox
    page = (FX / "nrbt" / "exchange-rates-2026-09-09.html").read_text(encoding="utf-8")
    old = page.replace("09 September 2026", "08 September 2026").replace("0.7210", "0.7930")
    earlier("benchmarks.nrbt", old, slu="2026-09-08T00:00:00+12:00")
    rows = run(nrbt, page)
    assert rows["NZD"]["benchmark_quality_flag"] is True
    assert rows["NZD"]["provider_fx_rate"] == pytest.approx(1 / 0.7210)
    assert "FLAGGED" in rows["NZD"]["status_detail"] and "NRBT" in rows["NZD"]["status_detail"]
    assert rows["AUD"]["benchmark_quality_flag"] is False  # AUD did not move; NZD (another currency) did


def test_rbf_nzd_moving_alone_is_flagged(sandbox):
    earlier, run = sandbox
    page = (FX / "rbf" / "homepage-2026-12-10.html").read_text(encoding="utf-8")
    old = page.replace("10 December 2026", "9 December 2026").replace(
        '<h4>NZD</h4><div class="desc">0.7946</div>', '<h4>NZD</h4><div class="desc">0.8740</div>')
    earlier("benchmarks.rbf", old, pqt="2026-12-09T00:00:00+00:00")
    rows = run(rbf, page)
    assert rows["NZD"]["benchmark_quality_flag"] is True
    assert rows["NZD"]["provider_fx_rate"] == pytest.approx(1 / 0.7946)
    assert rows["AUD"]["benchmark_quality_flag"] is False


def test_cbs_real_consecutive_days_are_clean(sandbox):
    earlier, run = sandbox
    earlier("benchmarks.cbs", (FX / "cbs" / "daily-exchange-rates-2026-12-14.html").read_text(encoding="utf-8"),
            pqt="2026-12-14T00:00:00+00:00")
    rows = run(cbs, (FX / "cbs" / "daily-exchange-rates-2026-12-15.html").read_text(encoding="utf-8"))
    assert rows["AUD"]["benchmark_quality_flag"] is False and rows["NZD"]["benchmark_quality_flag"] is False
    assert "from 2026-12-14" in rows["NZD"]["status_detail"]


def test_cbs_nzd_moving_alone_is_flagged(sandbox):
    earlier, run = sandbox
    earlier("benchmarks.cbs", (FX / "cbs" / "daily-exchange-rates-2026-12-14.html").read_text(encoding="utf-8"),
            pqt="2026-12-14T00:00:00+00:00")
    page = (FX / "cbs" / "daily-exchange-rates-2026-12-15.html").read_text(encoding="utf-8").replace("0.65252", "0.59000")
    rows = run(cbs, page)
    assert rows["NZD"]["benchmark_quality_flag"] is True
    assert rows["NZD"]["provider_fx_rate"] == pytest.approx(1 / 0.59)


def test_first_run_with_nothing_stored_is_not_checkable(sandbox):
    _, run = sandbox
    rows = run(cbs, (FX / "cbs" / "daily-exchange-rates-2026-12-15.html").read_text(encoding="utf-8"))
    assert rows["NZD"]["benchmark_quality_flag"] is None
    assert "not checkable: no earlier published day" in rows["NZD"]["status_detail"]
