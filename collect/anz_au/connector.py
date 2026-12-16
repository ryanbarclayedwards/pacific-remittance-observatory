"""ANZ (Australia) -- AUD -> FJD, AUD -> TOP (Round 10) and AUD -> WST (Round 11), Tier 1 client_api.

A **reconstructed** quote, never a live one (CLAUDE.md section 3, section 6 item 10). It is
built the way ANZ's own public converter builds its estimate, from two public files the
converter's script loads (reports/08-expansion.md section 3.1; CLAIMS I12):

- rates: RATES_URL, an unauthenticated JSONP feed, `getFxRates({...})`. No key, token or
  session; robots.txt has no rule against it. This is `client_api`: the page's own data feed,
  called directly (CLAUDE.md section 1.5), with its own brittleness profile.
- fees: FEES_URL, the converter's config `fx.js` (plain JSON): `transferFeeTable` and
  `correspondentFeeTable`.

What ANZ's converter does (its main.js, archived in scratch/round-08/triage/anzau/), and this
connector mirrors:
- converted = amount_AUD x rates[currency].ttsel. `ttsel` is labelled "Transfer money overseas"
  in fx.js, and the multiplication fixes the orientation: foreign units per A$1.
- ANZ transfer fee, in AUD, added to the amount payable (total payable = amount + fee): from
  transferFeeTable, Internet Banking, Pacific country, sent in foreign currency, under A$10k.
- estimated received = converted - estimated correspondent fee for (destination, currency).
When built, both fees were 0 for FJD to Fiji and TOP to Tonga (and, Round 11, WST to Samoa), so amount_received is simply
amount x ttsel. If either becomes non-zero, it is applied exactly as ANZ's converter applies it,
and stated in status_detail.

The option collected is **Internet Banking, sent in the foreign currency**. The other option, sent
in AUD (A$7 to Pacific countries when built), has no published rate -- the receiving bank
converts -- so it cannot be reconstructed and is not collected. The two are never averaged
(CLAUDE.md section 6 item 2).

**The fee table is undated.** fx.js carries `"effectiveDate": "2016/12/19 ..."`, which is a field
in the file, not a date for the fee schedule, so fee_schedule_date is null (maintainer
condition, PROVIDERS.md). A zero fee is not a low cost (section 6 item 3): the margin is in the
rate, which cost_pct captures. amount_sent_includes_fee stays null (METHODOLOGY section 2.2).

Amounts A$200, A$500, A$1,000: BNZ's convention, and 1,000 matches Wise's fixed amount.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from collect.archive import ARCHIVE_ROOT, fetch_and_archive

PROVIDER_ID = "anz-australia"           # the 2023 audit's id for ANZ (Australia)
PROVIDER_NAME_RAW = "ANZ"
PROVIDER_NAME_CANONICAL = "ANZ (Australia)"
SOURCE_URL = "https://www.anz.com/productdata/fxrates/fxrates.asp"
FEES_URL = "https://www.anz.com.au/content/dam/anzcomau/configs/tools/fx.js"
CONNECTOR_ID = "anz_au"
CONNECTOR_VERSION = "0.2.0"  # 0.2.0 (Round 11): adds AUD -> WST
METHODOLOGY_VERSION = "0.13"
ARCHIVE_SLUG = PROVIDER_ID  # archive/anz-australia/, like every other provider

AMOUNTS_AUD = (200.0, 500.0, 1000.0)
# destination currency -> (ISO3, fx.js country name)
# WST added in Round 11, after the Central Bank of Samoa benchmark was observed from GitHub Actions
# (run 49564323457): no WST row is collected without a benchmark (maintainer rule).
CORRIDORS = {"FJD": ("FJI", "fiji"), "TOP": ("TON", "tonga"), "WST": ("WSM", "samoa")}
OPTION_NAME = "ANZ Internet Banking, sent in foreign currency"
THRESHOLD_AUD = 10000.0

JSONP_RE = re.compile(r"^\s*getFxRates\((.*)\)\s*;?\s*$", re.S)


class ParseError(Exception):
    pass


def parse_rates(text: str) -> tuple[dict[str, dict], str | None]:
    m = JSONP_RE.match(text)
    if not m:
        raise ParseError("response is not a getFxRates(...) JSONP payload")
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError as exc:
        raise ParseError(f"JSONP body is not JSON: {exc}")
    rates = data.get("rates")
    if not isinstance(rates, dict) or not rates:
        raise ParseError("no rates in the feed")
    return rates, data.get("effectiveDate")


def parse_effective(text: str | None) -> str | None:
    """'2026/12/10 19:30:15 UTC' -> ISO 8601 UTC. None if absent or unparseable."""
    if not text:
        return None
    try:
        return datetime.strptime(text, "%Y/%m/%d %H:%M:%S UTC").replace(tzinfo=timezone.utc).isoformat()
    except ValueError:
        return None


def parse_fees(text: str, country: str, currency: str) -> tuple[float, float, str]:
    """(ANZ transfer fee in AUD, estimated correspondent fee in `currency`, description) for
    Internet Banking, sent in foreign currency, under A$10k. Raises ParseError if not found."""
    try:
        cfg = json.loads(text)
        t = cfg["transferFeeTable"]
        if country not in t["pacificCountryList"]:
            raise ParseError(f"{country} is not in fx.js pacificCountryList")
        transfer = float(t["amountLessThan10K"]["internetBanking"]["pacificCountries"]["sentInForeignCurrency"])
        corr = [e for e in cfg["correspondentFeeTable"]["correspondentFee"]
                if str(e.get("destinationCountry", "")).lower() == country
                and str(e.get("paymentCurrency", "")).upper() == currency]
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise ParseError(f"fee table not found in fx.js: {exc!r}")
    if len(corr) != 1:
        raise ParseError(f"expected one correspondent-fee entry for {country}/{currency}, found {len(corr)}")
    correspondent = float(corr[0]["estimatedCorrespondentFee"])
    desc = (f"fx.js transferFeeTable, under A$10k, Internet Banking, Pacific countries, sent in foreign "
            f"currency: {transfer:g}; correspondentFeeTable {country}/{currency}: {correspondent:g}")
    return transfer, correspondent, desc


def fee_file_effective(text: str) -> str | None:
    try:
        return json.loads(text).get("effectiveDate")
    except (json.JSONDecodeError, AttributeError):
        return None


def _rel(path: Path | None) -> str | None:
    return str(path.relative_to(ARCHIVE_ROOT.parent)) if path else None


def _row(currency: str, collected_at: datetime, collection_run_id: str) -> dict:
    iso3, _ = CORRIDORS[currency]
    return {
        "observation_id": str(uuid.uuid4()),
        "collection_run_id": collection_run_id,
        "supersedes": None,
        "correction_reason": None,
        "collected_at": collected_at.isoformat(),
        "provider_quote_timestamp": None,
        "source_last_updated": None,
        "quote_validity_text": None,
        "collection_method": "client_api",
        "source_system": "collector",
        "source_url": SOURCE_URL,
        "connector_id": CONNECTOR_ID,
        "connector_version": CONNECTOR_VERSION,
        "methodology_version": METHODOLOGY_VERSION,
        "origin_country_iso3": "AUS",
        "origin_currency": "AUD",
        "destination_country_iso3": iso3,
        "destination_currency": currency,
        "amount_sent": AMOUNTS_AUD[0],
        "amount_sent_includes_fee": None,
        "provider_id": PROVIDER_ID,
        "provider_name_raw": PROVIDER_NAME_RAW,
        "provider_name_canonical": PROVIDER_NAME_CANONICAL,
        "provider_type": "bank",
        "option_id": None,
        "option_name_raw": OPTION_NAME,
        "funding_method": "Online",
        "delivery_method": "Account",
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
        "fee_schedule_date": None,
        "fee_source_url": None,
        "fee_raw_payload_sha256": None,
        "fee_raw_payload_path": None,
    }


def build_observations(
    *, currency: str, rates: dict[str, dict], effective_text: str | None,
    fees: tuple[float, float, str] | None, fee_problem: str | None, fee_file_date: str | None,
    sha256: str, archive_path: Path, fee_sha256: str | None, fee_archive_path: Path | None,
    collected_at: datetime, collection_run_id: str,
) -> list[dict]:
    """Pure: archived parse results -> one reconstructed observation per AMOUNTS_AUD amount."""
    entry = rates.get(currency)
    if not isinstance(entry, dict):
        raise ParseError(f"{currency} not in the rate feed")
    try:
        ttsel = float(entry.get("ttsel"))
    except (TypeError, ValueError):
        raise ParseError(f"{currency} ttsel is not a number: {entry.get('ttsel')!r}")
    if ttsel <= 0:  # the feed writes -1 for "not offered"
        raise ParseError(f"{currency} ttsel is not offered or not positive: {ttsel}")
    effective_iso = parse_effective(effective_text)
    file_note = (f" fx.js's own 'effectiveDate' field reads \"{fee_file_date}\"; it is not taken as the "
                 f"fee schedule's date, so fee_schedule_date is null." if fee_file_date else
                 " The fee table states no date; fee_schedule_date is null.")

    out = []
    for amount in AMOUNTS_AUD:
        r = _row(currency, collected_at, collection_run_id)
        converted = amount * ttsel
        if fees is not None:
            transfer, correspondent, desc = fees
            received = converted - correspondent
            fee_note = (f"ANZ transfer fee A$ {transfer:g}, added to the amount payable as ANZ's converter "
                        f"does; estimated correspondent fee {correspondent:g} {currency}, deducted from the "
                        f"amount received as ANZ's converter does ({desc}).{file_note} Any fee charged by "
                        f"the receiving bank is not stated and not included")
            r.update({"fee": transfer, "fee_currency": "AUD", "fee_source_url": FEES_URL,
                      "fee_raw_payload_sha256": fee_sha256, "fee_raw_payload_path": _rel(fee_archive_path)})
        else:
            received = converted
            fee_note = f"fee is null: {fee_problem or 'fee table not found'}; not assumed zero"
            if fee_sha256:
                r.update({"fee_source_url": FEES_URL, "fee_raw_payload_sha256": fee_sha256,
                          "fee_raw_payload_path": _rel(fee_archive_path)})
        r.update({
            "source_last_updated": effective_iso,
            "amount_sent": amount,
            "amount_received": received,
            "provider_fx_rate": ttsel,
            "availability_status": "observed",
            "status_detail": (
                f"RECONSTRUCTED from ANZ's public rate feed and fee config, not a live quote: {amount:g} AUD "
                f"x TT sell ('Transfer money overseas') {ttsel} {currency} per A$1 = {converted:.4f} "
                f"{currency}. Rates effective \"{effective_text}\". {fee_note}."
            ),
            "raw_payload_sha256": sha256,
            "raw_payload_path": _rel(archive_path),
        })
        out.append(r)
    return out


def error_observation(*, currency: str, reason: str, sha256: str | None, archive_path: Path | None,
                      collected_at: datetime, collection_run_id: str,
                      availability_status: str = "error") -> dict:
    r = _row(currency, collected_at, collection_run_id)
    r.update({
        "availability_status": availability_status,
        "status_detail": reason,
        "raw_payload_sha256": sha256 or "0" * 64,
        "raw_payload_path": _rel(archive_path),
    })
    return r


def run(collection_run_id: str) -> list[dict]:
    res = fetch_and_archive(ARCHIVE_SLUG, SOURCE_URL, expected=("getFxRates",))
    common = dict(sha256=res.sha256, archive_path=res.archive_path,
                  collected_at=res.fetched_at, collection_run_id=collection_run_id)
    if res.connection_error is not None:
        return [error_observation(currency=c, reason=f"connection failed fetching {SOURCE_URL}: {res.connection_error}", **common) for c in CORRIDORS]
    if res.challenge is not None:
        return [error_observation(currency=c, reason=f"challenge page detected ({res.challenge!r}) fetching {SOURCE_URL}",
                                  availability_status="blocked", **common) for c in CORRIDORS]
    if res.status_code != 200:
        return [error_observation(currency=c, reason=f"HTTP {res.status_code} fetching {SOURCE_URL}", **common) for c in CORRIDORS]
    try:
        rates, effective_text = parse_rates(res.body_text)
    except ParseError as exc:
        return [error_observation(currency=c, reason=f"parse error (rates): {exc}", **common) for c in CORRIDORS]

    # A fee-config failure does not invalidate the rate: rows are still written, fee null with the
    # reason, so cost_pct is uncomputed (fee_unknown) rather than guessed.
    fee_res = fetch_and_archive(ARCHIVE_SLUG, FEES_URL, expected=("transferFeeTable",))
    fee_problem = None
    if fee_res.connection_error is not None:
        fee_problem = f"connection failed fetching {FEES_URL}: {fee_res.connection_error}"
    elif fee_res.challenge is not None:
        fee_problem = f"challenge page detected ({fee_res.challenge!r}) fetching {FEES_URL}"
    elif fee_res.status_code != 200:
        fee_problem = f"HTTP {fee_res.status_code} fetching {FEES_URL}"
    fee_text = fee_res.body_text if fee_problem is None else ""

    out = []
    for currency, (_, country) in CORRIDORS.items():
        fees, problem = None, fee_problem
        if problem is None:
            try:
                fees = parse_fees(fee_text, country, currency)
            except ParseError as exc:
                problem = f"parse error (fees): {exc}"
        try:
            out += build_observations(
                currency=currency, rates=rates, effective_text=effective_text, fees=fees,
                fee_problem=problem, fee_file_date=fee_file_effective(fee_text) if fees else None,
                fee_sha256=fee_res.sha256, fee_archive_path=fee_res.archive_path, **common)
        except ParseError as exc:
            out.append(error_observation(currency=currency, reason=f"parse error: {exc}", **common))
    return out
