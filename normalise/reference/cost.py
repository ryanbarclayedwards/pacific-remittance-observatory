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
   Reserve Bank of Tonga, FJD against the Reserve Bank of Fiji. A destination with no defined
   benchmark is `no_benchmark`; another corridor's benchmark is never substituted (CLAUDE.md
   §6.5).
2. **The benchmark join**, through Round 6's `collect.benchmark_lookup.resolve_benchmark_rate()`.
   With `carry_forward=False` it matches the same date only, which is exactly Round 4's join
   (date of `collected_at`, origin currency). With `carry_forward=True` (the default; CLAUDE.md
   §1.1's benchmark exception, METHODOLOGY §2.3), a weekend or holiday row uses the last
   published business-day rate and says so: `benchmark_is_carried_forward` and
   `benchmark_age_days` travel with every result, so no output can show a carried-forward
   figure without its flag.

Derived figures are never written to store/ (schema policy). The CLI writes them to a file the
caller names -- the website build writes `site/_data/cost.csv`.

    python -m normalise.reference.cost --out site/_data/cost.csv [--no-carry-forward]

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
}
BENCHMARK_NAMES = dict(BENCHMARK_BY_DESTINATION.values())

REASONS = {
    "computed": "Computed against the NRBT benchmark (METHODOLOGY §2.2).",
    "not_observed": "Not a price observation (availability_status is not 'observed').",
    "amount_received_missing": "Amount received was not recorded.",
    "fee_unknown": (
        "The source did not state a fee, so total cost cannot be closed: the formula only "
        "captures a fee deducted before the amount received."
    ),
    "no_benchmark": "No National Reserve Bank of Tonga rate for this date and origin currency.",
}


def cost_pct_value(amount_sent: float, amount_received: float, benchmark_rate: float) -> float:
    """Round 4 Task C's compute_row arithmetic, verbatim."""
    benchmark_receive = amount_sent * benchmark_rate
    implicit_cost = benchmark_receive - amount_received
    cost_pct = implicit_cost / benchmark_receive * 100
    return cost_pct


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


def _blank(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or (isinstance(v, str) and v.strip() == "")


def compute_for_observation(
    row: dict, published_rates: dict, *, carry_forward: bool = True, benchmark_source: str = BENCHMARK_SOURCE,
) -> CostResult:
    """published_rates is the lookup for `benchmark_source` only (the row's own corridor's
    benchmark); compute_for_store() chooses it by destination currency."""
    oid = row.get("observation_id", "")
    bname = BENCHMARK_NAMES.get(benchmark_source, benchmark_source)

    def no(status: str) -> CostResult:
        reason = REASONS[status]
        if status == "no_benchmark":
            reason = f"No {bname} rate for this date and origin currency."
        return CostResult(oid, None, status, reason)

    if row.get("availability_status") != "observed":
        return no("not_observed")
    if _blank(row.get("amount_received")):
        return no("amount_received_missing")
    if _blank(row.get("fee")):
        return no("fee_unknown")

    target = datetime.fromisoformat(str(row["collected_at"]).replace("Z", "+00:00")).date()
    res = resolve_benchmark_rate(target, row["origin_currency"], published_rates)
    if res is None or (res.is_carried_forward and not carry_forward):
        return no("no_benchmark")

    value = cost_pct_value(float(row["amount_sent"]), float(row["amount_received"]), res.rate)
    reason = (REASONS["computed"] if benchmark_source == BENCHMARK_SOURCE
              else f"Computed against the {bname} benchmark (METHODOLOGY §2.2).")
    return CostResult(
        oid, value, "computed", reason,
        benchmark_source=benchmark_source,
        benchmark_rate=res.rate,
        benchmark_observation_id=res.source_observation_id,
        benchmark_source_date=res.source_date.isoformat(),
        benchmark_is_carried_forward=res.is_carried_forward,
        benchmark_age_days=res.age_days,
    )


def compute_for_store(store_dir: Path = STORE_DIR, *, carry_forward: bool = True) -> pd.DataFrame:
    """One result per provider observation in the store (benchmark rows are excluded: a
    benchmark has no cost against itself)."""
    lookups = {bid: load_published_rates_from_store(provider_id=bid, store_dir=store_dir)
               for bid, _ in BENCHMARK_BY_DESTINATION.values()}
    frames = [pd.read_csv(p, dtype=str, keep_default_na=False, na_values=[""])
              for p in sorted(store_dir.glob("*.csv"))]
    df = pd.concat(frames, ignore_index=True)
    providers = df[~df["provider_id"].isin(list(lookups))
                   & ~df["connector_id"].fillna("").str.startswith("benchmarks.")]
    rows = []
    for r in providers.to_dict("records"):
        dest = r.get("destination_currency")
        if dest not in BENCHMARK_BY_DESTINATION:
            res = compute_for_observation(r, {}, carry_forward=carry_forward)
            if res.cost_status == "no_benchmark":
                res.cost_reason = f"No benchmark is defined for destination currency {dest!r}."
            rows.append(asdict(res))
            continue
        bid = BENCHMARK_BY_DESTINATION[dest][0]
        rows.append(asdict(compute_for_observation(r, lookups[bid], carry_forward=carry_forward,
                                                   benchmark_source=bid)))
    return pd.DataFrame(rows, columns=list(CostResult.__dataclass_fields__))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--store-dir", default=str(STORE_DIR))
    ap.add_argument("--no-carry-forward", action="store_true",
                    help=f"same-date benchmark only (Round 4's join); default carries forward up to {MAX_CARRY_FORWARD_DAYS} days, flagged")
    args = ap.parse_args(argv)
    out = compute_for_store(Path(args.store_dir), carry_forward=not args.no_carry_forward)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    print(f"normalise.reference.cost: {len(out)} rows -> {args.out}; "
          f"{out['cost_status'].value_counts().to_dict()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
