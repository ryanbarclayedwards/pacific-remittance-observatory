"""Golden tests for the Central Bank of Samoa benchmark connector (Round 11), offline, against
the two pages fetched in triage (14 and 15 Dec 2026, scratch/round-11/triage/cbs/)."""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

import collect.benchmarks.cbs.connector as cbs
from collect.archive import FetchResult
from normalise.reference import cost
from normalise.validate import build_validator, load_schema

FX = Path(__file__).parent / "fixtures" / "cbs"
DAYS = {
    "2026-12-14": ("14 Dec 2026", 0.53716, 0.65144, "2026-12-13T22:53:29.274Z"),
    "2026-12-15": ("15 Dec 2026", 0.54066, 0.65252, "2026-12-14T19:53:32.729Z"),
}
NOW = datetime(2026, 12, 15, 0, 30, tzinfo=timezone.utc)


def _page(day):
    return (FX / f"daily-exchange-rates-{day}.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("day", list(DAYS))
def test_parses_date_rates_and_cms_time_exactly(day):
    date_text, aud, nzd, cms = DAYS[day]
    d, rates, c = cbs.parse_page(_page(day))
    assert d == date_text and c == cms
    assert rates["Australian Dollar"] == aud and rates["New Zealand Dollar"] == nzd
    assert len(rates) == 9  # USD NZD AUD EUR FJD JPY GBP CNY onshore/offshore


@pytest.mark.parametrize("day", list(DAYS))
def test_rows_invert_to_wst_per_origin_with_the_rate_date(day, tmp_path, monkeypatch):
    date_text, aud, nzd, cms = DAYS[day]
    monkeypatch.setattr(cbs, "ARCHIVE_ROOT", tmp_path / "archive")
    path = tmp_path / "archive" / "cbs" / "x.json.gz"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    d, rates, c = cbs.parse_page(_page(day))
    rows = cbs.build_observations(date_text=d, rates=rates, cms_last_updated=c, sha256="c" * 64,
                                  archive_path=path, collected_at=NOW, collection_run_id="run-test")
    by = {r["origin_currency"]: r for r in rows}
    assert set(by) == {"AUD", "NZD"}
    assert by["AUD"]["provider_fx_rate"] == pytest.approx(1 / aud)
    assert by["NZD"]["provider_fx_rate"] == pytest.approx(1 / nzd)
    for r in rows:
        build_validator(load_schema()).validate(r)
        assert r["provider_quote_timestamp"] == f"{day}T00:00:00+00:00"
        assert r["source_last_updated"].startswith(cms[:19])
        assert (r["destination_currency"], r["destination_country_iso3"]) == ("WST", "WSM")
        assert r["fee"] is None and r["connector_id"] == "benchmarks.cbs"
        assert "not described as a mid" in r["status_detail"]


def test_orientation_heading_is_required():
    """If CBS stops saying 'Units of Foreign Currency per ST1.00', do not invert blind."""
    html = _page("2026-12-14").replace(cbs.ORIENTATION_TEXT, "Rates")
    with pytest.raises(cbs.ParseError, match="orientation"):
        cbs.parse_page(html)


def test_missing_date_missing_currency_and_duplicates_are_errors():
    with pytest.raises(cbs.ParseError):
        cbs.parse_page(_page("2026-12-14").replace("Last updated", "Updated"))
    d, rates, c = cbs.parse_page(_page("2026-12-14"))
    rates.pop("New Zealand Dollar")
    with pytest.raises(cbs.ParseError, match="NZD"):
        cbs.build_observations(date_text=d, rates=rates, cms_last_updated=c, sha256="c" * 64,
                               archive_path=Path("/nonexistent"), collected_at=NOW, collection_run_id="r")
    row = '<tr><td class="x">Australian Dollar</td><td class="x">0.9</td></tr>'
    html = _page("2026-12-14").replace("</table>", row + "</table>", 1)
    with pytest.raises(cbs.ParseError, match="more than once"):
        cbs.parse_page(html)


def test_run_failure_paths_write_one_error_row(monkeypatch):
    def fake(**kw):
        base = dict(url=cbs.SOURCE_URL, status_code=200, headers={}, body_text="", sha256="d" * 64,
                    archive_path=None, fetched_at=NOW, challenge=None)
        base.update(kw)
        return FetchResult(**base)
    for res, status in [(fake(status_code=None, connection_error="ReadTimeout: x"), "error"),
                        (fake(challenge="cf"), "blocked"), (fake(status_code=503), "error"),
                        (fake(body_text="<html>redesigned</html>"), "error")]:
        monkeypatch.setattr(cbs, "fetch_and_archive", lambda *a, _r=res, **k: _r)
        [r] = cbs.run("run-test")
        assert r["availability_status"] == status and r["provider_fx_rate"] is None
        build_validator(load_schema()).validate(r)


def test_wst_is_compared_with_cbs_only(tmp_path):
    """A WST quote uses the Central Bank of Samoa; with no CBS rate it is no_benchmark, and an
    NRBT or RBF rate for the same day is never used in its place (CLAUDE.md §6.5)."""
    cols = ["observation_id", "provider_id", "connector_id", "availability_status", "collected_at",
            "provider_quote_timestamp", "origin_currency", "destination_currency", "amount_sent",
            "amount_received", "fee", "provider_fx_rate"]
    rows = [
        ["b1", "nrbt", "benchmarks.nrbt", "observed", "2026-12-14T19:00:00+00:00", "", "AUD", "TOP", "1", "1.6", "", "1.6"],
        ["b2", "rbf", "benchmarks.rbf", "observed", "2026-12-14T19:00:00+00:00", "2026-12-14T00:00:00+00:00", "AUD", "FJD", "1", "1.5", "", "1.5"],
        ["p1", "x", "x.aud_wst", "observed", "2026-12-14T19:00:00+00:00", "", "AUD", "WST", "100", "180", "0", ""],
    ]
    pd.DataFrame(rows, columns=cols).to_csv(tmp_path / "2026-12.csv", index=False)
    out = cost.compute_for_store(tmp_path).set_index("observation_id")
    assert out.loc["p1", "cost_status"] == "no_benchmark" and "Central Bank of Samoa" in out.loc["p1", "cost_reason"]
    rows.append(["b3", "cbs", "benchmarks.cbs", "observed", "2026-12-14T19:00:00+00:00",
                 "2026-12-14T00:00:00+00:00", "AUD", "WST", "1", str(1 / 0.53716), "", str(1 / 0.53716)])
    pd.DataFrame(rows, columns=cols).to_csv(tmp_path / "2026-12.csv", index=False)
    out = cost.compute_for_store(tmp_path).set_index("observation_id")
    assert out.loc["p1", "cost_status"] == "computed" and out.loc["p1", "benchmark_source"] == "cbs"
    bench = 100 / 0.53716  # WST per A$100 at CBS's 14 Dec rate
    assert out.loc["p1", "cost_pct"] == pytest.approx((bench - 180) / bench * 100, rel=1e-9)
