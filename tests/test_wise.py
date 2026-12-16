"""Golden tests for the Wise connectors (Round 10), offline against raw fixtures.

The load-bearing test is test_competitor_quotes_never_reach_a_row: the converter page also
holds quotes for other firms that Wise collected, and none of their values may reach output.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

import collect.wise.corridor as core
from collect.archive import FetchResult
from collect.wise import aud_fjd, aud_wst, nzd_top, nzd_wst
from normalise.validate import build_validator, load_schema

FX = Path(__file__).parent / "fixtures" / "wise"
PAGES = {
    ("aud_fjd", "2026-12-10"): (aud_fjd.CORRIDOR, 1.52379, 47.73, 1451.06, "2026-12-10T07:31:43+00:00"),
    ("aud_fjd", "2026-12-13"): (aud_fjd.CORRIDOR, 1.51686, 53.21, 1436.15, "2026-12-13T09:47:30+00:00"),
    ("nzd_top", "2026-12-10"): (nzd_top.CORRIDOR, 1.30784, 54.37, 1236.73, "2026-12-10T07:31:46+00:00"),
    ("nzd_top", "2026-12-13"): (nzd_top.CORRIDOR, 1.30146, 57.97, 1226.01, "2026-12-13T09:47:52+00:00"),
    # Round 11, Samoa (triage pages, scratch/round-11/triage/wise/)
    ("aud_wst", "2026-12-14"): (aud_wst.CORRIDOR, 1.85223, 56.13, 1748.26, "2026-12-14T03:50:07+00:00"),
    ("nzd_wst", "2026-12-14"): (nzd_wst.CORRIDOR, 1.52837, 58.35, 1439.19, "2026-12-14T03:49:44+00:00"),
}
NOW = datetime(2026, 12, 13, 10, tzinfo=timezone.utc)
NEXT_RE = re.compile(r'(<script id="__NEXT_DATA__"[^>]*>)(.*?)(</script>)', re.S)


def _page(slug, day):
    name = {"aud_fjd": "aud-to-fjd", "nzd_top": "nzd-to-top", "aud_wst": "aud-to-wst", "nzd_wst": "nzd-to-wst"}[slug]
    return (FX / f"{name}-{day}.html").read_text(encoding="utf-8")


def _edit(html_text, fn):
    """Rewrite the page's __NEXT_DATA__ JSON with fn(data) and put it back."""
    m = NEXT_RE.search(html_text)
    data = json.loads(m.group(2))
    fn(data)
    return html_text[:m.start(2)] + json.dumps(data) + html_text[m.end(2):]


def _quotes(data):
    return data["props"]["pageProps"]["model"]["comparisonTable"]["quotes"]


def _build(c, q, tmp_path):
    return core.build_observation(corridor=c, quote=q, sha256="a" * 64,
                                  archive_path=core.ARCHIVE_ROOT / "wise" / "x.json.gz",
                                  collected_at=NOW, collection_run_id="run-test")


@pytest.mark.parametrize("key", list(PAGES))
def test_own_quote_exact_and_row_valid(key, tmp_path):
    c, rate, fee, received, ts = PAGES[key]
    q = core.select_own_quote(_page(*key), c)
    assert (q.rate, q.fee, q.received) == (rate, fee, received)
    r = _build(c, q, tmp_path)
    build_validator(load_schema()).validate(r)
    assert r["amount_sent"] == 1000.0
    assert r["amount_sent_includes_fee"] is None  # never back-solved (METHODOLOGY §2.2)
    assert r["fee"] == fee and r["fee_currency"] == c.origin_currency
    assert r["amount_received"] == received and r["provider_fx_rate"] == rate
    assert r["provider_quote_timestamp"] == ts
    assert r["funding_method"] is None and r["collection_method"] == "public_quote"
    assert r["provider_id"] == "wise" and r["connector_id"] == c.connector_id


def test_competitor_quotes_never_reach_a_row(tmp_path):
    """Give every other firm's entry unique sentinel values; none may appear in the output.
    Also move Wise's entry to the end, so the result cannot depend on position."""
    SENTINELS = {}

    def poison(data):
        qs = _quotes(data)
        own = [q for q in qs if q.get("alias") == "wise"]
        others = [q for q in qs if q.get("alias") != "wise"]
        assert others, "fixture must contain other firms' quotes for this test to mean anything"
        for i, q in enumerate(others):
            s = 900000 + i * 1111.0
            q.update(rate=s + 0.123, fees=s + 0.456, receivedAmount=s + 0.789,
                     dateCollected=f"1999-01-{i + 1:02d}T00:00:00Z")
            SENTINELS[q.get("alias")] = s
        qs[:] = others + own

    page = _edit(_page("aud_fjd", "2026-12-13"), poison)
    r = _build(aud_fjd.CORRIDOR, core.select_own_quote(page, aud_fjd.CORRIDOR), tmp_path)
    flat = json.dumps(r)
    assert "1999-01" not in flat
    for s in SENTINELS.values():
        for v in (s + 0.123, s + 0.456, s + 0.789):
            assert str(v) not in flat and repr(v) not in flat
    for alias in SENTINELS:
        assert f'"{alias}"' not in flat
    assert r["amount_received"] == 1436.15


@pytest.mark.parametrize("n", [0, 2])
def test_zero_or_several_own_quotes_is_an_error_not_a_fallback(n):
    def f(data):
        qs = _quotes(data)
        own = next(q for q in qs if q.get("alias") == "wise")
        qs[:] = [q for q in qs if q.get("alias") != "wise"] + [dict(own) for _ in range(n)]
    with pytest.raises(core.ParseError, match="exactly one"):
        core.select_own_quote(_edit(_page("nzd_top", "2026-12-13"), f), nzd_top.CORRIDOR)


def test_arithmetic_mismatch_is_an_error():
    def f(data):
        next(q for q in _quotes(data) if q.get("alias") == "wise")["receivedAmount"] = 1300.0
    with pytest.raises(core.ParseError, match="arithmetic"):
        core.select_own_quote(_edit(_page("nzd_top", "2026-12-13"), f), nzd_top.CORRIDOR)


def test_other_amount_or_wrong_corridor_is_an_error():
    def amt(data):
        data["props"]["pageProps"]["model"]["comparisonTable"]["sendAmount"] = 500
    with pytest.raises(core.ParseError, match="sendAmount"):
        core.select_own_quote(_edit(_page("aud_fjd", "2026-12-13"), amt), aud_fjd.CORRIDOR)
    with pytest.raises(core.ParseError, match="expected NZD->TOP"):
        core.select_own_quote(_page("aud_fjd", "2026-12-13"), nzd_top.CORRIDOR)


def _fake(monkeypatch, tmp_path, **kw):
    res = FetchResult(url=aud_fjd.SOURCE_URL, status_code=kw.get("status", 200), headers={},
                      body_text=kw.get("body", ""), sha256="b" * 64,
                      archive_path=core.ARCHIVE_ROOT / "wise" / "y.json.gz", fetched_at=NOW,
                      challenge=kw.get("challenge"), connection_error=kw.get("conn"))
    monkeypatch.setattr(core, "fetch_and_archive", lambda *a, **k: res)


@pytest.mark.parametrize("kw,status,needle", [
    ({"conn": "ReadTimeout: timed out"}, "error", "connection failed"),
    ({"challenge": "Just a moment"}, "blocked", "challenge page"),
    ({"status": 503}, "error", "HTTP 503"),
    ({"body": "<html>no data</html>"}, "error", "__NEXT_DATA__ not found"),
])
def test_failures_become_one_honest_row(monkeypatch, tmp_path, kw, status, needle):
    _fake(monkeypatch, tmp_path, **kw)
    rows = aud_fjd.run("run-test")
    assert len(rows) == 1 and rows[0]["availability_status"] == status and needle in rows[0]["status_detail"]
    assert rows[0]["amount_received"] is None and rows[0]["fee"] is None
    build_validator(load_schema()).validate(rows[0])


@pytest.mark.parametrize("key", list(PAGES))
def test_served_locale_disclosed_only_when_redirected(key, tmp_path):
    """Round 11: Wise serves its US-locale page for the NZ converter URL. The row says so, from
    the archived page's own canonical link; an AU row, served as requested, carries no note."""
    c = PAGES[key][0]
    html = _page(*key)
    canonical = core.served_canonical(html)
    r = core.build_observation(corridor=c, quote=core.select_own_quote(html, c), sha256="a" * 64,
                               archive_path=core.ARCHIVE_ROOT / "wise" / "x.json.gz",
                               collected_at=NOW, collection_run_id="run-test", canonical=canonical)
    build_validator(load_schema()).validate(r)
    if key[0].startswith("nzd_"):
        assert canonical == c.source_url.replace("/nz/", "/us/")
        assert f"states its canonical URL as {canonical}" in r["status_detail"]
        assert c.source_url in r["status_detail"]
    else:
        assert canonical == c.source_url
        assert "canonical" not in r["status_detail"]


def test_run_corridor_passes_served_canonical(monkeypatch, tmp_path):
    html = _page("nzd_top", "2026-12-13")
    fake = FetchResult(url=nzd_top.CORRIDOR.source_url, status_code=200, headers={}, body_text=html,
                       sha256="b" * 64, archive_path=core.ARCHIVE_ROOT / "wise" / "y.json.gz",
                       fetched_at=NOW, challenge=None)
    monkeypatch.setattr(core, "fetch_and_archive", lambda *a, **k: fake)
    [r] = core.run_corridor(nzd_top.CORRIDOR, "run-test")
    assert r["connector_version"] == "0.1.1"
    assert "https://wise.com/us/currency-converter/nzd-to-top-rate" in r["status_detail"]
