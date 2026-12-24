"""Golden tests for challenge-page detection (Round 3, reports/03-endpoints.md).

Positive case runs against the real Incapsula challenge page ANZ NZ served in Round 2
(tests/fixtures/challenge-pages/incapsula-anz-nz.html) -- not a synthetic example. Negative
cases guard against the specific false positives Round 2's sweep actually produced: Wise's own
bundled "Captcha" error-message strings, Western Union's Akamai *hostname* (not a challenge),
and Remitly's unrelated `this.blocked` JS variable.
"""
import gzip
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

import collect.archive as archive_mod
from collect.archive import (
    archive_bytes,
    archive_failure,
    detect_challenge,
    fetch_and_archive,
    read_archived_body,
    read_archived_bytes,
)

FIXTURE = Path(__file__).parent / "fixtures" / "challenge-pages" / "incapsula-anz-nz.html"
# Round 8: ANZ Australia's genuine rates page, fetched 2026-12-10 (HTTP 200). It loads
# Imperva's bot-management script (/_Incapsula_Resource) but is a real page -- the old
# detector flagged it as blocked.
ANZ_AU_REAL = Path(__file__).parent / "fixtures" / "challenge-pages" / "anz-au-real-rates-page-2026-12-10.html"


def test_detects_the_real_anz_nz_incapsula_challenge():
    body = FIXTURE.read_text(encoding="utf-8")
    marker = detect_challenge(body)
    assert marker is not None
    assert "Incapsula" in marker


def test_round2_incapsula_challenge_still_detected_with_status_and_expected_content():
    # The challenge page lacks the content a rates connector expects, so naming that content
    # must not hide the challenge; and it must be caught at the status it was served with.
    body = FIXTURE.read_text(encoding="utf-8")
    for status in (200, 403):
        assert detect_challenge(body, status_code=status, expected=("fxratestable",)) is not None


def test_no_false_positive_on_anz_au_real_page_loading_bot_management_script():
    body = ANZ_AU_REAL.read_text(encoding="utf-8")
    assert "_Incapsula_Resource" in body  # the script reference that used to trigger it
    assert detect_challenge(body) is None
    assert detect_challenge(body, status_code=200) is None
    assert detect_challenge(body, status_code=200, expected=("fxratestable",)) is None


def test_refusal_status_with_script_and_no_expected_content_is_a_challenge():
    body = '<html><head><script src="/_Incapsula_Resource?x=1"></script></head><body></body></html>'
    assert detect_challenge(body, status_code=403, expected=("fxratestable",)) is not None
    # The same body served 200 is not judged a challenge on the script alone.
    assert detect_challenge(body, status_code=200, expected=("fxratestable",)) is None


def test_expected_content_present_overrides_script_reference_even_on_403():
    body = ANZ_AU_REAL.read_text(encoding="utf-8")
    assert detect_challenge(body, status_code=403, expected=("fxratestable",)) is None


def test_no_false_positive_on_wise_bundled_captcha_strings():
    # Actual substring pulled from wise.body.html in Round 2's sweep -- a bundled UI
    # localisation string, not a challenge served to this request.
    body = (
        '{"security.web.captcha.error.message":"Captcha verification failed to load. '
        'See ou...","security.web.captcha.not-initialized-error.message":"Captcha not '
        'initialized."}'
    )
    assert detect_challenge(body) is None


def test_no_false_positive_on_akamai_hostname():
    # Actual substring pulled from western-union.body.html -- an Akamai mPulse RUM beacon
    # hostname embedded in a real page, not a challenge.
    body = '"htyuw6dijbdli2vbigca-f-8f47f10ed-clientnsv4-s.akamaihd.net"'
    assert detect_challenge(body) is None


def test_no_false_positive_on_unrelated_js_blocked_variable():
    # Actual substring pulled from remitly.body.html -- a New Relic agent's internal state
    # variable named "blocked", nothing to do with bot management.
    body = "entIdentifier=e,this.ee=n.ee.get(e),this.featureName=t,this.blocked=!1}"
    assert detect_challenge(body) is None


def test_no_false_positive_on_ordinary_real_page():
    body = "<html><head><title>Foreign exchange rates - CommBank</title></head><body>real content</body></html>"
    assert detect_challenge(body) is None


def test_archive_bytes_round_trips_binary_content_exactly(tmp_path, monkeypatch):
    # Round 4 fix: archive_bytes() used to decode every body as UTF-8 with errors="replace",
    # which would silently corrupt a real binary payload (an .xlsx, a .pdf) on first use.
    import collect.archive as archive_mod

    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)

    binary_body = bytes(range(256)) * 4  # not valid UTF-8 -- exercises the base64 path
    sha256, path = archive_bytes(
        "test-provider", "https://example.test/file.xlsx", 200, {}, binary_body,
        fetched_at=datetime(2026, 9, 10, tzinfo=timezone.utc),
    )

    recovered = read_archived_bytes(path)
    assert recovered == binary_body

    with pytest.raises(ValueError):
        read_archived_body(path)  # binary content -- read_archived_body must refuse, not mangle it


def test_archive_bytes_round_trips_text_content_exactly(tmp_path, monkeypatch):
    import collect.archive as archive_mod

    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)

    text_body = "<html>café — real unicode text</html>".encode("utf-8")
    sha256, path = archive_bytes(
        "test-provider", "https://example.test/page.html", 200, {}, text_body,
        fetched_at=datetime(2026, 9, 10, tzinfo=timezone.utc),
    )

    assert read_archived_body(path) == text_body.decode("utf-8")
    assert read_archived_bytes(path) == text_body


def test_archive_failure_records_a_real_resolvable_artefact(tmp_path, monkeypatch):
    # Round 5 (reports/05-live.md, Task D): a connection failure has no response body to
    # archive, but CLAUDE.md section 1.2 still requires every observation -- including an
    # error one -- to trace to a real archived artefact. archive_failure() archives a record
    # of the attempt and its failure instead of faking a payload or an unresolvable hash.
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)

    error = ConnectionError("[Errno 8] nodename nor servname provided, or not known")
    sha256, path = archive_failure(
        "test-provider", "https://this-domain-does-not-exist.invalid/rates", error,
        fetched_at=datetime(2026, 9, 10, tzinfo=timezone.utc),
    )

    assert path.is_file()  # a real file -- this is what "resolves to archive/" actually checks
    body = json.loads(read_archived_body(path))
    assert body["error_type"] == "ConnectionError"
    assert "nodename" in body["error_message"]
    assert body["url"] == "https://this-domain-does-not-exist.invalid/rates"


def test_fetch_and_archive_catches_a_connection_failure_instead_of_raising(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)

    def _raise(*args, **kwargs):
        raise httpx.ConnectError("simulated DNS failure")

    monkeypatch.setattr(archive_mod, "fetch", _raise)

    result = fetch_and_archive("test-provider", "https://this-domain-does-not-exist.invalid/rates")

    assert result.connection_error is not None
    assert "ConnectError" in result.connection_error
    assert result.status_code is None
    assert result.challenge is None
    assert result.archive_path.is_file()  # the failure itself was archived, not swallowed


# Final URL and redirect chain in the archive envelope (report 11 section 10.1, 2026-12-16).
# Mocked transports only: no request leaves the test.

def _envelope(path):
    import gzip
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def _mock(routes):
    """routes: {url: (status, headers, body)}."""
    def handler(request):
        status, headers, body = routes[str(request.url)]
        return httpx.Response(status, headers=headers, content=body)
    return httpx.MockTransport(handler)


def test_single_redirect_records_final_url_and_one_hop(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)
    req, dst = "https://example.test/nz/page", "https://example.test/us/page"
    t = _mock({req: (301, {"location": dst}, b""), dst: (200, {}, b"<html>price</html>")})
    res = fetch_and_archive("p", req, transport=t)
    env = _envelope(res.archive_path)
    assert env["url"] == req
    assert env["final_url"] == dst == res.final_url
    assert env["redirects"] == [{"url": req, "status_code": 301, "location": dst}]
    assert res.body_text == "<html>price</html>"


def test_two_hop_redirect_records_both_hops_in_order(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)
    a, b, c = "https://example.test/a", "https://example.test/b", "https://example.test/c"
    t = _mock({a: (302, {"location": b}, b""), b: (307, {"location": c}, b""), c: (200, {}, b"ok")})
    env = _envelope(fetch_and_archive("p", a, transport=t).archive_path)
    assert env["final_url"] == c
    assert [(h["url"], h["status_code"], h["location"]) for h in env["redirects"]] == [(a, 302, b), (b, 307, c)]


def test_no_redirect_still_records_both_keys(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)
    url = "https://example.test/plain"
    res = fetch_and_archive("p", url, transport=_mock({url: (200, {}, b"ok")}))
    env = _envelope(res.archive_path)
    assert env["final_url"] == url == res.final_url
    assert env["redirects"] == []


def test_non_fetch_callers_envelope_unchanged(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)
    _, path = archive_bytes("p", "https://example.test/x", 200, {}, b"body")
    assert "final_url" not in _envelope(path) and "redirects" not in _envelope(path)
    _, path = archive_failure("p", "https://example.test/y", RuntimeError("boom"))
    assert "final_url" not in _envelope(path) and "redirects" not in _envelope(path)


def test_hash_is_over_body_only_so_redirect_metadata_changes_no_path(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)
    when = datetime(2026, 12, 16, tzinfo=timezone.utc)
    sha_a, path_a = archive_bytes("p", "https://example.test/x", 200, {}, b"same", fetched_at=when)
    sha_b, path_b = archive_bytes("q", "https://example.test/x", 200, {}, b"same", fetched_at=when,
                                  final_url="https://example.test/y", redirects=[])
    assert sha_a == sha_b and path_a.name == path_b.name


# Header values never stored (maintainer decision 2026-12-24): names kept, values replaced.

def test_cookie_authorization_and_token_header_values_are_not_stored(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)
    url = "https://example.test/api"
    body = b'{"fee":399}'
    hdrs = {"Set-Cookie": "sid=abc123", "X-Auth-Token": "eyJhbGciOi.secret.sig", "x-csrf-token": "t0k",
            "X-Session-Id": "s1", "Authorization": "Bearer xyz", "Content-Type": "application/json",
            "Access-Control-Expose-Headers": "X-Auth-Token"}
    res = fetch_and_archive("p", url, transport=_mock({url: (200, hdrs, body)}))
    env = _envelope(res.archive_path)
    h = {k.lower(): v for k, v in env["headers"].items()}
    for name in ("set-cookie", "x-auth-token", "x-csrf-token", "x-session-id", "authorization"):
        assert h[name] == archive_mod.HEADER_VALUE_PLACEHOLDER
    assert h["content-type"] == "application/json"
    assert h["access-control-expose-headers"] == "X-Auth-Token"   # a header *naming* a token is kept
    raw = gzip.decompress(res.archive_path.read_bytes()).decode()
    for secret in ("abc123", "eyJhbGciOi", "t0k", "Bearer xyz"):
        assert secret not in raw
    import hashlib
    assert res.sha256 == hashlib.sha256(body).hexdigest() and res.archive_path.name == f"{res.sha256}.json.gz"
    assert env["body"] == body.decode()


def test_header_redaction_changes_no_hash_or_path(tmp_path, monkeypatch):
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path)
    when = datetime(2026, 12, 24, tzinfo=timezone.utc)
    sha_a, path_a = archive_bytes("p", "https://example.test/x", 200, {}, b"same", fetched_at=when)
    sha_b, path_b = archive_bytes("q", "https://example.test/x", 200, {"x-auth-token": "t"}, b"same", fetched_at=when)
    assert sha_a == sha_b and path_a.name == path_b.name
