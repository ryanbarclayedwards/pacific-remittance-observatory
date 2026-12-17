"""Central Bank of Samoa -- daily benchmark rate connector (Round 11, scratch/round-11/).

Tier 1 (published_tariff). The page https://www.cbs.gov.ws/daily-exchange-rates server-renders
its daily table in the raw HTML (SvelteKit; no script needs to run): the heading "Units of
Foreign Currency per ST1.00:", then a two-column table (Currency | SAT) with one row per
currency, e.g. `<td>Australian Dollar</td><td>0.53716</td>`, and "Last updated 14 Dec 2026".
Robots.txt is 404 (no restriction). Triage: scratch/round-11/triage/report.md §1.

What the figure is (triage §1.3). CBS publishes ONE figure per currency. Its single USD figure
equals the midpoint of the USD sell and buy it also prints, so it appears to be CBS's own mid,
but the page does not call it "mid" and the column is headed "SAT". It is stored as published
-- "CBS's published indicative rate" -- and never described as a mid. We compute no midpoint
(that would be a new definition needing a METHODOLOGY bump; maintainer decision 2026-12-14).
CBS labels the rates "indicative rates only but not for market use".

Orientation: CBS publishes *foreign currency per 1 WST* (tala). This project's convention is
*destination per 1 origin* (METHODOLOGY §2.4), so the figure is inverted, exactly as RBF's:
WST per 1 AUD = 1 / 0.53716. Both figures are in status_detail. The heading's orientation is
checked on every parse, so a change of presentation fails loudly rather than inverting wrongly.

Date. The page states only "Last updated DD Mon YYYY". On both triage days (14 and 15 Dec 2026)
that date equalled the history file's row date carrying the same figures, so it is taken as the
rate's own date: `provider_quote_timestamp` is that date at midnight UTC, the project's date-only
convention (as RBF). `source_last_updated` is the page's own embedded CMS `lastUpdated`
timestamp when present (e.g. 2026-12-13T22:53:29.274Z, 11:53 on 14 Dec in Samoa).

The history file (`/media/Historical-Daily-Rates<DDMMYY>[-n].xlsx`, renamed with every
publication) is not read here. Its import is a separate, later, one-off (triage §1.5-1.6).
"""
from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from collect import benchmark_quality
from collect.archive import ARCHIVE_ROOT, fetch_and_archive

PROVIDER_ID = "cbs"
PROVIDER_NAME_RAW = "Central Bank of Samoa"
SOURCE_URL = "https://www.cbs.gov.ws/daily-exchange-rates"
CONNECTOR_ID = "benchmarks.cbs"
CONNECTOR_VERSION = "0.2.0"  # 0.2.0 (Round 12): benchmark quality flag
METHODOLOGY_VERSION = "0.14"

# Origin currency -> (origin country, the currency's name as CBS's table writes it).
# Extend deliberately.
ORIGIN_CURRENCIES = {"AUD": ("AUS", "Australian Dollar"), "NZD": ("NZL", "New Zealand Dollar")}

ORIENTATION_TEXT = "Units of Foreign Currency per ST1.00"
INDICATIVE_TEXT = "indicative rates only"
ROW_RE = re.compile(r"<td[^>]*>\s*([A-Za-z][A-Za-z ]*?)\s*</td>\s*<td[^>]*>\s*([\d.]+)\s*</td>")
DATE_RE = re.compile(r"Last updated\s*(?:<!--.*?-->\s*)*(\d{1,2} [A-Za-z]{3,9} \d{4})", re.S)
CMS_UPDATED_RE = re.compile(r'slug:"daily-exchange-rates",lastUpdated:"([0-9T:.\-]+Z)"')


class ParseError(Exception):
    pass


def parse_page(html_text: str) -> tuple[str, dict[str, float], str | None]:
    """(date_text, {currency name as written: foreign units per 1 WST}, cms_last_updated)."""
    if ORIENTATION_TEXT not in html_text:
        raise ParseError(f"orientation heading {ORIENTATION_TEXT!r} not found; not inverting blind")
    d = DATE_RE.search(html_text)
    if not d:
        raise ParseError("'Last updated <date>' not found")
    start = html_text.index(ORIENTATION_TEXT)
    rows: dict[str, list[float]] = {}
    for name, val in ROW_RE.findall(html_text[start:]):
        rows.setdefault(name, []).append(float(val))
    if not rows:
        raise ParseError("no currency rows found after the orientation heading")
    dupes = {k: v for k, v in rows.items() if len(v) > 1}
    if dupes:
        raise ParseError(f"currency listed more than once: {dupes}")
    cms = CMS_UPDATED_RE.search(html_text)
    return d.group(1), {k: v[0] for k, v in rows.items()}, cms.group(1) if cms else None


def _date_iso(date_text: str) -> str:
    for fmt in ("%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(date_text, fmt).replace(tzinfo=timezone.utc).isoformat()
        except ValueError:
            continue
    raise ParseError(f"unrecognised date {date_text!r}")


def _iso_z(ts: str | None) -> str | None:
    if not ts:
        return None
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).isoformat()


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
        "origin_country_iso3": ORIGIN_CURRENCIES.get(origin_currency, ("AUS", ""))[0],
        "origin_currency": origin_currency,
        "destination_country_iso3": "WSM",
        "destination_currency": "WST",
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
    *, date_text: str, rates: dict[str, float], cms_last_updated: str | None, sha256: str,
    archive_path: Path, collected_at: datetime, collection_run_id: str,
) -> list[dict]:
    """Pure: one benchmark row per ORIGIN_CURRENCIES entry. A missing currency raises."""
    missing = [f"{name!r} ({cur})" for cur, (_, name) in ORIGIN_CURRENCIES.items() if name not in rates]
    if missing:
        raise ParseError(f"not found in the CBS table: {', '.join(missing)}")
    out = []
    for cur, (_, name) in ORIGIN_CURRENCIES.items():
        published = rates[name]
        if published <= 0:
            raise ParseError(f"non-positive rate for {cur}: {published}")
        wst_per_origin = 1 / published
        row = _row(cur, collected_at, collection_run_id)
        row.update({
            "provider_quote_timestamp": _date_iso(date_text),
            "source_last_updated": _iso_z(cms_last_updated),
            "amount_received": wst_per_origin,
            "provider_fx_rate": wst_per_origin,
            "availability_status": "observed",
            "status_detail": (
                f"Central Bank of Samoa daily exchange rates, 'Last updated {date_text}': {name} "
                f"{published} per 1 WST ('Units of Foreign Currency per ST1.00'). Stored inverted as "
                f"WST per 1 {cur} ({wst_per_origin:.6f}), per METHODOLOGY §2.4. CBS publishes one "
                f"figure per currency and labels the rates indicative; it is stored as published, "
                f"not described as a mid. A benchmark rate, not a transfer quote: fee is not "
                f"applicable and is null, not zero. provider_quote_timestamp is the page's "
                f"'Last updated' date (midnight UTC, date-only convention); source_last_updated is "
                f"the page's own CMS update time."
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
    result = fetch_and_archive(PROVIDER_ID, SOURCE_URL, expected=(ORIENTATION_TEXT,))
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
        date_text, rates, cms = parse_page(result.body_text)
        rows = build_observations(date_text=date_text, rates=rates, cms_last_updated=cms, **common)
    except ParseError as exc:
        return [error_observation(reason=f"parse error: {exc}", **common)]
    return benchmark_quality.annotate(
        rows, current_rates=quality_rates(rates), today=date.fromisoformat(_date_iso(date_text)[:10]),
        rates_from_body=lambda body: quality_rates(parse_page(body)[1]), bank="CBS")


def quality_rates(rates: dict[str, float]) -> dict[str, float]:
    """Every published currency, keyed by ISO code for the origin currencies (as the rows are)
    and by CBS's own name for the rest, for the benchmark quality check."""
    iso = {name: cur for cur, (_, name) in ORIGIN_CURRENCIES.items()}
    return {iso.get(name, name): v for name, v in rates.items()}
