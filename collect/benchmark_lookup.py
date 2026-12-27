"""Shared benchmark-rate resolver (Round 6, reports/06-live.md, Task C).

Round 4's ingestion of the 2023 audit found 408 of 1,188 provider observations (34%) had no
same-day NRBT benchmark to compare against -- every one on a weekend or an AU/NZ public
holiday, not a data gap (Round 4, reports/04-historical.md). Round 5 recorded the fix as
policy (CLAUDE.md section 1.1's narrow, explicit carry-forward exception; schema.json v0.3's
`benchmark_is_carried_forward` / `benchmark_age_days`) but deliberately deferred building it.

**Carry-forward happens at the point of use, not the point of storage** (maintainer decision,
this round). `store/` holds only what NRBT actually published -- this resolver derives a
carried-forward answer on demand from that real data and flags it every time. No synthetic row
is ever written back to `store/`; regenerating the 2017-2026 historical series with ~2,000
carried-forward rows baked in would confuse an observation (what NRBT published) with an
inference (what we assume applied on a day it published nothing), which is exactly the
distinction CLAUDE.md section 1.1 exists to protect.

Usage: build a `published_rates` lookup once (via `load_published_rates_from_store()` for real
use, or a small dict literal for a test), then call `resolve_benchmark_rate()` per date/currency
pair as needed -- by the live connector deciding what to write for benchmark_fx_rate-adjacent
fields, or by any future cost_pct analysis joining provider quotes to a benchmark.

**Round 9: matching by time** (METHODOLOGY §2.3 v0.11, maintainer decision 2026-12-11).
Matching by the UTC date of `collected_at` paired quotes with the wrong day's rate in the
Pacific (Tonga is UTC+13). `resolve_benchmark_rate` is extended, not replaced: given a
timezone-aware `datetime` instead of a `date`, it returns **the most recent benchmark
publication available at or before that instant**, from a lookup built by
`load_published_rates_from_store(basis="time")`. The sources state dates, not times, so a
publication counts as available from **its first sighting in our store, capped at the end of
its stated date in the publisher's own time zone**: the earliest moment we can show it
existed, never earlier. The `date` path is unchanged, byte for byte: date-only quotes (the
2023 audit) still use it, and so does the `utc-date` comparison rule.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parent.parent
STORE_DIR = REPO_ROOT / "store" / "observations"

# A genuine multi-day source outage should surface as "unresolvable", not be silently bridged
# forever -- this bounds how far back a carry-forward search reaches. Wide enough to cross a
# long weekend plus an adjacent public holiday (the longest gap actually observed in Round 4's
# ingestion was 3 calendar days: Good Friday through Easter Monday), narrow enough that a real
# outage doesn't get quietly papered over.
MAX_CARRY_FORWARD_DAYS = 10

# Each benchmark publisher's own time zone: a stated date is a date *there*. Extend
# deliberately with each new benchmark; an unmapped publisher cannot be matched by time.
PUBLISHER_TZ = {
    "nrbt": ZoneInfo("Pacific/Tongatapu"),
    "rbf": ZoneInfo("Pacific/Fiji"),
    "cbs": ZoneInfo("Pacific/Apia"),  # Round 11, Central Bank of Samoa
}


@dataclass(frozen=True)
class Publication:
    """One benchmark rate as published for one stated date (time-basis lookups only)."""
    rate: float
    observation_id: str          # the first sighting's row
    available_from: datetime     # min(first sighting, end of the stated date, publisher's zone)
    first_seen_at: datetime


@dataclass(frozen=True)
class ConflictingPublication:
    """The store holds two different rates for one stated date and currency. Neither is
    chosen: a quote that resolves to this date gets no benchmark (never a silent pick)."""
    rates: tuple[float, ...]
    available_from: datetime     # same rule as Publication


@dataclass(frozen=True)
class BenchmarkResolution:
    rate: float
    is_carried_forward: bool
    age_days: int
    source_observation_id: str
    source_date: date
    available_from: datetime | None = None  # time basis only


def resolve_benchmark_rate(
    target_date: date | datetime,
    currency: str,
    published_rates: dict,
    *,
    publisher_tz: ZoneInfo | None = None,
) -> BenchmarkResolution | None:
    """Date basis (target_date is a `date`): published_rates is
    {(date, currency): (rate, observation_id)} -- genuinely published rates only; never itself
    contains a carried-forward entry (there is nothing to carry forward from a carry-forward
    -- always resolve back to a real publication).

    Time basis (target_date is a timezone-aware `datetime`, Round 9): published_rates is
    {(stated_date, currency): Publication | ConflictingPublication} from
    load_published_rates_from_store(basis="time"), and publisher_tz is required. Returns the
    most recent publication with available_from <= target. `is_carried_forward` / `age_days`
    compare its stated date with the quote's own date in the publisher's zone.

    Returns None if no published rate exists for target_date or any of the
    MAX_CARRY_FORWARD_DAYS days before it -- a real gap, not bridged indefinitely -- or (time
    basis) if the most recent available date has conflicting rates.
    """
    if isinstance(target_date, datetime):
        return _resolve_at(target_date, currency, published_rates, publisher_tz)

    key = (target_date, currency)
    if key in published_rates:
        rate, obs_id = published_rates[key]
        return BenchmarkResolution(
            rate=rate,
            is_carried_forward=False,
            age_days=0,
            source_observation_id=obs_id,
            source_date=target_date,
        )

    for offset in range(1, MAX_CARRY_FORWARD_DAYS + 1):
        candidate_date = target_date - timedelta(days=offset)
        key = (candidate_date, currency)
        if key in published_rates:
            rate, obs_id = published_rates[key]
            return BenchmarkResolution(
                rate=rate,
                is_carried_forward=True,
                age_days=offset,
                source_observation_id=obs_id,
                source_date=candidate_date,
            )

    return None


def _resolve_at(at: datetime, currency: str, publications: dict, tz: ZoneInfo | None) -> BenchmarkResolution | None:
    if at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("time-basis matching needs a timezone-aware datetime")
    if tz is None:
        raise ValueError("time-basis matching needs the publisher's time zone")
    found = _latest_available(at, currency, publications, tz)
    if found is None:
        return None
    offset, candidate_date, pub = found
    if isinstance(pub, ConflictingPublication):
        return None
    return BenchmarkResolution(
        rate=pub.rate,
        is_carried_forward=offset > 0,
        age_days=offset,
        source_observation_id=pub.observation_id,
        source_date=candidate_date,
        available_from=pub.available_from,
    )


def _latest_available(at: datetime, currency: str, publications: dict, tz: ZoneInfo):
    """(offset, stated date, publication) of the most recent publication available at `at`,
    within MAX_CARRY_FORWARD_DAYS; None if there is none. May be a ConflictingPublication."""
    quote_local_date = at.astimezone(tz).date()
    for offset in range(0, MAX_CARRY_FORWARD_DAYS + 1):
        candidate_date = quote_local_date - timedelta(days=offset)
        pub = publications.get((candidate_date, currency))
        if pub is None:
            continue
        if pub.available_from > at:
            continue  # not yet shown to be published at the quote's moment
        return offset, candidate_date, pub
    return None


def is_conflict_at(at: datetime, currency: str, publications: dict, *, publisher_tz: ZoneInfo) -> bool:
    """True when the quote gets no benchmark because the most recent stated date available to it
    carries two different rates (METHODOLOGY §2.3 rule 5). Used only to explain the gap in
    words; it never changes which rate, if any, is used."""
    found = _latest_available(at, currency, publications, publisher_tz)
    return found is not None and isinstance(found[2], ConflictingPublication)


def end_of_local_day(d: date, tz: ZoneInfo) -> datetime:
    """24:00 on d in tz (= 00:00 on the next day), as an aware datetime."""
    return datetime.combine(d + timedelta(days=1), time(0, 0), tzinfo=tz)


def stated_date(row: dict, tz: ZoneInfo) -> date:
    """The date the publisher says the rate is for, in its own zone. Read from the string as
    written -- never converted from UTC, because the backfill and RBF store a local date as
    "YYYY-MM-DDT00:00:00+00:00". Order: provider_quote_timestamp; source_last_updated (ISO from
    NRBT 0.2.0, or the page's "10 December 2026" text from 0.1.0); else, with no stated date,
    the collection instant's date in the publisher's zone."""
    pqt = row.get("provider_quote_timestamp") or ""
    if pqt:
        return date.fromisoformat(pqt[:10])
    slu = row.get("source_last_updated") or ""
    if slu:
        if slu[:4].isdigit():
            return date.fromisoformat(slu[:10])
        return datetime.strptime(slu.strip(), "%d %B %Y").date()
    return _aware(row["collected_at"]).astimezone(tz).date()


def _aware(ts: str) -> datetime:
    dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError(f"timestamp without a UTC offset: {ts!r}")
    return dt


def load_published_rates_from_store(
    *, provider_id: str = "nrbt", store_dir: Path = STORE_DIR, basis: str = "date"
) -> dict:
    """Build the {(date, currency): (rate, observation_id)} lookup from the real store
    (basis="date", unchanged), or the time-basis lookup (basis="time", Round 9; see
    _time_basis_lookup).

    A row counts as "genuinely published" if it's a provider_id="nrbt" observation with
    availability_status="observed" -- both the live daily connector's rows and the historical
    backfill's rows qualify equally; both represent NRBT actually publishing a rate for that
    date, just fetched at different times (collect/benchmarks/nrbt/connector.py's run() vs
    collect/backfill_nrbt_historical.py). The date used is provider_quote_timestamp if present
    (the backfill's convention -- the historical date the rate applied to), falling back to
    collected_at (the live connector's convention -- collected same-day, so collected_at *is*
    the rate's date).
    """
    if basis == "time":
        return _time_basis_lookup(provider_id, store_dir)
    if basis != "date":
        raise ValueError(f"basis must be 'date' or 'time', got {basis!r}")
    rates: dict[tuple[date, str], tuple[float, str]] = {}
    if not store_dir.is_dir():
        return rates

    for csv_path in sorted(store_dir.glob("*.csv")):
        with csv_path.open("r", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("provider_id") != provider_id:
                    continue
                if row.get("availability_status") != "observed":
                    continue
                rate_s = row.get("provider_fx_rate", "")
                if not rate_s:
                    continue
                currency = row.get("origin_currency", "")
                date_s = row.get("provider_quote_timestamp") or row.get("collected_at")
                if not date_s:
                    continue
                obs_date = datetime.fromisoformat(date_s).date()
                rates[(obs_date, currency)] = (float(rate_s), row.get("observation_id", ""))

    return rates


def _time_basis_lookup(provider_id: str, store_dir: Path) -> dict:
    """{(stated_date, currency): Publication | ConflictingPublication}.

    Every observed row of the benchmark is a sighting of the rate for its *stated* date (not
    the date we collected it). A publication is available from min(first sighting, end of
    the stated date in the publisher's zone). Two different rates for one stated date and
    currency become a ConflictingPublication -- never a silent choice.
    """
    tz = PUBLISHER_TZ[provider_id]
    sightings: dict[tuple[date, str], list[tuple[datetime, float, str]]] = {}
    if store_dir.is_dir():
        for csv_path in sorted(store_dir.glob("*.csv")):
            with csv_path.open("r", newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if row.get("provider_id") != provider_id or row.get("availability_status") != "observed":
                        continue
                    if not row.get("provider_fx_rate") or not row.get("collected_at"):
                        continue
                    key = (stated_date(row, tz), row.get("origin_currency", ""))
                    sightings.setdefault(key, []).append(
                        (_aware(row["collected_at"]), float(row["provider_fx_rate"]), row.get("observation_id", "")))
    out: dict = {}
    for (d, cur), seen in sightings.items():
        seen.sort(key=lambda x: x[0])
        first_seen_at, rate, obs_id = seen[0]
        available_from = min(first_seen_at, end_of_local_day(d, tz))
        rates = tuple(sorted({r for _, r, _ in seen}))
        if len(rates) > 1:
            out[(d, cur)] = ConflictingPublication(rates, available_from)
            continue
        out[(d, cur)] = Publication(
            rate=rate,
            observation_id=obs_id,
            available_from=available_from,
            first_seen_at=first_seen_at,
        )
    return out
