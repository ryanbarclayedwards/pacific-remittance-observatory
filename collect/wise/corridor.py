"""Wise -- shared core for the per-corridor connectors (Tier 2, public_quote). Round 10.

Source: Wise's public currency-converter page for a corridor. Its server-rendered Next.js data
(`<script id="__NEXT_DATA__">`) holds `props.pageProps.model.comparisonTable`: a fixed send
amount (1,000 units of the sending currency) and a list of `quotes`.

**Wise's own quote only (maintainer rule, PROVIDERS.md; CLAUDE.md section 1.4).** The `quotes`
list also holds quotes for other firms (banks and money transfer operators) that *Wise*
collected. Those are Wise's data about its competitors -- a comparison site's back end -- and
are never read, stored or used. `select_own_quote()` returns exactly the one entry whose
`alias` is "wise" and nothing else; only four fields are read from it. Zero or several such
entries is a parse error, never a fallback. tests/test_wise.py checks that no other entry's
values can reach an output row.

The archived artefact is the full page as served (section 1.2: normalisation is a pure function
of the archived response). It therefore incidentally contains Wise's figures for other firms.
Nothing reads them. Maintainer decision 2026-12-13: archive as served, like every third-party
page under archive/ (verification only, outside the project's licence).

The amount is fixed at 1,000: that is what the page serves. Other amounts were not tried
(Round 10 plan). The page states no pay-in method for its quote, so funding_method is null.

Fee arithmetic is checked at parse time: (amount - fee) x rate must equal amount received to
the cent, as it did on every page seen in triage; a mismatch is an error row, never a guess.
That check guards against reading the wrong fields. It does **not** set
amount_sent_includes_fee: the page never says whether the fee is deducted, and METHODOLOGY
§2.2 forbids back-solving that flag from which formula fits, so it stays null. The page does
not label the fee's currency either; fee_currency is recorded as the sending currency (the
table's sourceCurrency) and status_detail says that this is a reading, not a label.
"""
from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from collect.archive import ARCHIVE_ROOT, fetch_and_archive

PROVIDER_ID = "wise"
PROVIDER_NAME_RAW = "Wise"
OWN_ALIAS = "wise"
SEND_AMOUNT = 1000.0
NEXT_DATA_RE = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
# The page's own statement of which URL it is (Round 11, CLAIMS I11). Wise redirects its NZ
# converter pages to the US-locale page (`/nz/...nzd-to-top-rate` -> `/us/...`). The collector
# does not record redirect targets, so the served page's canonical link is the archived evidence
# of where the request landed.
CANONICAL_RE = re.compile(r'<link rel="canonical" href="([^"]+)"')


def served_canonical(html_text: str) -> str | None:
    """The canonical URL the served page states for itself, or None if it states none."""
    m = CANONICAL_RE.search(html_text)
    return m.group(1) if m else None
TOLERANCE = 0.011  # amount received is published to the cent


class ParseError(Exception):
    pass


@dataclass(frozen=True)
class Corridor:
    connector_id: str
    connector_version: str
    methodology_version: str
    source_url: str
    origin_country_iso3: str
    origin_currency: str
    destination_country_iso3: str
    destination_currency: str


@dataclass(frozen=True)
class OwnQuote:
    rate: float
    fee: float
    received: float
    date_collected: str | None


def select_own_quote(html_text: str, corridor: Corridor) -> OwnQuote:
    """Wise's own quote from the page, and nothing else from the quotes list."""
    m = NEXT_DATA_RE.search(html_text)
    if not m:
        raise ParseError("__NEXT_DATA__ not found")
    try:
        data = json.loads(m.group(1))
        table = data["props"]["pageProps"]["model"]["comparisonTable"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise ParseError(f"comparisonTable not found in __NEXT_DATA__: {exc!r}")
    if (table.get("sourceCurrency"), table.get("targetCurrency")) != (corridor.origin_currency, corridor.destination_currency):
        raise ParseError(f"page is for {table.get('sourceCurrency')}->{table.get('targetCurrency')}, "
                         f"expected {corridor.origin_currency}->{corridor.destination_currency}")
    if table.get("sendAmount") != SEND_AMOUNT:
        raise ParseError(f"sendAmount is {table.get('sendAmount')!r}, expected {SEND_AMOUNT:g}")
    quotes = table.get("quotes")
    if not isinstance(quotes, list):
        raise ParseError("quotes is not a list")
    own = [q for q in quotes if isinstance(q, dict) and q.get("alias") == OWN_ALIAS]
    if len(own) != 1:
        raise ParseError(f"expected exactly one quote with alias {OWN_ALIAS!r}, found {len(own)}")
    q = own[0]
    try:
        rate, fee, received = float(q["rate"]), float(q["fees"]), float(q["receivedAmount"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ParseError(f"Wise's own quote lacks a numeric rate, fees or receivedAmount: {exc!r}")
    if rate <= 0 or fee < 0 or received <= 0:
        raise ParseError(f"implausible own quote: rate {rate}, fee {fee}, received {received}")
    if abs((SEND_AMOUNT - fee) * rate - received) > TOLERANCE:
        raise ParseError(f"arithmetic does not check: ({SEND_AMOUNT:g} - {fee}) x {rate} = "
                         f"{(SEND_AMOUNT - fee) * rate:.4f}, page says {received}")
    date_collected = q.get("dateCollected")
    return OwnQuote(rate, fee, received, date_collected if isinstance(date_collected, str) else None)


def _iso(ts: str | None) -> str | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).isoformat()
    except ValueError:
        return None


def _row(c: Corridor, collected_at: datetime, collection_run_id: str) -> dict:
    return {
        "observation_id": str(uuid.uuid4()),
        "collection_run_id": collection_run_id,
        "supersedes": None,
        "correction_reason": None,
        "collected_at": collected_at.isoformat(),
        "provider_quote_timestamp": None,
        "source_last_updated": None,
        "quote_validity_text": None,
        "collection_method": "public_quote",
        "source_system": "collector",
        "source_url": c.source_url,
        "connector_id": c.connector_id,
        "connector_version": c.connector_version,
        "methodology_version": c.methodology_version,
        "origin_country_iso3": c.origin_country_iso3,
        "origin_currency": c.origin_currency,
        "destination_country_iso3": c.destination_country_iso3,
        "destination_currency": c.destination_currency,
        "amount_sent": SEND_AMOUNT,
        "amount_sent_includes_fee": None,
        "provider_id": PROVIDER_ID,
        "provider_name_raw": PROVIDER_NAME_RAW,
        "provider_name_canonical": PROVIDER_NAME_RAW,
        "provider_type": "global_mto",
        "option_id": None,
        "option_name_raw": None,
        "funding_method": None,
        "delivery_method": None,
        "amount_received": None,
        "fee": None,
        "fee_currency": None,
        "fee_is_promotional": None,
        "rate_is_promotional": None,
        "promotion_detail": None,
        "provider_fx_rate": None,
        "benchmark_fx_rate": None,
        "benchmark_source": None,
        "benchmark_observation_id": None,
        "speed_text": None,
        "speed_hours_min": None,
        "speed_hours_max": None,
        "notes": None,
    }


def _rel(path: Path | None) -> str | None:
    return str(path.relative_to(ARCHIVE_ROOT.parent)) if path else None


def build_observation(*, corridor: Corridor, quote: OwnQuote, sha256: str, archive_path: Path,
                      collected_at: datetime, collection_run_id: str, canonical: str | None = None) -> dict:
    """Pure: Wise's own parsed quote -> one observation. `canonical` is the served page's own
    canonical URL; when it differs from the URL requested, status_detail says so."""
    c = corridor
    served = ""
    if canonical and canonical.rstrip("/") != c.source_url.rstrip("/"):
        served = (f" The page served for {c.source_url} states its canonical URL as {canonical} "
                  f"(Wise redirected the request to a different locale's page; the quote is that "
                  f"page's).")
    r = _row(c, collected_at, collection_run_id)
    r.update({
        "provider_quote_timestamp": _iso(quote.date_collected),
        "amount_received": quote.received,
        "fee": quote.fee,
        "fee_currency": c.origin_currency,
        "provider_fx_rate": quote.rate,
        "availability_status": "observed",
        "status_detail": (
            f"Wise's own quote from its public converter page's server data: {SEND_AMOUNT:g} "
            f"{c.origin_currency} sent, fee {quote.fee:g}, rate {quote.rate} {c.destination_currency} "
            f"per {c.origin_currency}, {quote.received:g} {c.destination_currency} received. "
            f"({SEND_AMOUNT:g} - fee) x rate equals the amount received to the cent, but the page does "
            f"not state whether the fee is deducted, so amount_sent_includes_fee is null (METHODOLOGY "
            f"§2.2). The page does not label the fee's currency; it is recorded as {c.origin_currency}, "
            f"the table's sending currency. Quote time is Wise's own 'dateCollected'. Pay-in method "
            f"not stated (funding_method null). Only Wise's own entry was read; the same page's quotes "
            f"for other firms are Wise's data and are not used."
            + served
        ),
        "raw_payload_sha256": sha256,
        "raw_payload_path": _rel(archive_path),
    })
    return r


def error_observation(*, corridor: Corridor, reason: str, sha256: str | None, archive_path: Path | None,
                      collected_at: datetime, collection_run_id: str,
                      availability_status: str = "error") -> dict:
    r = _row(corridor, collected_at, collection_run_id)
    r.update({
        "availability_status": availability_status,
        "status_detail": reason,
        "raw_payload_sha256": sha256 or "0" * 64,
        "raw_payload_path": _rel(archive_path),
    })
    return r


def run_corridor(corridor: Corridor, collection_run_id: str) -> list[dict]:
    res = fetch_and_archive(PROVIDER_ID, corridor.source_url, expected=("__NEXT_DATA__",))
    common = dict(corridor=corridor, sha256=res.sha256, archive_path=res.archive_path,
                  collected_at=res.fetched_at, collection_run_id=collection_run_id)
    url = corridor.source_url
    if res.connection_error is not None:
        return [error_observation(reason=f"connection failed fetching {url}: {res.connection_error}", **common)]
    if res.challenge is not None:
        return [error_observation(reason=f"challenge page detected ({res.challenge!r}) fetching {url}",
                                  availability_status="blocked", **common)]
    if res.status_code != 200:
        return [error_observation(reason=f"HTTP {res.status_code} fetching {url}", **common)]
    try:
        quote = select_own_quote(res.body_text, corridor)
    except ParseError as exc:
        return [error_observation(reason=f"parse error: {exc}", **common)]
    return [build_observation(quote=quote, canonical=served_canonical(res.body_text), **common)]
