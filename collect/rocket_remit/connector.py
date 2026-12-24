"""Rocket Remit -- AUD and NZD -> TOP, FJD, WST, Tier 1 client_api (Round 14, Phase C).

A **reconstructed** quote, never a live one (CLAUDE.md section 3, section 6 item 10). The
amount is computed exactly as Rocket Remit's own public rate calculator computes it, from the
corridor data the calculator loads (plan scratch/round-14/plan-rocket-remit.md; CLAIMS I17):

- `GET https://api.rocketremit.com/v3/remit/corridor/{AU|NZ}/{TO|FJ|WS}` returns
  `{"sendCurrency", "receiveCurrency", "sendLimit": {"min", "max"}, "fee", "fxRate",
  "discount": {"fee", "fxRate", "type": "FIRST_TIME"}}`. Amounts and the fee are in minor units
  (cents): the calculator's display pipe divides by 10^exponent.
- The calculator (main.js, verbatim excerpts in scratch/round-14/direct/
  rocket-remit-main-js-excerpts.txt) **deducts** the fee from the amount sent:
  `let o=(n-this.effectiveFee)*this.effectiveRate` gives the receive amount, and "Total to Pay"
  shows the send amount itself (`r.sendAmountCtrl.value`). So amount_sent_includes_fee is True,
  as the provider's own code states it, and amount_received = (amount - fee) x rate. Cost then
  counts the fee through the amount received (METHODOLOGY section 2.2).

Two rows per amount, by the maintainer's promotions rule (2026-12-22): the standard price
(top-level `fee`, `fxRate`) as the main observation, and the first-transfer price (`discount`)
as its own row with rate_is_promotional = True. An anonymous visitor's calculator shows only the
first-transfer price (`effectiveRate` prefers the discount); the provider's data labels both.

No key, token, cookie or session. All six corridors answered one plain, honestly identified
request on 2026-12-24. api.rocketremit.com has no robots.txt (404), www's is an empty Disallow.
Each response carries an anonymous `x-auth-token`; it is never read or sent, and the archive
stores only its name (collect/archive.py, maintainer decision 2026-12-24). The AU and NZ terms
(read in full on 2026-12-22 and 2026-12-24) hold no wording on automated access.

Amounts 200, 500, 1,000 in the sending currency. An amount outside `sendLimit` is `no_service`.
The response states no date, so source_last_updated and fee_schedule_date are null.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from collect.archive import ARCHIVE_ROOT, fetch_and_archive

PROVIDER_ID = "rocket-remit"
PROVIDER_NAME_RAW = "Rocket Remit"
PROVIDER_NAME_CANONICAL = "Rocket Remit"
API = "https://api.rocketremit.com/v3/remit/corridor"
SOURCE_URL = f"{API}/AU/TO"            # the first corridor; each row carries its own corridor URL
CODE_URL = "https://www.rocketremit.com/wp-content/themes/rocket-9.4.1/main.js"
CONNECTOR_ID = "rocket_remit"
CONNECTOR_VERSION = "0.1.0"
METHODOLOGY_VERSION = "0.16"
ARCHIVE_SLUG = PROVIDER_ID

AMOUNTS = (200.0, 500.0, 1000.0)
ORIGINS = {"AU": ("AUS", "AUD"), "NZ": ("NZL", "NZD")}
DESTINATIONS = {"TO": ("TON", "TOP"), "FJ": ("FJI", "FJD"), "WS": ("WSM", "WST")}
CORRIDORS = [(o, d) for o in ORIGINS for d in DESTINATIONS]
OPTION_STANDARD = "Rocket Remit transfer to a mobile wallet, standard price"
OPTION_FIRST = "Rocket Remit transfer to a mobile wallet, first-transfer price (FIRST_TIME)"


class ParseError(Exception):
    pass


def corridor_url(origin: str, dest: str) -> str:
    return f"{API}/{origin}/{dest}"


def parse_corridor(text: str, origin_currency: str, dest_currency: str) -> dict:
    """-> {"rate", "fee_minor" (None if absent), "min_minor", "max_minor", "discount" (dict|None)}."""
    try:
        d = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ParseError(f"corridor data is not JSON: {exc}")
    if not isinstance(d, dict):
        raise ParseError("corridor data is not a JSON object")
    if str(d.get("sendCurrency", "")).upper() != origin_currency or str(d.get("receiveCurrency", "")).upper() != dest_currency:
        raise ParseError(f"currency pair is {d.get('sendCurrency')!r}->{d.get('receiveCurrency')!r}, "
                         f"expected {origin_currency}->{dest_currency}")
    try:
        rate = float(d["fxRate"])
    except (KeyError, TypeError, ValueError):
        raise ParseError(f"fxRate missing or not a number: {d.get('fxRate')!r}")
    if rate <= 0:
        raise ParseError(f"fxRate is not positive: {rate}")

    def minor(v):
        try:
            f = float(v)
        except (TypeError, ValueError):
            return None
        return f if f >= 0 else None

    lim = d.get("sendLimit") if isinstance(d.get("sendLimit"), dict) else {}
    disc = d.get("discount") if isinstance(d.get("discount"), dict) else None
    discount = None
    if disc is not None:
        try:
            drate = float(disc["fxRate"])
        except (KeyError, TypeError, ValueError):
            drate = None
        if drate and drate > 0:
            # As the calculator's effectiveFee: the discount's fee when present, else the standard fee.
            dfee = minor(disc["fee"]) if "fee" in disc else minor(d.get("fee"))
            discount = {"rate": drate, "fee_minor": dfee, "type": str(disc.get("type") or "")}
    return {"rate": rate, "fee_minor": minor(d.get("fee")) if "fee" in d else None,
            "min_minor": minor(lim.get("min")), "max_minor": minor(lim.get("max")), "discount": discount}


def _rel(path: Path | None) -> str | None:
    return str(path.relative_to(ARCHIVE_ROOT.parent)) if path else None


def _row(origin: str, dest: str, collected_at: datetime, collection_run_id: str) -> dict:
    o_iso, o_cur = ORIGINS[origin]
    d_iso, d_cur = DESTINATIONS[dest]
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
        "source_url": corridor_url(origin, dest),
        "connector_id": CONNECTOR_ID,
        "connector_version": CONNECTOR_VERSION,
        "methodology_version": METHODOLOGY_VERSION,
        "origin_country_iso3": o_iso,
        "origin_currency": o_cur,
        "destination_country_iso3": d_iso,
        "destination_currency": d_cur,
        "amount_sent": AMOUNTS[0],
        "amount_sent_includes_fee": None,
        "provider_id": PROVIDER_ID,
        "provider_name_raw": PROVIDER_NAME_RAW,
        "provider_name_canonical": PROVIDER_NAME_CANONICAL,
        "provider_type": "corridor_specialist",
        "option_id": "standard",
        "option_name_raw": OPTION_STANDARD,
        "funding_method": None,
        "delivery_method": "Mobile",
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


def build_observations(*, origin: str, dest: str, parsed: dict, sha256: str, archive_path: Path,
                       collected_at: datetime, collection_run_id: str) -> list[dict]:
    """Pure: one archived corridor response -> standard rows, then first-transfer rows."""
    o_cur, d_cur = ORIGINS[origin][1], DESTINATIONS[dest][1]
    if parsed["fee_minor"] is None:
        raise ParseError("fee missing from the corridor data; the calculator deducts it from the amount "
                         "sent, so no amount received can be computed without it")
    prices = [("standard", OPTION_STANDARD, parsed["rate"], parsed["fee_minor"], False, False, None)]
    disc = parsed["discount"]
    if disc is not None and disc["fee_minor"] is not None:
        prices.append(("first-transfer", OPTION_FIRST, disc["rate"], disc["fee_minor"], True,
                       disc["fee_minor"] != parsed["fee_minor"],
                       f"{disc['type'] or 'discount'} price in Rocket Remit's corridor data: a new customer's "
                       f"first transfer. Standard price: fee {parsed['fee_minor'] / 100:g} {o_cur}, rate "
                       f"{parsed['rate']}."))
    out = []
    for option_id, option_name, rate, fee_minor, rate_promo, fee_promo, promo in prices:
        for amount in AMOUNTS:
            r = _row(origin, dest, collected_at, collection_run_id)
            r.update({"amount_sent": amount, "option_id": option_id, "option_name_raw": option_name,
                      "raw_payload_sha256": sha256, "raw_payload_path": _rel(archive_path)})
            minor = amount * 100
            lo, hi = parsed["min_minor"], parsed["max_minor"]
            if (lo is not None and minor < lo) or (hi is not None and minor > hi):
                r.update({"availability_status": "no_service",
                          "status_detail": f"{o_cur} {amount:g} is outside Rocket Remit's sendLimit "
                                           f"({(lo or 0) / 100:g}-{(hi or 0) / 100:g} {o_cur}); no quote is reconstructed."})
                out.append(r)
                continue
            fee = fee_minor / 100
            converted = max(amount - fee, 0.0)
            received = converted * rate
            r.update({
                "amount_received": received,
                "provider_fx_rate": rate,
                "fee": fee,
                "fee_currency": o_cur,
                "amount_sent_includes_fee": True,
                "fee_is_promotional": fee_promo,
                "rate_is_promotional": rate_promo,
                "promotion_detail": promo,
                "fee_source_url": corridor_url(origin, dest),
                "fee_raw_payload_sha256": sha256,
                "fee_raw_payload_path": _rel(archive_path),
                "availability_status": "observed",
                "status_detail": (
                    f"RECONSTRUCTED from Rocket Remit's public corridor data, as its own calculator computes "
                    f"it, not a live quote: ({amount:g} - fee {fee:g}) {o_cur} x {rate} {d_cur} per {o_cur} 1 = "
                    f"{received:.2f} {d_cur}. The calculator deducts the fee from the amount sent and shows "
                    f"the amount sent as \"Total to Pay\" ({CODE_URL}, CLAIMS I17). The data states no date. "
                    f"{'This is the first-transfer price; the standard price is its own row.' if rate_promo else 'Standard price; the first-transfer price, which the calculator shows to anonymous visitors, is its own row.'}"
                ),
            })
            out.append(r)
    return out


def error_observation(*, origin: str, dest: str, reason: str, sha256: str | None, archive_path: Path | None,
                      collected_at: datetime, collection_run_id: str, availability_status: str = "error") -> dict:
    r = _row(origin, dest, collected_at, collection_run_id)
    r.update({
        "availability_status": availability_status,
        "status_detail": reason,
        "raw_payload_sha256": sha256 or "0" * 64,
        "raw_payload_path": _rel(archive_path),
    })
    return r


def run(collection_run_id: str) -> list[dict]:
    out = []
    for origin, dest in CORRIDORS:
        url = corridor_url(origin, dest)
        res = fetch_and_archive(ARCHIVE_SLUG, url, expected=("fxRate",))
        common = dict(origin=origin, dest=dest, sha256=res.sha256, archive_path=res.archive_path,
                      collected_at=res.fetched_at, collection_run_id=collection_run_id)
        if res.connection_error is not None:
            out.append(error_observation(reason=f"connection failed fetching {url}: {res.connection_error}", **common))
            continue
        if res.challenge is not None:
            out.append(error_observation(reason=f"challenge page detected ({res.challenge!r}) fetching {url}",
                                         availability_status="blocked", **common))
            continue
        if res.status_code != 200:
            out.append(error_observation(reason=f"HTTP {res.status_code} fetching {url}", **common))
            continue
        try:
            parsed = parse_corridor(res.body_text, ORIGINS[origin][1], DESTINATIONS[dest][1])
            out += build_observations(parsed=parsed, **common)
        except ParseError as exc:
            out.append(error_observation(reason=f"parse error: {exc}", **common))
    return out
