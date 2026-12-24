"""Shared fetch and archive helpers.

fetch() -> archive_bytes() -> (sha256, path) is the first two steps of the CLAUDE.md section
2.2 lifecycle (fetch -> hash -> archive -> parse -> normalise -> validate -> append) shared by
every connector. Nothing here parses or interprets a payload for its OWN meaning -- that is
each connector's own job, against the archived bytes, never against a live re-fetch. The one
exception is detect_challenge(): every connector must be able to tell a real page from a bot
challenge or interstitial before attempting to parse it as content (Round 3,
reports/03-endpoints.md), so that check lives here, in the common fetch path, rather than being
left to each connector to remember on its own.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
ARCHIVE_ROOT = REPO_ROOT / "archive"

# Round 4 correction (reports/04-historical.md): the repository URL previously here
# ("github.com/devpolicy/...") was a placeholder that was never actually verified as real --
# flagged and removed rather than continuing to send an unverified claim to every site this
# project fetches from. Replace with the real repository URL once the maintainer publishes it
# (CLAUDE.md section 1.5 requires an honest contact URL, not a plausible-looking one).
# Round 8 (reports/08-expansion.md): the repository is published, so the honest contact URL
# CLAUDE.md section 1.5 requires is now real. The earlier institutional attribution is removed:
# this is a personal project, not a Development Policy Centre or ANU product.
USER_AGENT = (
    "PacificRemittanceObservatory/0.2 "
    "(+https://github.com/ryanbarclayedwards/pacific-remittance-observatory)"
)

# Response headers whose values are never written to the archive, only their names (maintainer
# decision 2026-12-24, Round 14). A cookie, an authorization value or a token a server hands out
# (e.g. Rocket Remit's anonymous `x-auth-token`) is not evidence of a price, and storing it would
# publish it. Matched case-insensitively: these exact names, plus any name containing one of
# the fragments. The body, and so raw_payload_sha256 and the archive path, are never affected.
HEADER_VALUES_NOT_STORED = frozenset({"set-cookie", "cookie", "authorization", "proxy-authorization"})
HEADER_NAME_FRAGMENTS_NOT_STORED = re.compile(r"token|auth|session|secret|api[-_]?key|csrf|xsrf", re.I)
HEADER_VALUE_PLACEHOLDER = "[value not stored]"


def stored_headers(headers: dict) -> dict:
    """The response headers as written to the archive envelope: every name kept, but the value of
    a cookie, authorization or token-bearing header replaced by HEADER_VALUE_PLACEHOLDER."""
    return {k: (HEADER_VALUE_PLACEHOLDER
                if k.lower() in HEADER_VALUES_NOT_STORED or HEADER_NAME_FRAGMENTS_NOT_STORED.search(k)
                else v)
            for k, v in headers.items()}


# Phrases from the *visible body* of known bot-challenge and interstitial pages. Deliberately
# conservative: Round 2's sweep found several false-positive-prone strings in genuine pages
# (Wise's own bundled "Captcha" error-message strings, Western Union's Akamai *hostname*,
# Remitly's unrelated `this.blocked` JS variable). A marker here must be a phrase a real page
# would essentially never contain incidentally. Extend this list only from an actually-observed
# challenge page, not from guessing.
#
# Round 8 (reports/08-expansion.md): "_Incapsula_Resource" was removed from this list. It is
# the path of Imperva's bot-management *script*, which real pages load too: ANZ Australia's
# genuine rates page includes it and was being flagged as blocked. Loading a bot-management
# script is not a challenge. A challenge is judged by the page's body, its status, and the
# absence of the content the connector expects -- never by the mere presence of such a script.
CHALLENGE_MARKERS = (
    "Incapsula incident ID",
    "Request unsuccessful. Incapsula",
    "Pardon Our Interruption",
    "Attention Required! | Cloudflare",
    "Checking your browser before accessing",
    "Enable JavaScript and cookies to continue",
    "Please verify you are a human",
    "Please complete the security check to access",
    "Access to this page has been denied",
)

# References to bot-management scripts. On their own these prove nothing (real pages load
# them). They count only together with a refusal status AND no expected content.
BOT_MANAGEMENT_SCRIPT_REFS = (
    "_Incapsula_Resource",
    "/cdn-cgi/challenge-platform/",
)
REFUSAL_STATUSES = (403, 429)


def detect_challenge(
    body_text: str,
    *,
    status_code: int | None = None,
    expected: tuple[str, ...] | list[str] | None = None,
) -> str | None:
    """Returns a short reason if the response is a bot-challenge or interstitial page, else
    None. A hit means: record availability_status = "blocked" and stop -- never attempt to
    parse the body as real content (CLAUDE.md section 1.5).

    Judged from the page itself, in this order:
      1. If `expected` is given and any of those strings is present, the real content arrived:
         not a challenge, whatever scripts the page also loads.
      2. A visible challenge phrase (CHALLENGE_MARKERS) in the body: a challenge.
      3. A refusal status (403/429) with a bot-management script reference and no expected
         content: a challenge.
    A bot-management script reference alone, on a 200 page, is never a challenge.
    """
    if expected and any(e in body_text for e in expected):
        return None
    for marker in CHALLENGE_MARKERS:
        if marker in body_text:
            return marker
    if status_code in REFUSAL_STATUSES:
        for ref in BOT_MANAGEMENT_SCRIPT_REFS:
            if ref in body_text:
                return f"HTTP {status_code} with bot-management script {ref!r} and no expected content"
    return None


@dataclass
class FetchResult:
    url: str
    status_code: int | None
    headers: dict
    body_text: str
    sha256: str
    archive_path: Path
    fetched_at: datetime
    challenge: str | None
    connection_error: str | None = None
    final_url: str | None = None  # the URL the body was served from, after any redirects


def fetch(url: str, *, user_agent: str = USER_AGENT, timeout: float = 30.0,
          transport: httpx.BaseTransport | None = None) -> httpx.Response:
    """A single honest GET. No retries, no header spoofing, no CAPTCHA/challenge handling.

    A non-200 response or a bot-challenge page is not retried here -- the caller decides what
    that means for availability_status. This function never tries to get past a block.

    `transport` exists for tests only (an httpx.MockTransport); collection never passes it.
    """
    with httpx.Client(headers={"User-Agent": user_agent}, timeout=timeout, follow_redirects=True,
                      transport=transport) as client:
        return client.get(url)


def redirect_chain(resp: httpx.Response) -> list[dict]:
    """One entry per redirect hop, in order: the hop's URL, status code and Location header as
    sent. [] when the request was not redirected."""
    return [{"url": str(h.url), "status_code": h.status_code, "location": h.headers.get("location")}
            for h in resp.history]


def archive_bytes(
    provider_slug: str,
    url: str,
    status_code: int,
    headers: dict,
    body: bytes,
    *,
    fetched_at: datetime | None = None,
    final_url: str | None = None,
    redirects: list[dict] | None = None,
) -> tuple[str, Path]:
    """Hash the raw response body, wrap it with metadata, gzip it to
    archive/<provider>/<YYYY>/<MM>/<DD>/<sha256>.json.gz.

    The hash is computed over the raw body exactly as received -- raw_payload_sha256 in an
    observation row is this value, and the archive path it must resolve to is derived from
    the same hash, so the two can never drift apart.

    Body encoding (fixed Round 4, reports/04-historical.md): a real payload isn't always UTF-8
    text -- an .xlsx or .pdf source is binary. Round 3's version of this function silently
    corrupted any non-UTF-8 body via `errors="replace"`, which would have quietly mangled a
    binary archive on first real use. Text bodies are stored as UTF-8 text as before (encoding
    "utf-8"); anything that doesn't decode cleanly is stored base64-encoded (encoding "base64")
    instead, byte-for-byte recoverable either way.

    `final_url` and `redirects` (from 2026-12-16, report 11 section 10.1): given by
    fetch_and_archive() on every fetch, written into the envelope beside `url` -- even when
    there was no redirect (final_url == url, redirects == []), so a missing key means
    "archived before this change", never "not redirected". Non-fetch callers (ingests,
    backfills, archive_failure) leave them out and their envelopes are unchanged. They are
    metadata only: the hash is over the body, so they change no hash or path.

    Returns (sha256_hex, archive_path). Idempotent: fetching byte-identical content twice
    writes the same file once -- the first envelope (url, fetched_at, final_url, redirects)
    wins; archive files are never rewritten.
    """
    fetched_at = fetched_at or datetime.now(timezone.utc)
    sha256 = hashlib.sha256(body).hexdigest()

    try:
        body_text = body.decode("utf-8")
        encoding = "utf-8"
    except UnicodeDecodeError:
        body_text = base64.b64encode(body).decode("ascii")
        encoding = "base64"

    envelope = {
        "url": url,
        **({"final_url": final_url, "redirects": redirects if redirects is not None else []}
           if final_url is not None else {}),
        "fetched_at": fetched_at.isoformat(),
        "status_code": status_code,
        "headers": stored_headers(headers),
        "encoding": encoding,
        "body": body_text,
    }

    day_dir = ARCHIVE_ROOT / provider_slug / f"{fetched_at:%Y}" / f"{fetched_at:%m}" / f"{fetched_at:%d}"
    day_dir.mkdir(parents=True, exist_ok=True)
    path = day_dir / f"{sha256}.json.gz"

    if not path.exists():
        with gzip.open(path, "wt", encoding="utf-8") as f:
            json.dump(envelope, f, ensure_ascii=False)

    return sha256, path


def archive_failure(
    provider_slug: str, url: str, error: Exception, *, fetched_at: datetime | None = None
) -> tuple[str, Path]:
    """When fetch() fails before any response is received -- DNS failure, connection refused,
    timeout -- there is no response body to archive. CLAUDE.md section 1.2 still requires every
    observation, including an error one, to trace to a real archived artefact resolving under
    archive/ (the CI gate enforces this unconditionally, not just for successes). So: archive a
    record of the attempt and its failure -- the URL, when it was tried, and the exception --
    rather than faking a payload or a placeholder hash that resolves to nothing."""
    fetched_at = fetched_at or datetime.now(timezone.utc)
    body = json.dumps(
        {
            "url": url,
            "attempted_at": fetched_at.isoformat(),
            "error_type": type(error).__name__,
            "error_message": str(error),
        },
        sort_keys=True,
    ).encode("utf-8")
    return archive_bytes(provider_slug, url, 0, {}, body, fetched_at=fetched_at)


def read_archived_bytes(path: Path) -> bytes:
    """Read back the exact raw bytes originally archived, regardless of encoding. The
    byte-for-byte source of truth -- prefer this over read_archived_body() for anything that
    isn't known to be text (a spreadsheet, a PDF, an image)."""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        envelope = json.load(f)
    if envelope.get("encoding") == "base64":
        return base64.b64decode(envelope["body"])
    return envelope["body"].encode("utf-8")


def read_archived_body(path: Path) -> str:
    """Read back the raw body as text from an archived .json.gz file -- used by golden tests
    to prove a parser runs against exactly what was archived, not a live re-fetch. Raises if
    the archived body is binary (base64-encoded) -- use read_archived_bytes() for that."""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        envelope = json.load(f)
    if envelope.get("encoding") == "base64":
        raise ValueError(f"{path} holds binary content -- use read_archived_bytes() instead")
    return envelope["body"]


def fetch_and_archive(
    provider_slug: str,
    url: str,
    *,
    user_agent: str = USER_AGENT,
    timeout: float = 30.0,
    expected: tuple[str, ...] | None = None,
    transport: httpx.BaseTransport | None = None,
) -> FetchResult:
    """The common fetch path every connector should use: fetch -> hash -> archive -> check for
    a challenge page, in one call. Always archives the response, even a challenge page -- a
    block is a finding and gets recorded, per CLAUDE.md section 1.5, not silently dropped.

    Callers must check `.challenge` before attempting to parse `.body_text` as real content:
    a non-None value means stop and emit availability_status = "blocked", never parse further.
    Callers must also check `.connection_error` first of all -- a non-None value means the
    fetch never got a response at all (DNS failure, connection refused, timeout); `.status_code`
    and `.body_text` carry no information in that case, and the archived artefact is a record
    of the failed attempt (archive_failure()), not a response.

    `expected`: strings the connector's real content always contains. Passing them lets the
    challenge check tell a real page that loads a bot-management script from a challenge.
    """
    fetched_at = datetime.now(timezone.utc)
    try:
        resp = fetch(url, user_agent=user_agent, timeout=timeout, transport=transport)
    except Exception as exc:  # noqa: BLE001 -- deliberately broad: any network-level failure
        sha256, path = archive_failure(provider_slug, url, exc, fetched_at=fetched_at)
        return FetchResult(
            url=url,
            status_code=None,
            headers={},
            body_text="",
            sha256=sha256,
            archive_path=path,
            fetched_at=fetched_at,
            challenge=None,
            connection_error=f"{type(exc).__name__}: {exc}",
        )
    final_url = str(resp.url)
    sha256, path = archive_bytes(
        provider_slug, url, resp.status_code, dict(resp.headers), resp.content, fetched_at=fetched_at,
        final_url=final_url, redirects=redirect_chain(resp),
    )
    try:
        body_text = read_archived_body(path)
        challenge = detect_challenge(body_text, status_code=resp.status_code, expected=expected)
    except ValueError:
        # Binary content (e.g. a PDF/xlsx fee schedule) -- not text, so not a text-based
        # challenge page either. The connector calling this is responsible for choosing
        # read_archived_bytes() instead of relying on .body_text.
        body_text = ""
        challenge = None
    return FetchResult(
        url=url,
        status_code=resp.status_code,
        headers=dict(resp.headers),
        body_text=body_text,
        sha256=sha256,
        archive_path=path,
        fetched_at=fetched_at,
        challenge=challenge,
        final_url=final_url,
    )
