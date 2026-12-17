"""Benchmark quality flag (METHODOLOGY v0.14 section 2.3; schema v0.7; maintainer decision
2026-12-16, scratch/round-12/plan-benchmark-quality-flag.md). Going forward only.

Why: NRBT's history file has ten days on which its NZD row alone moved 3-11% with AUD and USD
flat, each reversing on the next published day (CLAIMS H3, scratch/round-12/nrbt-nzd-history.md).
If one lands in the live series, a day's cost could be off by several points with nothing
marking it.

The rule. A benchmark row is FLAGGED when its rate moved 3% or more from the bank's last
UNFLAGGED published day while every other currency the same bank publishes (USD included, read
from the archived page, not only the stored rows) moved under 1% over the same pair of days.
Comparing with the last unflagged day, not simply the previous day, means one bad day raises
one flag, and the day the rate returns is clean.

A flag never corrects, drops or excludes a rate, and the cost is still computed. It is written
as `benchmark_quality_flag` (true = flagged, false = checked and clean, null = not checked) plus
one sentence in status_detail, and collect.report_failures opens an issue for it (not red).

"Not checkable" (flag null, with the reason in status_detail): no earlier unflagged published
day from the same live connector in the store; that day more than 7 calendar days earlier;
its archived page cannot be read or parsed; or no other currency in both days. History rows
(the NRBT backfill) are never used as the earlier day: only rows from the same live connector.

Moves are log changes in %, on the figures exactly as each bank publishes them (foreign
currency per 1 unit of its own currency). The core check is a pure function; the store and
archive lookup is separate so that it can be tested on a temporary store.
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Callable

from collect.archive import read_archived_body

REPO_ROOT = Path(__file__).resolve().parent.parent
STORE_DIR = REPO_ROOT / "store" / "observations"

MOVE_FLAG_PCT = 3.0      # the row's own move, at or above which it may be flagged
OTHERS_MAX_PCT = 1.0     # every other currency's move must be strictly under this
MAX_GAP_DAYS = 7         # calendar days back to the last unflagged published day


@dataclass
class MoveCheck:
    status: str                          # "flagged" | "clean" | "not_checkable"
    move_pct: float | None = None        # the row's own move
    others: dict[str, float] = field(default_factory=dict)  # every other shared currency's move
    reason: str | None = None            # for not_checkable


def _move(now: float, then: float) -> float:
    # Rounded to 1e-6 of a percent so that a move of exactly 3% or 1% (as published to 4-5
    # decimals) is not lost to floating-point error at the threshold.
    return round(math.log(now / then) * 100, 6)


def move_check(current: dict[str, float], reference: dict[str, float], origin: str) -> MoveCheck:
    """Pure: the rule above, for one origin currency, between two full published rate sets."""
    if origin not in current or origin not in reference:
        return MoveCheck("not_checkable", reason=f"{origin} is not in both days' published rates")
    others = {c: _move(current[c], reference[c]) for c in sorted(current)
              if c != origin and c in reference and current[c] > 0 and reference[c] > 0}
    if not others:
        return MoveCheck("not_checkable", reason="no other currency is published on both days")
    m = _move(current[origin], reference[origin])
    flagged = abs(m) >= MOVE_FLAG_PCT and all(abs(v) < OTHERS_MAX_PCT for v in others.values())
    return MoveCheck("flagged" if flagged else "clean", m, others)


def published_date(row: dict) -> date | None:
    """The bank's own stated date for a stored benchmark row: provider_quote_timestamp (RBF,
    CBS), else source_last_updated (NRBT). NRBT v0.1.0 rows hold page text there (CLAIMS H5)."""
    for key in ("provider_quote_timestamp", "source_last_updated"):
        v = (row.get(key) or "").strip()
        if not v:
            continue
        try:
            return date.fromisoformat(v[:10])
        except ValueError:
            pass
        try:
            return datetime.strptime(v, "%d %B %Y").date()
        except ValueError:
            pass
    return None


def _stored_rows(store_dir: Path, connector_id: str, origin: str) -> list[dict]:
    out = []
    for path in sorted(store_dir.glob("*.csv")):
        with path.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if (r.get("connector_id") == connector_id and r.get("origin_currency") == origin
                        and r.get("availability_status") == "observed"):
                    out.append(r)
    return out


def _fmt(p: float) -> str:
    return f"{p:+.2f}%"


def annotate(
    rows: list[dict],
    *,
    current_rates: dict[str, float],
    today: date | None,
    rates_from_body: Callable[[str], dict[str, float]],
    bank: str,
    store_dir: Path | None = None,
    archive_root_parent: Path | None = None,
) -> list[dict]:
    """Set benchmark_quality_flag and append one sentence to status_detail on each observed
    row in `rows` (one benchmark connector's rows from one page). Never touches a rate.

    current_rates: every currency on today's page, as published. today: the bank's stated date
    for today's page. rates_from_body: the connector's own parser, returning the same shape from
    an archived page body. store_dir and archive_root_parent default to the repository's own
    (read at call time, so tests can point them at a temporary store)."""
    store_dir = store_dir or STORE_DIR
    archive_root_parent = archive_root_parent or REPO_ROOT
    for row in rows:
        if row.get("availability_status") != "observed":
            continue
        origin = row["origin_currency"]
        flag, sentence = _check_row(row, origin, current_rates, today, rates_from_body, bank,
                                    store_dir, archive_root_parent)
        row["benchmark_quality_flag"] = flag
        row["status_detail"] = f"{row.get('status_detail') or ''} {sentence}".strip()
    return rows


def _check_row(row, origin, current_rates, today, rates_from_body, bank, store_dir, root):
    label = "Benchmark quality check (METHODOLOGY section 2.3):"
    if today is None:
        return None, f"{label} not checkable: this page's own date could not be read."
    earlier = [(published_date(r), r) for r in _stored_rows(store_dir, row["connector_id"], origin)]
    earlier = [(d, r) for d, r in earlier if d is not None and d < today]
    if not earlier:
        return None, f"{label} not checkable: no earlier published day from this connector is stored."
    earlier.sort(key=lambda x: (x[0], x[1].get("collected_at") or ""))
    unflagged = [(d, r) for d, r in earlier if (r.get("benchmark_quality_flag") or "").lower() != "true"]
    if not unflagged:
        return None, f"{label} not checkable: every earlier stored published day is flagged."
    ref_date, ref = unflagged[-1]
    gap = (today - ref_date).days
    if gap > MAX_GAP_DAYS:
        return None, (f"{label} not checkable: the last unflagged published day, {ref_date.isoformat()}, "
                      f"is {gap} days earlier (limit {MAX_GAP_DAYS}).")
    try:
        ref_rates = rates_from_body(read_archived_body(root / ref["raw_payload_path"]))
    except Exception as exc:  # noqa: BLE001 -- any failure reading the earlier page is "not checkable"
        return None, (f"{label} not checkable: the archived page for {ref_date.isoformat()} could not be "
                      f"read ({type(exc).__name__}).")
    res = move_check(current_rates, ref_rates, origin)
    latest_date, latest = earlier[-1]
    skipped = ""
    if latest_date != ref_date and (latest.get("benchmark_quality_flag") or "").lower() == "true":
        skipped = (f" Compared with {ref_date.isoformat()}, the last unflagged published day, because "
                   f"{latest_date.isoformat()} was flagged.")
    if res.status == "not_checkable":
        return None, f"{label} not checkable: {res.reason}."
    others = ", ".join(f"{c} {_fmt(v)}" for c, v in res.others.items())
    if res.status == "flagged":
        return True, (f"{label} FLAGGED. {bank}'s published {origin} rate moved {_fmt(res.move_pct)} from its "
                      f"last unflagged published day ({ref_date.isoformat()}) while its other currencies moved "
                      f"under {OTHERS_MAX_PCT:g}% ({others}). This may be an error in the bank's published figure. "
                      f"Recorded exactly as published; not corrected.{skipped}")
    return False, (f"{label} clean: {origin} moved {_fmt(res.move_pct)} from {ref_date.isoformat()} "
                   f"(other currencies: {others}).{skipped}")
