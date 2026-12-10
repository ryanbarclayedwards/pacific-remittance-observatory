"""Golden tests for collect/orbitremit/corridor.py and its corridor wrappers (Round 8).

Offline, against raw pages committed as fixtures -- never the network.
"""
from datetime import datetime, timezone
from pathlib import Path

import pytest

import collect.archive as archive_mod
from collect.orbitremit import aud_fjd
from collect.orbitremit import connector as aud_top_connector
from collect.orbitremit.corridor import (
    ParseError, build_observations, parse_comparison_table, parse_promotion,
)
from normalise.validate import build_validator, load_schema

FX = Path(__file__).parent / "fixtures" / "orbitremit"
AUD_FJD = FX / "aud-to-fjd-2026-12-10.html"
AUD_TOP = FX / "aud-to-top-2026-09-09.html"

AUD_FJD_TABLE = {
    5.0: 7.61, 10.0: 15.21, 25.0: 38.03, 50.0: 76.07, 100.0: 152.14,
    500.0: 760.69, 1000.0: 1504.67, 5000.0: 7456.59,
}


def test_aud_fjd_table_exact():
    assert parse_comparison_table(AUD_FJD.read_text(encoding="utf-8"), "AUD", "FJD") == AUD_FJD_TABLE


def test_generic_parser_reproduces_existing_aud_top_connector():
    html = AUD_TOP.read_text(encoding="utf-8")
    assert parse_comparison_table(html, "AUD", "TOP") == aud_top_connector.parse_comparison_table(html)


def test_wrong_currency_pair_is_a_parse_error_not_a_guess():
    with pytest.raises(ParseError):
        parse_comparison_table(AUD_FJD.read_text(encoding="utf-8"), "AUD", "TOP")


def test_promotion_is_read_from_the_page():
    assert parse_promotion(AUD_FJD.read_text(encoding="utf-8")) == (True, 500.0)
    assert parse_promotion("<html>no promotion wording</html>") == (False, None)


def _rows(tmp_path, **kw):
    path = tmp_path / "archive" / "orbitremit" / "x.json.gz"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    args = dict(table=AUD_FJD_TABLE, promotion_stated=True, promo_cap=500.0, sha256="a" * 64,
                archive_path=path, collected_at=datetime(2026, 12, 10, 19, tzinfo=timezone.utc),
                collection_run_id="run-test")
    args.update(kw)
    return build_observations(aud_fjd.CORRIDOR, **args)


def test_rows_are_schema_valid_and_carry_no_invented_fee(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path / "archive")
    import collect.orbitremit.corridor as corridor_mod
    monkeypatch.setattr(corridor_mod, "ARCHIVE_ROOT", tmp_path / "archive")
    rows = _rows(tmp_path)
    schema = load_schema()
    assert len(rows) == 8
    for r in rows:
        build_validator(schema).validate(r)
        assert r["fee"] is None and r["destination_currency"] == "FJD"
        assert r["destination_country_iso3"] == "FJI"
        assert r["provider_fx_rate"] == pytest.approx(r["amount_received"] / r["amount_sent"])
        assert r["rate_is_promotional"] is True
    by_amt = {r["amount_sent"]: r for r in rows}
    assert "within the page's stated promotional cap" in by_amt[500.0]["promotion_detail"]
    assert "Blended" in by_amt[1000.0]["promotion_detail"]
    # Nothing corridor-specific from Tonga leaks in (no fitted "standard rate").
    assert all("1.6511" not in (r["promotion_detail"] or "") for r in rows)


def test_no_promotion_wording_means_unknown_not_false(tmp_path, monkeypatch):
    import collect.orbitremit.corridor as corridor_mod
    monkeypatch.setattr(corridor_mod, "ARCHIVE_ROOT", tmp_path / "archive")
    rows = _rows(tmp_path, promotion_stated=False, promo_cap=None)
    assert all(r["rate_is_promotional"] is None and r["promotion_detail"] is None for r in rows)


# --- NZD -> TOP (Round 8, build 3) ---------------------------------------------------------

NZD_TOP = FX / "nzd-to-top-2026-12-10.html"
NZD_TOP_TABLE = {
    5.0: 6.51, 10.0: 13.02, 25.0: 32.54, 50.0: 65.08, 100.0: 130.15, 500.0: 650.76,
    1000.0: 1270.52, 5000.0: 6228.68, 10000.0: 12426.38,
}


def test_nzd_top_table_exact():
    html = NZD_TOP.read_text(encoding="utf-8")
    assert parse_comparison_table(html, "NZD", "TOP") == NZD_TOP_TABLE
    assert parse_promotion(html) == (True, 500.0)


def test_nzd_top_rows_are_nzd_origin_tonga_destination(tmp_path, monkeypatch):
    import collect.orbitremit.corridor as corridor_mod
    from collect.orbitremit import nzd_top
    monkeypatch.setattr(corridor_mod, "ARCHIVE_ROOT", tmp_path / "archive")
    path = tmp_path / "archive" / "orbitremit" / "n.json.gz"
    path.parent.mkdir(parents=True)
    rows = build_observations(
        nzd_top.CORRIDOR, table=NZD_TOP_TABLE, promotion_stated=True, promo_cap=500.0,
        sha256="f" * 64, archive_path=path, collected_at=datetime(2026, 12, 10, 19, tzinfo=timezone.utc),
        collection_run_id="run-test",
    )
    assert len(rows) == 9
    for r in rows:
        build_validator(load_schema()).validate(r)
        assert (r["origin_country_iso3"], r["origin_currency"]) == ("NZL", "NZD")
        assert (r["destination_country_iso3"], r["destination_currency"]) == ("TON", "TOP")
        assert r["connector_id"] == "orbitremit.nzd_top" and r["fee"] is None
