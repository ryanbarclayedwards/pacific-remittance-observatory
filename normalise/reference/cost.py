"""Canonical Python reference implementation of cost_pct (METHODOLOGY §2.2).

    benchmark_receive_value = amount_sent × benchmark_rate
    implicit_cost_value     = benchmark_receive_value − amount_received
    cost_pct                = implicit_cost_value / benchmark_receive_value × 100

Promoted, not rewritten, from Round 4 Task C (`scratch/round-04/task_c_comparison.py`,
`compute_row`; reports/04-historical.md §5.1), at the maintainer's direction (Round 7,
reports/07-site.md). `cost_pct_value()` is that function's arithmetic verbatim. Round 7 re-ran
the original script and confirmed it still reproduces Round 4's published results exactly
(780 matched rows, Pearson 0.9878 against the audit's own Cost_PP, 110/110 cheapest-provider
agreement, row-level values identical). tests/test_reference_cost.py pins this module to that
committed output as the regression fixture.

What this module adds around the unchanged arithmetic, and nothing else:

1. **Closure gates.** cost_pct is returned only when it can close substantively
   (docs/REPORTING.md). Otherwise it is None, with a machine-readable `cost_status` and a
   plain-English `cost_reason` saying why -- never a default, never a guess:
   - `not_observed`: the row is an error/blocked/unobservable record, not a price
   - `amount_received_missing`
   - `fee_unknown`: the source did not state a fee (e.g. every OrbitRemit row). The formula
     only captures the fee if it was deducted before `amount_received`; with the fee unknown,
     the figure could silently understate cost, so it is not computed.
   - `no_benchmark`: no rate from the corridor's benchmark for that date and origin currency
     (within the carry-forward window, if carry-forward is on), or no benchmark is defined for
     the destination currency at all
2a. **The benchmark is chosen by destination currency** (Round 8): TOP against the National
   Reserve Bank of Tonga, FJD against the Reserve Bank of Fiji, and (Round 11) WST against the
   Central Bank of Samoa. A destination with no defined
   benchmark is `no_benchmark`; another corridor's benchmark is never substituted (CLAUDE.md
   §6.5).
2. **The benchmark join**, through Round 6's `collect.benchmark_lookup.resolve_benchmark_rate()`.
   With `carry_forward=False` it matches the same date only, which is exactly Round 4's join
   (date of `collected_at`, origin currency). With `carry_forward=True` (the default; CLAUDE.md
   §1.1's benchmark exception, METHODOLOGY §2.3), a weekend or holiday row uses the last
   published business-day rate and says so: `benchmark_is_carried_forward` and
   `benchmark_age_days` travel with every result, so no output can show a carried-forward
   figure without its flag.

3. **Matching by time** (Round 9; METHODOLOGY §2.3 v0.11). By default (`match="time"`) a
   quote is matched to the most recent benchmark publication available at or before its
   `collected_at` (collect.benchmark_lookup: available from its first sighting in the store,
   capped at the end of its stated date in the publisher's zone). Quotes recorded only as a
   date -- the 2023 manual audit, whose `collected_at` is always 00:00 UTC standing in for a
   date -- keep date matching (DATE_ONLY_CONNECTORS). Every result says which:
   `benchmark_match_basis` is "time" or "date", and `benchmark_available_from` gives the
   instant the matched rate counts as published (time basis only). `match="utc-date"` is the
   pre-Round 9 rule (UTC date of `collected_at` for every row), kept so Round 4's figures stay
   pinned and old and new can be compared; it is not the definition.

4. **A fee added on top** (METHODOLOGY §2.2, v0.16; maintainer decision 2026-12-23). The Round 4
   arithmetic only sees a fee deducted before `amount_received`. Where the source states the fee
   is charged on top (`amount_sent_includes_fee` is false), the fee is added to the implicit
   cost, the World Bank Remittance Prices Worldwide convention (total cost = fee + exchange-rate
   margin, as a share of the amount sent): at the benchmark rate when it is in the sending
   currency, as is when it is in the receiving currency. If its currency is not stated, cost_pct
   is not computed (`fee_currency_unknown`). Rows with `amount_sent_includes_fee` true or null
   are computed exactly as before, by `cost_pct_value()`, unchanged.

Derived figures are never written to store/ (schema policy). The CLI writes them to a file the
caller names -- the website build writes `site/_data/cost.csv`.

    python -m normalise.reference.cost --out site/_data/cost.csv [--no-carry-forward] [--match utc-date]

Stata counterpart: none yet. CLAUDE.md §2.2 requires a .do tested against this module on a
committed fixture before Stata relies on cost_pct; the fixture below is the natural one.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd

from collect.benchmark_lookup import (
    MAX_CARRY_FORWARD_DAYS,
    PUBLISHER_TZ,
    is_conflict_at,
    load_published_rates_from_store,
    resolve_benchmark_rate,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
STORE_DIR = REPO_ROOT / "store" / "observations"
BENCHMARK_SOURCE = "nrbt"  # the default, and the only benchmark before Round 8

# Destination currency -> (benchmark provider_id, its name). Extend deliberately, one
# receiving-country central bank at a time; never map a currency to another country's bank.
BENCHMARK_BY_DESTINATION = {
    "TOP": ("nrbt", "National Reserve Bank of Tonga"),
    "FJD": ("rbf", "Reserve Bank of Fiji"),
    "WST": ("cbs", "Central Bank of Samoa"),  # Round 11
}
BENCHMARK_NAMES = dict(BENCHMARK_BY_DESTINATION.values())

# Connectors whose collected_at is a date written as 00:00 UTC, not an instant. They are matched
# by date (maintainer decision 2026-12-11). Name them here; never infer "date-only" from a
# midnight timestamp.
DATE_ONLY_CONNECTORS = {"manual_audit.2023_import"}
MATCH_RULES = ("time", "utc-date")

REASONS = {
    "computed": "Computed against the NRBT benchmark (METHODOLOGY §2.2).",
    "not_observed": "Not a price observation (availability_status is not 'observed').",
    "amount_received_missing": "Amount received was not recorded.",
    "fee_unknown": (
        "The source did not state a fee, so total cost cannot be closed: the formula only "
        "captures a fee deducted before the amount received."
    ),
    "no_benchmark": "No National Reserve Bank of Tonga rate for this date and origin currency.",
    "fee_currency_unknown": (
        "The fee is charged on top of the amount sent, but its currency is not stated, so it "
        "cannot be added to the cost."
    ),
}
# Approved by the maintainer 2026-12-27 (CLAIMS H7). Wording only: the status stays
# no_benchmark and rule 5 (METHODOLOGY §2.3) is unchanged.
CONFLICT_REASON = ("No {bname} rate can be used for this quote: on the latest date available, it "
                   "published two different rates for this currency, and neither is used.")
FEE_ON_TOP_NOTE = " The fee, charged on top of the amount sent, is included (METHODOLOGY §2.2, v0.16)."


def cost_pct_value(amount_sent: float, amount_received: float, benchmark_rate: float) -> float:
    """Round 4 Task C's compute_row arithmetic, verbatim."""
    benchmark_receive = amount_sent * benchmark_rate
    implicit_cost = benchmark_receive - amount_received
    cost_pct = implicit_cost / benchmark_receive * 100
    return cost_pct


def cost_pct_fee_on_top(amount_sent: float, amount_received: float, benchmark_rate: float,
                        fee_in_destination_currency: float) -> float:
    """Total cost when the fee is charged on top of amount_sent (METHODOLOGY §2.2, v0.16): the
    fee, already converted to destination-currency units, is added to the implicit cost; the
    denominator stays the amount sent at the benchmark rate."""
    benchmark_receive = amount_sent * benchmark_rate
    implicit_cost = benchmark_receive - amount_received + fee_in_destination_currency
    return implicit_cost / benchmark_receive * 100


def _is_false(v) -> bool:
    """amount_sent_includes_fee is false only when stated: a real False, or the store's 'false'."""
    return v is False or (isinstance(v, str) and v.strip().lower() == "false")


@dataclass
class CostResult:
    observation_id: str
    cost_pct: float | None
    cost_status: str
    cost_reason: str
    benchmark_source: str | None = None
    benchmark_rate: float | None = None
    benchmark_observation_id: str | None = None
    benchmark_source_date: str | None = None
    benchmark_is_carried_forward: bool | None = None
    benchmark_age_days: int | None = None
    benchmark_match_basis: str | None = None      # "time" | "date" (Round 9)
    benchmark_available_from: str | None = None   # time basis: when the matched rate counts as published
    # METHODOLOGY v0.14 section 2.3: the matched benchmark row's own benchmark_quality_flag, copied
    # as stored (True flagged, False checked and clean, None not checked). It never changes
    # cost_pct or cost_status: a flagged benchmark still gives a computed cost, with this beside it.
    benchmark_quality_flag: bool | None = None


def benchmark_flags(df: pd.DataFrame) -> dict:
    """observation_id -> benchmark_quality_flag for every benchmark row in a store frame (all
    cells strings). Rows from before schema v0.7 have no such column or an empty cell: None."""
    if "benchmark_quality_flag" not in df.columns:
        return {}
    b = df[df["connector_id"].fillna("").str.startswith("benchmarks.")]
    conv = {"true": True, "false": False}
    return {oid: conv.get(str(v).strip().lower()) for oid, v in zip(b["observation_id"], b["benchmark_quality_flag"])}


def _blank(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or (isinstance(v, str) and v.strip() == "")


def compute_for_observation(
    row: dict, published_rates: dict, *, carry_forward: bool = True, benchmark_source: str = BENCHMARK_SOURCE,
    match: str = "time", publications: dict | None = None,
) -> CostResult:
    """published_rates is the date-basis lookup and `publications` the time-basis lookup, both
    for `benchmark_source` only (the row's own corridor's benchmark); compute_for_store()
    chooses them by destination currency. A time-basis row needs `publications`."""
    if match not in MATCH_RULES:
        raise ValueError(f"match must be one of {MATCH_RULES}, got {match!r}")
    oid = row.get("observation_id", "")
    bname = BENCHMARK_NAMES.get(benchmark_source, benchmark_source)

    def no(status: str, conflict: bool = False) -> CostResult:
        reason = REASONS[status]
        if status == "no_benchmark":
            reason = (CONFLICT_REASON.format(bname=bname) if conflict
                      else f"No {bname} rate for this date and origin currency.")
        return CostResult(oid, None, status, reason)

    if row.get("availability_status") != "observed":
        return no("not_observed")
    if _blank(row.get("amount_received")):
        return no("amount_received_missing")
    if _blank(row.get("fee")):
        return no("fee_unknown")
    fee_on_top = _is_false(row.get("amount_sent_includes_fee"))
    if fee_on_top:
        fee_cur = "" if _blank(row.get("fee_currency")) else str(row["fee_currency"]).strip().upper()
        if fee_cur not in (str(row.get("origin_currency", "")).upper(), str(row.get("destination_currency", "")).upper()):
            return no("fee_currency_unknown")

    collected = datetime.fromisoformat(str(row["collected_at"]).replace("Z", "+00:00"))
    basis = "date" if (match == "utc-date" or row.get("connector_id") in DATE_ONLY_CONNECTORS) else "time"
    if basis == "date":
        res = resolve_benchmark_rate(collected.date(), row["origin_currency"], published_rates)
    else:
        if publications is None:
            raise ValueError("time-basis matching needs the publications lookup")
        res = resolve_benchmark_rate(collected, row["origin_currency"], publications,
                                     publisher_tz=PUBLISHER_TZ[benchmark_source])
    if res is None or (res.is_carried_forward and not carry_forward):
        conflict = (res is None and basis == "time"
                    and is_conflict_at(collected, row["origin_currency"], publications,
                                       publisher_tz=PUBLISHER_TZ[benchmark_source]))
        return no("no_benchmark", conflict)

    if fee_on_top:
        fee = float(row["fee"])
        fee_dest = fee if fee_cur == str(row["destination_currency"]).upper() else fee * res.rate
        value = cost_pct_fee_on_top(float(row["amount_sent"]), float(row["amount_received"]), res.rate, fee_dest)
    else:
        value = cost_pct_value(float(row["amount_sent"]), float(row["amount_received"]), res.rate)
    reason = (REASONS["computed"] if benchmark_source == BENCHMARK_SOURCE
              else f"Computed against the {bname} benchmark (METHODOLOGY §2.2).")
    if fee_on_top:
        reason += FEE_ON_TOP_NOTE
    return CostResult(
        oid, value, "computed", reason,
        benchmark_source=benchmark_source,
        benchmark_rate=res.rate,
        benchmark_observation_id=res.source_observation_id,
        benchmark_source_date=res.source_date.isoformat(),
        benchmark_is_carried_forward=res.is_carried_forward,
        benchmark_age_days=res.age_days,
        benchmark_match_basis=basis,
        benchmark_available_from=res.available_from.isoformat() if res.available_from else None,
    )


def compute_for_store(store_dir: Path = STORE_DIR, *, carry_forward: bool = True, match: str = "time") -> pd.DataFrame:
    """One result per provider observation in the store (benchmark rows are excluded: a
    benchmark has no cost against itself)."""
    lookups = {bid: load_published_rates_from_store(provider_id=bid, store_dir=store_dir)
               for bid, _ in BENCHMARK_BY_DESTINATION.values()}
    pubs = {bid: load_published_rates_from_store(provider_id=bid, store_dir=store_dir, basis="time")
            for bid in lookups}
    frames = [pd.read_csv(p, dtype=str, keep_default_na=False, na_values=[""])
              for p in sorted(store_dir.glob("*.csv"))]
    df = pd.concat(frames, ignore_index=True)
    providers = df[~df["provider_id"].isin(list(lookups))
                   & ~df["connector_id"].fillna("").str.startswith("benchmarks.")]
    flags = benchmark_flags(df)
    rows = []
    for r in providers.to_dict("records"):
        dest = r.get("destination_currency")
        if dest not in BENCHMARK_BY_DESTINATION:
            res = compute_for_observation(r, {}, carry_forward=carry_forward, match=match, publications={})
            if res.cost_status == "no_benchmark":
                res.cost_reason = f"No benchmark is defined for destination currency {dest!r}."
            rows.append(asdict(res))
            continue
        bid = BENCHMARK_BY_DESTINATION[dest][0]
        res = compute_for_observation(r, lookups[bid], carry_forward=carry_forward,
                                      benchmark_source=bid, match=match, publications=pubs[bid])
        res.benchmark_quality_flag = flags.get(res.benchmark_observation_id)
        rows.append(asdict(res))
    out = pd.DataFrame(rows, columns=list(CostResult.__dataclass_fields__))
    out["benchmark_age_days"] = out["benchmark_age_days"].astype("Int64")  # whole days: "1", not "1.0"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--store-dir", default=str(STORE_DIR))
    ap.add_argument("--no-carry-forward", action="store_true",
                    help=f"same-date benchmark only (Round 4's join); default carries forward up to {MAX_CARRY_FORWARD_DAYS} days, flagged")
    ap.add_argument("--match", choices=MATCH_RULES, default="time",
                    help="time (default, METHODOLOGY v0.11): latest benchmark published at or before the quote; "
                         "utc-date: the pre-Round 9 rule, for comparison only")
    args = ap.parse_args(argv)
    out = compute_for_store(Path(args.store_dir), carry_forward=not args.no_carry_forward, match=args.match)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    print(f"normalise.reference.cost: {len(out)} rows -> {args.out}; "
          f"{out['cost_status'].value_counts().to_dict()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
