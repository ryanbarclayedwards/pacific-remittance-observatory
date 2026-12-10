"""OrbitRemit -- shared parser and row builder for the per-corridor connectors (Round 8).

OrbitRemit publishes one `/currency-converter/<src>-to-<dst>` page per corridor, each with the
same server-rendered comparison table in its Next.js streaming payload (`self.__next_f.push`
chunks, part of the raw HTML; no script needs to run). Round 8's triage
(reports/08-expansion.md §3.1) found the AUD->FJD and NZD->TOP pages share the AUD->TOP page's
structure exactly.

Why a separate module and not a generalised `collect/orbitremit/connector.py`: that connector
(AUD->TOP) has run unattended since Round 4 and its promotion text carries Tonga-specific
fitted rates. Leaving it untouched keeps its series stable; new corridors use this module,
which assumes nothing corridor-specific.

What this module does NOT assume, by design:
- **The promotion's size.** Round 8 found the A$500 row's premium over the A$1,000 row is about
  +5% for Tonga but about +1.1% for Fiji. Only the page's own statement is recorded: that a
  promotional rate applies to new customers, and the cap it states ("the first $500.00").
  No "standard rate" is fitted or stored.
- **The fee.** No fee amount appears anywhere in the converter page; `fee` is null, never zero.
  From Round 9 the country page's own fee wording is recorded alongside, verbatim and never
  applied (collect/orbitremit/fee_statement.py).
- **Competitors.** The page also carries a "compare our fees" section about other firms. Only
  OrbitRemit's own `<amount> <SRC>` -> `<amount> <DST>` table rows are parsed (CLAUDE.md §1.4:
  never a comparison site's data about other providers).
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from collect.archive import ARCHIVE_ROOT, fetch_and_archive

PROVIDER_ID = "orbitremit"
PROVIDER_NAME_RAW = "OrbitRemit"

NEXT_F_PUSH_RE = re.compile(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', re.S)
# React's chunk ids are hexadecimal ("$L56" on the 2026-09-09 AUD->TOP page, "$L7f"/"$L80" on
# the 2026-12-10 NZD->TOP page). Round 8 fix: the pattern accepted decimal digits only, so a
# hex-numbered hoisted row was silently dropped.
REFERENCED_ROW_RE = re.compile(r'"children":"\$L([0-9a-f]+)"\}\],"\$L([0-9a-f]+)"')
# The page's own promotion statement, as served on every OrbitRemit converter page checked in
# Round 8: "The promotional rate is only applied to the first $500.00."
PROMO_CAP_RE = re.compile(r"promotional rate is only applied to the first \$([\d,]+(?:\.\d+)?)")
PROMO_NEW_CUSTOMERS_TEXT = "promotional rates displayed above apply to new customers only"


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
    error_amount_sent: float  # placeholder amount for an error row (no table was read)


def _decoded_payload(html_text: str) -> str:
    chunks = NEXT_F_PUSH_RE.findall(html_text)
    if not chunks:
        raise ParseError("no self.__next_f.push chunks found on the page")
    try:
        return "".join(chunks).encode().decode("unicode_escape")
    except UnicodeDecodeError as exc:
        raise ParseError(f"failed to decode streaming payload: {exc}")


def parse_comparison_table(html_text: str, src: str, dst: str) -> dict[float, float]:
    """{amount_sent: amount_received} from OrbitRemit's own table for src -> dst."""
    full = _decoded_payload(html_text)
    row_re = re.compile(
        r'"children":"([\d,]+) ' + re.escape(src) + r'"\}\].*?"children":"([\d,.]+) ' + re.escape(dst) + '"'
    )
    pairs = row_re.findall(full)
    if not pairs:
        raise ParseError(f"no {src}/{dst} comparison-table rows found in the streaming payload")
    table = {float(s.replace(",", "")): float(r.replace(",", "")) for s, r in pairs}

    # A row React hoists into separately-numbered chunks (seen on the AUD->TOP page in Round 3).
    ref = REFERENCED_ROW_RE.search(full)
    if ref:
        a_ref, r_ref = ref.groups()
        a_m = re.search(rf'\n{a_ref}:.*?"children":"([\d,]+) {re.escape(src)}"', full)
        r_m = re.search(rf'\n{r_ref}:.*?"children":"([\d,.]+) {re.escape(dst)}"', full)
        if a_m and r_m:
            table[float(a_m.group(1).replace(",", ""))] = float(r_m.group(1).replace(",", ""))
    return table


def parse_promotion(html_text: str) -> tuple[bool, float | None]:
    """(promotion_stated, cap_in_origin_currency) from the page's own wording."""
    stated = PROMO_NEW_CUSTOMERS_TEXT in html_text
    m = PROMO_CAP_RE.search(html_text)
    cap = float(m.group(1).replace(",", "")) if m else None
    return stated or cap is not None, cap


def _base_row(c: Corridor, *, collection_run_id: str, collected_at: datetime) -> dict:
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
        "amount_sent_includes_fee": None,
        "provider_id": PROVIDER_ID,
        "provider_name_raw": PROVIDER_NAME_RAW,
        "provider_name_canonical": PROVIDER_NAME_RAW,
        "provider_type": "global_mto",
        "option_id": None,
        "option_name_raw": None,
        "funding_method": None,
        "delivery_method": None,
        "fee": None,
        "fee_currency": None,
        "fee_is_promotional": None,
        "benchmark_fx_rate": None,
        "benchmark_source": None,
        "benchmark_observation_id": None,
        "speed_text": None,
        "speed_hours_min": None,
        "speed_hours_max": None,
        "notes": None,
    }


def build_observations(
    c: Corridor,
    *,
    table: dict[float, float],
    promotion_stated: bool,
    promo_cap: float | None,
    sha256: str,
    archive_path: Path,
    collected_at: datetime,
    collection_run_id: str,
) -> list[dict]:
    """Pure: archived-parse-result -> one observation per table row."""
    if not table:
        raise ParseError("comparison table is empty")
    src, dst = c.origin_currency, c.destination_currency
    rows = []
    for amount_sent in sorted(table):
        amount_received = table[amount_sent]
        rate = amount_received / amount_sent
        if not promotion_stated:
            is_promo, detail = None, None
        elif promo_cap is None:
            is_promo = True
            detail = ("The page states its rates are promotional rates for new customers, but no "
                      f"cap was found in its wording. Implied rate {rate:.6f} {dst}/{src}.")
        elif amount_sent <= promo_cap:
            is_promo = True
            detail = (f"The whole {amount_sent:g} {src} is within the page's stated promotional cap "
                      f"for new customers (\"the first ${promo_cap:,.2f}\", in {src}). "
                      f"Implied rate {rate:.6f} {dst}/{src}.")
        else:
            is_promo = True
            detail = (f"Blended: the page states the promotional rate for new customers applies only "
                      f"to the first ${promo_cap:,.2f} ({src}) of this {amount_sent:g} {src} send; the "
                      f"rest is at a rate the page does not state. This row's implied rate "
                      f"({rate:.6f} {dst}/{src}) is that blend, not a standard rate.")
        row = _base_row(c, collection_run_id=collection_run_id, collected_at=collected_at)
        row.update({
            "amount_sent": amount_sent,
            "amount_received": amount_received,
            "rate_is_promotional": is_promo,
            "promotion_detail": detail,
            "provider_fx_rate": rate,
            "availability_status": "observed",
            "status_detail": (
                f"From OrbitRemit's own server-rendered comparison table: {amount_sent:g} {src} -> "
                f"{amount_received} {dst}. fee is null, not assumed zero: no fee amount was found "
                f"in the raw bytes."
            ),
            "raw_payload_sha256": sha256,
            "raw_payload_path": str(archive_path.relative_to(ARCHIVE_ROOT.parent)),
        })
        rows.append(row)
    return rows


def error_observation(
    c: Corridor, *, reason: str, sha256: str | None, archive_path: Path | None,
    collected_at: datetime, collection_run_id: str, availability_status: str,
) -> dict:
    row = _base_row(c, collection_run_id=collection_run_id, collected_at=collected_at)
    row.update({
        "amount_sent": c.error_amount_sent,
        "amount_received": None,
        "rate_is_promotional": None,
        "promotion_detail": None,
        "provider_fx_rate": None,
        "availability_status": availability_status,
        "status_detail": reason,
        "raw_payload_sha256": sha256 or "0" * 64,
        "raw_payload_path": str(archive_path.relative_to(ARCHIVE_ROOT.parent)) if archive_path else None,
    })
    return row


def run_corridor(c: Corridor, collection_run_id: str) -> list[dict]:
    rows = _run_converter(c, collection_run_id)
    # Round 9: the country page's fee statement, recorded verbatim, never applied as fee
    # (collect/orbitremit/fee_statement.py). Sought only when the converter gave prices.
    if any(r["availability_status"] == "observed" for r in rows):
        from collect.orbitremit.fee_statement import attach, fetch_fee_statement
        attach(rows, fetch_fee_statement(c.destination_currency))
    return rows


def _run_converter(c: Corridor, collection_run_id: str) -> list[dict]:
    result = fetch_and_archive(PROVIDER_ID, c.source_url, expected=("self.__next_f.push",))
    common = dict(sha256=result.sha256, archive_path=result.archive_path,
                  collected_at=result.fetched_at, collection_run_id=collection_run_id)
    if result.connection_error is not None:
        return [error_observation(c, reason=f"connection failed fetching {c.source_url}: {result.connection_error}",
                                  availability_status="error", **common)]
    if result.challenge is not None:
        return [error_observation(c, reason=f"challenge page detected ({result.challenge!r}) fetching {c.source_url}",
                                  availability_status="blocked", **common)]
    if result.status_code != 200:
        return [error_observation(c, reason=f"HTTP {result.status_code} fetching {c.source_url}",
                                  availability_status="error", **common)]
    try:
        table = parse_comparison_table(result.body_text, c.origin_currency, c.destination_currency)
        stated, cap = parse_promotion(result.body_text)
        return build_observations(c, table=table, promotion_stated=stated, promo_cap=cap, **common)
    except ParseError as exc:
        return [error_observation(c, reason=f"parse error: {exc}", availability_status="error", **common)]
