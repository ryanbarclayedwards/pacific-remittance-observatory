"""IMEX Money Transfer -- NZD -> TOP and NZD -> WST, Tier 1 client_api (Round 14, Phase C).

A **reconstructed** quote, never a live one (CLAUDE.md section 3, section 6 item 10). It is built
exactly as IMEX's own homepage widget builds its figure, from two public JSON files the widget's
script loads (scratch/round-14/browser-triage.md; plan scratch/round-14/plan-imex.md; CLAIMS I16):

- rates: SOURCE_URL, `{"data": [{"code": "TOP", "exchange_rate": 1.29, "min_transfer": ...,
  "max_transfer": ...}, ...]}`. `exchange_rate` is destination units per NZ$1: the widget showed
  100 NZD -> 129 TOP on 2026-12-22.
- fee: CONFIG_URL, `{"SENDING_FEE": 7}`, in NZD. The widget shows it **added on top** of the amount
  sent ("OUR FEE 7 NZD, TOTAL YOU PAY 107 NZD" for 100), so amount_sent_includes_fee is False:
  stated by the source, not inferred (METHODOLOGY section 2.2). METHODOLOGY v0.16 counts that fee
  in cost_pct.

No key, token, cookie or session: both URLs answered one plain, honestly identified request on
2026-12-23, and robots.txt on api.imexpacificmoney.com is `User-agent: * / Disallow:`
(scratch/round-14/direct/). Option collected: online transfer, debit card ("restricted to debit
cards only", IMEX T&Cs), collected in cash at an agent (the T&Cs' payout). No other option has a
published price.

Amounts NZ$200, 500, 1,000 (maintainer decision 2026-12-23). The live `max_transfer` limits are
applied; an amount above them is `no_service`, never a quote. IMEX's T&Cs separately cap a
transfer at "WST 1500 or TOP 1200" -- in conflict with the live NZ$2,900 limit -- and that is
stated on every NZ$1,000 row (CLAIMS I16). Neither file states a date, so fee_schedule_date is
null. The rate is published to two decimals, which makes the implied margin coarse.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from collect.archive import ARCHIVE_ROOT, fetch_and_archive

PROVIDER_ID = "imex"                    # the 2023 audit's id for IMEX
PROVIDER_NAME_RAW = "IMEX"
PROVIDER_NAME_CANONICAL = "IMEX Money Transfer"
SOURCE_URL = "https://api.imexpacificmoney.com/api/currency_rates"
CONFIG_URL = "https://api.imexpacificmoney.com/api/config"
WIDGET_URL = "https://imexpacificmoney.com/"
CONNECTOR_ID = "imex"
CONNECTOR_VERSION = "0.1.0"
METHODOLOGY_VERSION = "0.16"
ARCHIVE_SLUG = PROVIDER_ID

AMOUNTS_NZD = (200.0, 500.0, 1000.0)
CORRIDORS = {"TOP": "TON", "WST": "WSM"}  # both have a benchmark: NRBT and the Central Bank of Samoa
OPTION_NAME = "IMEX online transfer, debit card, cash collection"
TC_CAP = {"TOP": 1200.0, "WST": 1500.0}   # IMEX T&Cs, read 2026-12-22 (CLAIMS I16)


class ParseError(Exception):
    pass


def parse_rates(text: str) -> dict[str, dict]:
    """code -> {"rate": float, "max": float | None}. Raises ParseError on any shape problem."""
    try:
        data = json.loads(text)["data"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise ParseError(f"rates file is not the expected JSON: {exc!r}")
    out = {}
    for e in data if isinstance(data, list) else []:
        try:
            code = str(e["code"]).upper()
            rate = float(e["exchange_rate"])
        except (KeyError, TypeError, ValueError):
            continue
        try:
            mx = float(e.get("max_transfer"))
        except (TypeError, ValueError):
            mx = None
        out[code] = {"rate": rate, "max": mx}
    if not out:
        raise ParseError("no currencies in the rates file")
    return out


def parse_fee(text: str) -> float:
    try:
        fee = float(json.loads(text)["SENDING_FEE"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise ParseError(f"SENDING_FEE not found in the config: {exc!r}")
    if fee < 0:
        raise ParseError(f"SENDING_FEE is negative: {fee}")
    return fee


def _rel(path: Path | None) -> str | None:
    return str(path.relative_to(ARCHIVE_ROOT.parent)) if path else None


def _row(currency: str, collected_at: datetime, collection_run_id: str) -> dict:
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
        "origin_country_iso3": "NZL",
        "origin_currency": "NZD",
        "destination_country_iso3": CORRIDORS[currency],
        "destination_currency": currency,
        "amount_sent": AMOUNTS_NZD[0],
        "amount_sent_includes_fee": None,
        "provider_id": PROVIDER_ID,
        "provider_name_raw": PROVIDER_NAME_RAW,
        "provider_name_canonical": PROVIDER_NAME_CANONICAL,
        "provider_type": "corridor_specialist",
        "option_id": None,
        "option_name_raw": OPTION_NAME,
        "funding_method": "Debit card",
        "delivery_method": "Cash",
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
    *, currency: str, rates: dict[str, dict], fee: float | None, fee_problem: str | None,
    sha256: str, archive_path: Path, fee_sha256: str | None, fee_archive_path: Path | None,
    collected_at: datetime, collection_run_id: str,
) -> list[dict]:
    """Pure: archived parse results -> one reconstructed observation per AMOUNTS_NZD amount."""
    entry = rates.get(currency)
    if entry is None:
        raise ParseError(f"{currency} not in the rates file")
    rate = entry["rate"]
    if rate <= 0:
        raise ParseError(f"{currency} exchange_rate is not positive: {rate}")
    nzd_max = (rates.get("NZD") or {}).get("max")
    dest_max = entry.get("max")

    out = []
    for amount in AMOUNTS_NZD:
        r = _row(currency, collected_at, collection_run_id)
        received = amount * rate
        common = {"amount_sent": amount, "raw_payload_sha256": sha256, "raw_payload_path": _rel(archive_path)}
        if fee_sha256:
            common.update({"fee_source_url": CONFIG_URL, "fee_raw_payload_sha256": fee_sha256,
                           "fee_raw_payload_path": _rel(fee_archive_path)})
        over = []
        if nzd_max is not None and amount > nzd_max:
            over.append(f"NZ$ {nzd_max:g}")
        if dest_max is not None and received > dest_max:
            over.append(f"{currency} {dest_max:g}")
        if over:
            r.update(common)
            r.update({"availability_status": "no_service",
                      "status_detail": (f"NZ$ {amount:g} is above IMEX's live max_transfer ({', '.join(over)}) "
                                        f"in its rates file; no quote is reconstructed.")})
            out.append(r)
            continue
        if fee is not None:
            r.update({"fee": fee, "fee_currency": "NZD", "amount_sent_includes_fee": False})
            fee_note = (f"Fee NZ$ {fee:g} (config SENDING_FEE), charged on top of the amount sent, as "
                        f"IMEX's homepage widget shows (\"OUR FEE ... TOTAL YOU PAY\"); the sender pays "
                        f"NZ$ {amount + fee:g}.")
        else:
            fee_note = f"Fee is null: {fee_problem or 'config not read'}; not assumed zero."
        cap_note = ""
        if amount == 1000.0:  # maintainer decision 2026-12-23: state the conflict on the NZ$1,000 rows
            cap_note = (f" IMEX's T&Cs cap a transfer at TOP {TC_CAP['TOP']:g} / WST {TC_CAP['WST']:g}; this "
                        f"amount gives {currency} {received:.2f}. That conflicts with the live widget limit"
                        f"{f' of NZ$ {nzd_max:g}' if nzd_max is not None else ''} in IMEX's rates file, which "
                        f"is the limit applied here (CLAIMS I16).")
        r.update(common)
        r.update({
            "amount_received": received,
            "provider_fx_rate": rate,
            "availability_status": "observed",
            "status_detail": (
                f"RECONSTRUCTED from IMEX's public rates and config files, not a live quote: NZ$ {amount:g} "
                f"x {rate:g} {currency} per NZ$1 = {received:.2f} {currency}. {fee_note} Neither file states "
                f"a date; fee_schedule_date is null. The rate is published to two decimals.{cap_note}"
            ),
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
    res = fetch_and_archive(ARCHIVE_SLUG, SOURCE_URL, expected=("exchange_rate",))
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
        rates = parse_rates(res.body_text)
    except ParseError as exc:
        return [error_observation(currency=c, reason=f"parse error (rates): {exc}", **common) for c in CORRIDORS]

    # A config failure does not invalidate the rate: rows are written with fee null and the
    # reason, so cost_pct is uncomputed (fee_unknown) rather than guessed.
    fee_res = fetch_and_archive(ARCHIVE_SLUG, CONFIG_URL, expected=("SENDING_FEE",))
    fee, fee_problem = None, None
    if fee_res.connection_error is not None:
        fee_problem = f"connection failed fetching {CONFIG_URL}: {fee_res.connection_error}"
    elif fee_res.challenge is not None:
        fee_problem = f"challenge page detected ({fee_res.challenge!r}) fetching {CONFIG_URL}"
    elif fee_res.status_code != 200:
        fee_problem = f"HTTP {fee_res.status_code} fetching {CONFIG_URL}"
    else:
        try:
            fee = parse_fee(fee_res.body_text)
        except ParseError as exc:
            fee_problem = f"parse error (fee): {exc}"

    out = []
    for currency in CORRIDORS:
        try:
            out += build_observations(currency=currency, rates=rates, fee=fee, fee_problem=fee_problem,
                                      fee_sha256=fee_res.sha256, fee_archive_path=fee_res.archive_path, **common)
        except ParseError as exc:
            out.append(error_observation(currency=currency, reason=f"parse error: {exc}", **common))
    return out
