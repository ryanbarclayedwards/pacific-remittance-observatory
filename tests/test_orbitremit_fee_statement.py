"""OrbitRemit country-page fee statement (Round 9): golden tests against the pages as fetched
on 2026-12-10 (sha256 d37e06ab... Tonga, de971833... Fiji; evidence scratch/round-09/triage/).
The statement is recorded verbatim and never applied as `fee`."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import collect.archive as archive_mod
import collect.orbitremit.corridor as corridor_mod
import collect.orbitremit.fee_statement as fs_mod
from collect.archive import FetchResult
from collect.orbitremit import nzd_top
from collect.orbitremit.fee_statement import parse_fee_statement
from normalise.validate import build_validator, load_schema

FIX = Path(__file__).parent / "fixtures" / "orbitremit"
TONGA = (FIX / "country-tonga-2026-12-10.html").read_text(encoding="utf-8")
FIJI = (FIX / "country-fiji-2026-12-10.html").read_text(encoding="utf-8")
FOOTNOTE = ("First transfer is fee-free: The fee-free promotion is valid on your first transfer only and "
            "applies when you pay via bank transfer or PayID.")


def test_tonga_statement_is_verbatim():
    assert parse_fee_statement(TONGA, "Tonga") == (
        "Sending TOP from Australia or New Zealand with OrbitRemit costs just $4 per transaction, and "
        "transfers over $10,000 are fee-free. All fees and the exchange rate are shown upfront before you "
        "confirm, so there are no surprises. | " + FOOTNOTE)


def test_fiji_statement_is_verbatim():
    s = parse_fee_statement(FIJI, "Fiji")
    assert s.startswith("Sending FJD from Australia or New Zealand with OrbitRemit costs just $1 per transaction")
    assert s.endswith(FOOTNOTE)


def test_wrong_country_or_missing_wording_is_none():
    assert parse_fee_statement(TONGA, "Fiji") is None
    assert parse_fee_statement("<html>nothing here</html>", "Tonga") is None


def _fake_fetch(pages: dict[str, str], tmp_path):
    def fetch(provider, url, expected=None):
        body = pages[url]
        path = tmp_path / "archive" / provider / f"{abs(hash(url)):064x}"[:64]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")
        return FetchResult(url=url, status_code=200, headers={}, body_text=body, sha256="b" * 64,
                           archive_path=path, fetched_at=datetime(2026, 12, 10, 21, tzinfo=timezone.utc),
                           challenge=None)
    return fetch


def test_run_corridor_records_the_statement_and_never_sets_fee(tmp_path, monkeypatch):
    for m in (archive_mod, corridor_mod, fs_mod):
        monkeypatch.setattr(m, "ARCHIVE_ROOT", tmp_path / "archive")
    pages = {nzd_top.SOURCE_URL: (FIX / "nzd-to-top-2026-12-10.html").read_text(encoding="utf-8"),
             "https://www.orbitremit.com/tonga": TONGA}
    monkeypatch.setattr(corridor_mod, "fetch_and_archive", _fake_fetch(pages, tmp_path))
    monkeypatch.setattr(fs_mod, "fetch_and_archive", _fake_fetch(pages, tmp_path))
    rows = nzd_top.run("run-test")
    validator = build_validator(load_schema())
    assert len(rows) == 9
    for r in rows:
        validator.validate(r)
        assert r["fee"] is None and r["fee_currency"] is None
        assert "$4 per transaction" in r["fee_statement"]
        assert r["fee_statement_source_url"] == "https://www.orbitremit.com/tonga"
        assert r["fee_statement_raw_payload_sha256"] == "b" * 64
        assert "It is not applied as this row's fee" in r["status_detail"]


def test_a_failed_country_page_never_blocks_the_rates(tmp_path, monkeypatch):
    for m in (archive_mod, corridor_mod, fs_mod):
        monkeypatch.setattr(m, "ARCHIVE_ROOT", tmp_path / "archive")
    pages = {nzd_top.SOURCE_URL: (FIX / "nzd-to-top-2026-12-10.html").read_text(encoding="utf-8"),
             "https://www.orbitremit.com/tonga": "<html>redesigned</html>"}
    monkeypatch.setattr(corridor_mod, "fetch_and_archive", _fake_fetch(pages, tmp_path))
    monkeypatch.setattr(fs_mod, "fetch_and_archive", _fake_fetch(pages, tmp_path))
    rows = nzd_top.run("run-test")
    assert len(rows) == 9 and all(r["availability_status"] == "observed" for r in rows)
    assert all(r["fee_statement"] is None and r["fee"] is None for r in rows)
    assert all("fee_statement is null" in r["status_detail"] for r in rows)
