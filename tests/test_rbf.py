"""Golden tests for the Reserve Bank of Fiji benchmark connector (Round 8), offline."""
from datetime import datetime, timezone
from pathlib import Path

import pytest

import collect.benchmarks.rbf.connector as rbf
from normalise.validate import build_validator, load_schema

FIXTURE = Path(__file__).parent / "fixtures" / "rbf" / "homepage-2026-12-10.html"


def test_parses_date_and_rates_exactly():
    date_text, rates = rbf.parse_rates(FIXTURE.read_text(encoding="utf-8"))
    assert date_text == "10 December 2026"
    assert rates == {"USD": 0.4306, "EURO": 0.3961, "AUD": 0.6551, "NZD": 0.7946,
                     "JPY": 69.41, "GBP": 0.3303}


def test_rows_invert_to_fjd_per_origin_and_carry_the_rate_date(tmp_path, monkeypatch):
    monkeypatch.setattr(rbf, "ARCHIVE_ROOT", tmp_path / "archive")
    path = tmp_path / "archive" / "rbf" / "x.json.gz"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    date_text, rates = rbf.parse_rates(FIXTURE.read_text(encoding="utf-8"))
    rows = rbf.build_observations(
        date_text=date_text, rates=rates, sha256="b" * 64, archive_path=path,
        collected_at=datetime(2026, 12, 10, 19, tzinfo=timezone.utc), collection_run_id="run-test",
    )
    by = {r["origin_currency"]: r for r in rows}
    assert set(by) == {"AUD", "NZD"}
    assert by["AUD"]["provider_fx_rate"] == pytest.approx(1 / 0.6551)
    assert by["NZD"]["provider_fx_rate"] == pytest.approx(1 / 0.7946)
    for r in rows:
        build_validator(load_schema()).validate(r)
        assert r["provider_quote_timestamp"] == "2026-12-10T00:00:00+00:00"
        assert r["destination_currency"] == "FJD" and r["fee"] is None


def test_missing_block_or_currency_is_a_parse_error():
    with pytest.raises(rbf.ParseError):
        rbf.parse_rates("<html><body>no rates here</body></html>")
    with pytest.raises(rbf.ParseError):
        rbf.build_observations(date_text="10 December 2026", rates={"USD": 0.43}, sha256="b" * 64,
                               archive_path=Path("/nonexistent"), collected_at=datetime.now(timezone.utc),
                               collection_run_id="r")
