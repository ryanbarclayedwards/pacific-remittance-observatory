"""Reserve Bank of Fiji -- daily benchmark rate connector (Round 8, reports/08-expansion.md).

Tier 1 (published_tariff). The RBF homepage server-renders an "Exchange Rates" block: a date
("10 December 2026") followed by `<h4>AUD</h4><div class="desc">0.6551</div>` pairs. Its
dedicated exchange-rates page only explains the peg and publishes no figures; no history was
found in the public sitemaps (Round 8 triage). **So this series starts on the first day of
collection. There is no backfill, and none may be invented.**

Quote orientation: RBF publishes *foreign currency per 1 FJD* (USD 0.4306 means 1 FJD = 0.4306
USD; RBF's own page describes the basket peg and the FJD-USD rate set at 9:00am each business
day). This project's convention is *destination per 1 origin* (METHODOLOGY §2.4), so the
published figure is inverted: FJD per 1 AUD = 1 / 0.6551. Both figures are recorded in
status_detail. RBF publishes four decimal places, so the inverted rate carries about ±0.008%
rounding from the source; that is RBF's precision, not added error.

RBF labels the rates "indicative", "for indicative purposes only". They are the official
reference rate, not a dealing rate; that is what a benchmark is for (METHODOLOGY §2.3).

`provider_quote_timestamp` holds the rate's own published date at midnight UTC, the project's
date-only convention (as the NRBT historical backfill), so the benchmark lookup joins on the
date RBF says the rate applies to, not on the UTC time it was fetched.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from collect import benchmark_quality
from collect.archive import ARCHIVE_ROOT, fetch_and_archive

PROVIDER_ID = "rbf"
PROVIDER_NAME_RAW = "Reserve Bank of Fiji"
SOURCE_URL = "https://www.rbf.gov.fj/"
CONNECTOR_ID = "benchmarks.rbf"
CONNECTOR_VERSION = "0.2.0"  # 0.2.0 (Round 12): benchmark quality flag
METHODOLOGY_VERSION = "0.14"

# Origin currencies this project needs an FJD benchmark for. Extend deliberately.
ORIGIN_CURRENCIES = {"AUD": "AUS", "NZD": "NZL"}

BLOCK_RE = re.compile(r"<strong>\s*Exchange Rates\s*</strong>", re.I)
DATE_RE = re.compile(r">\s*(\d{1,2} (?:January|February|March|April|May|June|July|August|"
                     r"September|October|November|December) \d{4})\s*<")
PAIR_RE = re.compile(r"<h4>\s*([A-Z]{3,4})\s*</h4>\s*<div class=\"desc\">\s*([\d.]+)\s*</div>")
BLOCK_WINDOW = 8000  # characters after the heading searched for the date and rates


class ParseError(Exception):
    pass


def parse_rates(html_text: str) -> tuple[str, dict[str, float]]:
    """(published_date_text, {currency: foreign units per 1 FJD}) from the homepage block."""
    m = BLOCK_RE.search(html_text)
    if not m:
        raise ParseError("'Exchange Rates' block not found on the RBF homepage")
    window = html_text[m.end(): m.end() + BLOCK_WINDOW]
    d = DATE_RE.search(window)
    if not d:
        raise ParseError("no date found in the 'Exchange Rates' block")
    rates = {cur: float(val) for cur, val in PAIR_RE.findall(window)}
    if not rates:
        raise ParseError("no currency/rate pairs found in the 'Exchange Rates' block")
    return d.group(1), rates


def _date_iso(date_text: str) -> str:
    return datetime.strptime(date_text, "%d %B %Y").replace(tzinfo=timezone.utc).isoformat()


def _row(origin_currency: str, collected_at: datetime, collection_run_id: str) -> dict:
    return {
        "observation_id": str(uuid.uuid4()),
        "collection_run_id": collection_run_id,
        "supersedes": None,
        "correction_reason": None,
        "collected_at": collected_at.isoformat(),
        "provider_quote_timestamp": None,
        "source_last_updated": None,
        "quote_validity_text": None,
        "collection_method": "published_tariff",
        "source_system": "collector",
        "source_url": SOURCE_URL,
        "connector_id": CONNECTOR_ID,
        "connector_version": CONNECTOR_VERSION,
        "methodology_version": METHODOLOGY_VERSION,
        "origin_country_iso3": ORIGIN_CURRENCIES.get(origin_currency, "AUS"),
        "origin_currency": origin_currency,
        "destination_country_iso3": "FJI",
        "destination_currency": "FJD",
        "amount_sent": 1.0,
        "amount_sent_includes_fee": None,
        "provider_id": PROVIDER_ID,
        "provider_name_raw": PROVIDER_NAME_RAW,
        "provider_name_canonical": PROVIDER_NAME_RAW,
        "provider_type": "other",
        "option_id": None,
        "option_name_raw": None,
        "funding_method": None,
        "delivery_method": None,
        "fee": None,
        "fee_currency": None,
        "fee_is_promotional": None,
        "rate_is_promotional": None,
        "promotion_detail": None,
        "benchmark_fx_rate": None,
        "benchmark_source": None,
        "benchmark_observation_id": None,
        "speed_text": None,
        "speed_hours_min": None,
        "speed_hours_max": None,
        "notes": None,
    }


def build_observations(
    *, date_text: str, rates: dict[str, float], sha256: str, archive_path: Path,
    collected_at: datetime, collection_run_id: str,
) -> list[dict]:
    """Pure: one benchmark row per ORIGIN_CURRENCIES entry. A missing currency raises."""
    out = []
    for cur in ORIGIN_CURRENCIES:
        if cur not in rates:
            raise ParseError(f"{cur} not found in the RBF rate block")
        published = rates[cur]
        fjd_per_origin = 1 / published
        row = _row(cur, collected_at, collection_run_id)
        row.update({
            "provider_quote_timestamp": _date_iso(date_text),
            "amount_received": fjd_per_origin,
            "provider_fx_rate": fjd_per_origin,
            "availability_status": "observed",
            "status_detail": (
                f"RBF homepage 'Exchange Rates' for {date_text}: {cur} {published} per 1 FJD. "
                f"Stored inverted as FJD per 1 {cur} ({fjd_per_origin:.6f}), per METHODOLOGY §2.4. "
                f"RBF labels these rates indicative. A benchmark rate, not a transfer quote: fee "
                f"is not applicable and is null, not zero. provider_quote_timestamp is the rate's "
                f"own published date (midnight UTC, date-only convention)."
            ),
            "raw_payload_sha256": sha256,
            "raw_payload_path": str(archive_path.relative_to(ARCHIVE_ROOT.parent)),
        })
        out.append(row)
    return out


def error_observation(
    *, reason: str, sha256: str | None, archive_path: Path | None, collected_at: datetime,
    collection_run_id: str, availability_status: str = "error", origin_currency: str = "AUD",
) -> dict:
    row = _row(origin_currency, collected_at, collection_run_id)
    row.update({
        "amount_received": None,
        "provider_fx_rate": None,
        "availability_status": availability_status,
        "status_detail": reason,
        "raw_payload_sha256": sha256 or "0" * 64,
        "raw_payload_path": str(archive_path.relative_to(ARCHIVE_ROOT.parent)) if archive_path else None,
    })
    return row


def run(collection_run_id: str) -> list[dict]:
    result = fetch_and_archive(PROVIDER_ID, SOURCE_URL, expected=("Exchange Rates",))
    common = dict(sha256=result.sha256, archive_path=result.archive_path,
                  collected_at=result.fetched_at, collection_run_id=collection_run_id)
    if result.connection_error is not None:
        return [error_observation(reason=f"connection failed fetching {SOURCE_URL}: {result.connection_error}", **common)]
    if result.challenge is not None:
        return [error_observation(reason=f"challenge page detected ({result.challenge!r}) fetching {SOURCE_URL}",
                                  availability_status="blocked", **common)]
    if result.status_code != 200:
        return [error_observation(reason=f"HTTP {result.status_code} fetching {SOURCE_URL}", **common)]
    try:
        date_text, rates = parse_rates(result.body_text)
        rows = build_observations(date_text=date_text, rates=rates, **common)
    except ParseError as exc:
        return [error_observation(reason=f"parse error: {exc}", **common)]
    return benchmark_quality.annotate(
        rows, current_rates=rates, today=datetime.strptime(date_text, "%d %B %Y").date(),
        rates_from_body=lambda body: parse_rates(body)[1], bank="RBF")
