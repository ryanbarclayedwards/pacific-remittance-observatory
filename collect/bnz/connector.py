"""BNZ (Bank of New Zealand) -- NZD -> TOP, Tier 1 published_tariff (Round 8).

A **reconstructed** quote, never a live one (CLAUDE.md §3, §6.10): amount_received is
amount_sent × BNZ's published TT sell rate, and the fee comes from BNZ's published fee schedule.
No calculator, no account, no script: both pages are plain server-rendered HTML.

Round 2 found no rate table in BNZ's raw HTML. Round 8's triage (reports/08-expansion.md §3.1)
found the page now server-renders the whole table in the `data-parameters` JSON of its
`ForeignExchangeRatesTable` component, with an effective time. Sites change both ways.

Two pages, two archived artefacts, one row:
- rates: SOURCE_URL -> raw_payload_sha256 / raw_payload_path
- fee:   FEES_URL   -> fee_raw_payload_sha256 / fee_raw_payload_path (schema v0.5)

The rate used is **TT sell** ("ttsell"): the rate at which BNZ sells foreign currency by
telegraphic transfer, i.e. what a customer sending TOP abroad gets. The page states its
orientation ("All rates listed are foreign units to one NZ Dollar (NZ$1)"); if that statement
disappears the connector stops rather than guess which way round the numbers are.

The fee is BNZ's "Self-service online: sending a foreign currency" line, "No charge" when
checked. A zero fee is not a low cost (CLAUDE.md §6.3): the whole price is in the rate's
margin, which cost_pct against the NRBT benchmark captures. BNZ states it covers overseas
correspondent bank fees for personal customers sending a foreign currency online; fees the
receiving bank in Tonga may charge are not stated anywhere and are not included.

The fee schedule states no date of its own, so fee_schedule_date is null (never the fetch
date). If a date ever appears in the stated form, it is recorded.

Amounts: a reconstructed tariff quote can be computed for any amount, so a fixed set is used:
NZ$200 (the 2023 audit's amount), NZ$500 and NZ$1,000 (both also in OrbitRemit's NZD->TOP
table, for a like-for-like comparison).
"""
from __future__ import annotations

import html
import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from collect.archive import ARCHIVE_ROOT, fetch_and_archive

PROVIDER_ID = "bnz"
PROVIDER_NAME_RAW = "BNZ"
SOURCE_URL = "https://www.bnz.co.nz/personal-banking/international/exchange-rates"
FEES_URL = "https://www.bnz.co.nz/support/rates-and-fees/essentials/service-fees"
CONNECTOR_ID = "bnz"
CONNECTOR_VERSION = "0.1.0"
METHODOLOGY_VERSION = "0.9"

DESTINATION_CURRENCY = "TOP"
DESTINATION_COUNTRY_ISO3 = "TON"
AMOUNTS_NZD = (200.0, 500.0, 1000.0)
OPTION_NAME = "Self-service online: sending a foreign currency"

COMPONENT_RE = re.compile(r'data-component="ForeignExchangeRatesTable"\s+data-parameters="([^"]*)"')
ORIENTATION_TEXT = "All rates listed are foreign units to one NZ Dollar"
EFFECTIVE_RE = re.compile(
    r"(\d{1,2}):(\d{2})\s*(AM|PM)?\s*\(New Zealand local time\),\s*(\d{1,2} [A-Za-z]+ \d{4})"
)
FEE_LINE_RE = re.compile(re.escape(OPTION_NAME) + r"\s+(No charge|\$\s?([\d,]+(?:\.\d+)?) per payment)")
# Only an explicit date statement next to the fee schedule counts; none existed when built.
FEE_DATE_RE = re.compile(r"(?:[Ee]ffective(?: from)?|[Ll]ast updated)[:\s]+(\d{1,2} [A-Za-z]+ \d{4})")
NZ = ZoneInfo("Pacific/Auckland")


class ParseError(Exception):
    pass


def _text(html_text: str) -> str:
    no_scripts = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_text, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", no_scripts)))


def parse_effective(effective_text: str | None) -> str | None:
    """'20:27PM (New Zealand local time), 10 December 2026' -> ISO with NZ offset.

    BNZ writes a 24-hour time with a redundant AM/PM ("20:27PM"). An hour of 13 or more is
    read as 24-hour; an hour of 12 or less follows the AM/PM suffix. None if unparseable."""
    if not effective_text:
        return None
    m = EFFECTIVE_RE.search(effective_text)
    if not m:
        return None
    hour, minute, ampm, day = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
    if hour <= 12 and ampm == "PM" and hour != 12:
        hour += 12
    elif hour == 12 and ampm == "AM":
        hour = 0
    try:
        d = datetime.strptime(day, "%d %B %Y")
    except ValueError:
        return None
    return d.replace(hour=hour, minute=minute, tzinfo=NZ).isoformat()


def parse_rates(html_text: str) -> tuple[dict[str, dict], str | None]:
    """({currency: row}, effectiveDate text) from the ForeignExchangeRatesTable component."""
    if ORIENTATION_TEXT not in _text(html_text):
        raise ParseError("orientation statement not found; refusing to guess the quote direction")
    m = COMPONENT_RE.search(html_text)
    if not m:
        raise ParseError("ForeignExchangeRatesTable component not found")
    try:
        data = json.loads(html.unescape(m.group(1)))
    except json.JSONDecodeError as exc:
        raise ParseError(f"component data-parameters is not JSON: {exc}")
    rows = {}
    for r in data.get("rates") or []:
        if isinstance(r, dict) and r.get("currency"):
            rows[r["currency"]] = r
    if not rows:
        raise ParseError("no rates in the component data")
    return rows, data.get("effectiveDate")


def parse_fee(html_text: str) -> tuple[float | None, str | None, str | None]:
    """(fee_nzd, matched_text, fee_schedule_date_iso). fee None if the line is not found."""
    t = _text(html_text)
    m = FEE_LINE_RE.search(t)
    if not m:
        return None, None, None
    fee = 0.0 if m.group(1) == "No charge" else float(m.group(2).replace(",", ""))
    dm = FEE_DATE_RE.search(t)
    fee_date = None
    if dm:
        try:
            fee_date = datetime.strptime(dm.group(1), "%d %B %Y").replace(tzinfo=NZ).isoformat()
        except ValueError:
            fee_date = None
    return fee, m.group(0), fee_date


def _rel(path: Path | None) -> str | None:
    return str(path.relative_to(ARCHIVE_ROOT.parent)) if path else None


def _row(collected_at: datetime, collection_run_id: str) -> dict:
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
        "origin_country_iso3": "NZL",
        "origin_currency": "NZD",
        "destination_country_iso3": DESTINATION_COUNTRY_ISO3,
        "destination_currency": DESTINATION_CURRENCY,
        "amount_sent_includes_fee": None,
        "provider_id": PROVIDER_ID,
        "provider_name_raw": PROVIDER_NAME_RAW,
        "provider_name_canonical": PROVIDER_NAME_RAW,
        "provider_type": "bank",
        "option_id": None,
        "option_name_raw": OPTION_NAME,
        "funding_method": "Online",
        "delivery_method": "Account",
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
        "fee_schedule_date": None,
        "fee_source_url": None,
        "fee_raw_payload_sha256": None,
        "fee_raw_payload_path": None,
    }


def build_observations(
    *, rates: dict[str, dict], effective_text: str | None,
    fee: float | None, fee_text: str | None, fee_schedule_date: str | None, fee_problem: str | None,
    sha256: str, archive_path: Path, fee_sha256: str | None, fee_archive_path: Path | None,
    collected_at: datetime, collection_run_id: str,
) -> list[dict]:
    """Pure: archived-parse-results -> one reconstructed observation per AMOUNTS_NZD amount."""
    row = rates.get(DESTINATION_CURRENCY)
    if row is None:
        raise ParseError(f"{DESTINATION_CURRENCY} not in the rate table")
    try:
        ttsell = float(row.get("ttsell") or "")
    except ValueError:
        raise ParseError(f"{DESTINATION_CURRENCY} ttsell is not a number: {row.get('ttsell')!r}")
    if ttsell <= 0:
        raise ParseError(f"{DESTINATION_CURRENCY} ttsell is not positive: {ttsell}")
    effective_iso = parse_effective(effective_text)

    if fee is not None:
        fee_note = (f"Fee from BNZ's fee schedule: \"{fee_text}\" (NZ$ {fee:g}). BNZ states it covers "
                    f"overseas correspondent bank fees for personal customers sending a foreign currency "
                    f"online; any receiving-bank fee in Tonga is not stated and not included. The fee "
                    f"schedule states no date" if fee_schedule_date is None else
                    f"Fee from BNZ's fee schedule: \"{fee_text}\" (NZ$ {fee:g}), schedule dated {fee_schedule_date}")
    else:
        fee_note = f"fee is null: {fee_problem or 'fee line not found'}; not assumed zero"

    out = []
    for amount in AMOUNTS_NZD:
        r = _row(collected_at, collection_run_id)
        r.update({
            "source_last_updated": effective_iso,
            "amount_sent": amount,
            "amount_received": amount * ttsell,
            "provider_fx_rate": ttsell,
            "fee": fee,
            "fee_currency": "NZD" if fee is not None else None,
            "fee_schedule_date": fee_schedule_date,
            "fee_source_url": FEES_URL if fee_sha256 else None,
            "fee_raw_payload_sha256": fee_sha256,
            "fee_raw_payload_path": _rel(fee_archive_path),
            "availability_status": "observed",
            "status_detail": (
                f"RECONSTRUCTED from BNZ's published tariff, not a live quote: {amount:g} NZD x TT sell "
                f"{ttsell} TOP per NZ$1 = {amount * ttsell:.4f} TOP (BNZ's actual payment may be rounded "
                f"to the cent). Rates effective \"{effective_text}\". {fee_note}."
            ),
            "raw_payload_sha256": sha256,
            "raw_payload_path": _rel(archive_path),
        })
        out.append(r)
    return out


def error_observation(
    *, reason: str, sha256: str | None, archive_path: Path | None, collected_at: datetime,
    collection_run_id: str, availability_status: str = "error",
) -> dict:
    r = _row(collected_at, collection_run_id)
    r.update({
        "amount_sent": AMOUNTS_NZD[0],
        "amount_received": None,
        "provider_fx_rate": None,
        "fee": None,
        "fee_currency": None,
        "availability_status": availability_status,
        "status_detail": reason,
        "raw_payload_sha256": sha256 or "0" * 64,
        "raw_payload_path": _rel(archive_path),
    })
    return r


def run(collection_run_id: str) -> list[dict]:
    rates_res = fetch_and_archive(PROVIDER_ID, SOURCE_URL, expected=("ForeignExchangeRatesTable",))
    common = dict(sha256=rates_res.sha256, archive_path=rates_res.archive_path,
                  collected_at=rates_res.fetched_at, collection_run_id=collection_run_id)
    if rates_res.connection_error is not None:
        return [error_observation(reason=f"connection failed fetching {SOURCE_URL}: {rates_res.connection_error}", **common)]
    if rates_res.challenge is not None:
        return [error_observation(reason=f"challenge page detected ({rates_res.challenge!r}) fetching {SOURCE_URL}",
                                  availability_status="blocked", **common)]
    if rates_res.status_code != 200:
        return [error_observation(reason=f"HTTP {rates_res.status_code} fetching {SOURCE_URL}", **common)]
    try:
        rates, effective_text = parse_rates(rates_res.body_text)
    except ParseError as exc:
        return [error_observation(reason=f"parse error (rates): {exc}", **common)]

    # The fee page failing does not invalidate the rate: rows are still written, with fee null
    # and the reason stated, so cost_pct is uncomputed (fee_unknown) rather than guessed.
    fee_res = fetch_and_archive(PROVIDER_ID, FEES_URL, expected=("Send international payments",))
    fee = fee_text = fee_date = fee_problem = None
    if fee_res.connection_error is not None:
        fee_problem = f"connection failed fetching {FEES_URL}: {fee_res.connection_error}"
    elif fee_res.challenge is not None:
        fee_problem = f"challenge page detected ({fee_res.challenge!r}) fetching {FEES_URL}"
    elif fee_res.status_code != 200:
        fee_problem = f"HTTP {fee_res.status_code} fetching {FEES_URL}"
    else:
        fee, fee_text, fee_date = parse_fee(fee_res.body_text)
        if fee is None:
            fee_problem = f"the line '{OPTION_NAME}' was not found on {FEES_URL}"
    try:
        return build_observations(
            rates=rates, effective_text=effective_text, fee=fee, fee_text=fee_text,
            fee_schedule_date=fee_date, fee_problem=fee_problem,
            fee_sha256=fee_res.sha256, fee_archive_path=fee_res.archive_path, **common,
        )
    except ParseError as exc:
        return [error_observation(reason=f"parse error: {exc}", **common)]
