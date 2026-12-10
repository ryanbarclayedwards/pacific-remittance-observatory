"""Golden tests for the BNZ NZD -> TOP connector (Round 8), offline against raw fixtures."""
from datetime import datetime, timezone
from pathlib import Path

import pytest

import collect.bnz.connector as bnz
from normalise.validate import build_validator, load_schema

FX = Path(__file__).parent / "fixtures" / "bnz"
RATES = (FX / "exchange-rates-2026-12-10.html").read_text(encoding="utf-8")
FEES = (FX / "service-fees-2026-12-10.html").read_text(encoding="utf-8")


def test_rates_exact():
    rows, eff = bnz.parse_rates(RATES)
    assert rows["TOP"]["ttsell"] == "1.2297" and rows["TOP"]["ttbuy"] == "1.4386"
    assert rows["FJD"]["ttsell"] == "1.1971" and rows["WST"]["ttsell"] == "1.4748"
    assert eff == "20:27PM (New Zealand local time), 10 December 2026"


@pytest.mark.parametrize("text,expected", [
    ("20:27PM (New Zealand local time), 10 December 2026", "2026-12-10T20:27:00+13:00"),
    ("9:05AM (New Zealand local time), 3 July 2026", "2026-07-03T09:05:00+12:00"),
    ("1:15PM (New Zealand local time), 3 July 2026", "2026-07-03T13:15:00+12:00"),
    ("garbled", None),
    (None, None),
])
def test_effective_time(text, expected):
    assert bnz.parse_effective(text) == expected


def test_fee_and_no_stated_schedule_date():
    fee, text, date = bnz.parse_fee(FEES)
    assert fee == 0.0 and text.endswith("No charge") and date is None


def test_fee_line_missing_is_none_not_zero():
    assert bnz.parse_fee("<html><body>nothing relevant</body></html>") == (None, None, None)


def test_dollar_fee_is_parsed():
    html = "<p>Self-service online: sending a foreign currency</p><p>$7.50 per payment</p>"
    assert bnz.parse_fee(html)[0] == 7.5


def test_missing_orientation_statement_stops_rather_than_guesses():
    with pytest.raises(bnz.ParseError):
        bnz.parse_rates(RATES.replace(bnz.ORIENTATION_TEXT, "Rates"))


def _build(tmp_path, monkeypatch, **kw):
    monkeypatch.setattr(bnz, "ARCHIVE_ROOT", tmp_path / "archive")
    rows, eff = bnz.parse_rates(RATES)
    fee, text, date = bnz.parse_fee(FEES)
    args = dict(rates=rows, effective_text=eff, fee=fee, fee_text=text, fee_schedule_date=date,
                fee_problem=None, sha256="d" * 64, archive_path=tmp_path / "archive" / "bnz" / "r.json.gz",
                fee_sha256="e" * 64, fee_archive_path=tmp_path / "archive" / "bnz" / "f.json.gz",
                collected_at=datetime(2026, 12, 10, 19, tzinfo=timezone.utc), collection_run_id="run-test")
    args.update(kw)
    return bnz.build_observations(**args)


def test_rows_reconstructed_valid_and_traced_to_both_pages(tmp_path, monkeypatch):
    rows = _build(tmp_path, monkeypatch)
    assert [r["amount_sent"] for r in rows] == [200.0, 500.0, 1000.0]
    for r in rows:
        build_validator(load_schema()).validate(r)
        assert r["collection_method"] == "published_tariff" and "RECONSTRUCTED" in r["status_detail"]
        assert r["amount_received"] == pytest.approx(r["amount_sent"] * 1.2297)
        assert r["fee"] == 0.0 and r["fee_currency"] == "NZD" and r["fee_schedule_date"] is None
        assert r["fee_source_url"] == bnz.FEES_URL and r["fee_raw_payload_sha256"] == "e" * 64
        assert r["source_last_updated"] == "2026-12-10T20:27:00+13:00"
        assert r["provider_type"] == "bank" and r["destination_currency"] == "TOP"


def test_fee_page_failure_keeps_rate_but_fee_is_null(tmp_path, monkeypatch):
    rows = _build(tmp_path, monkeypatch, fee=None, fee_text=None, fee_problem="HTTP 503")
    for r in rows:
        build_validator(load_schema()).validate(r)
        assert r["fee"] is None and r["fee_currency"] is None and "HTTP 503" in r["status_detail"]
