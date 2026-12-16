"""Round 11 report helper (evidence only; not part of the collector or the site).

    .venv/bin/python scratch/round-11/cost_table.py <collection_run_id> > <out.md>

For one collection run: every observed provider row at 500 and 1,000 units, with the reference
implementation's cost (normalise.reference.cost, match=time, carry_forward=True) and, for
OrbitRemit, the labelled new-customer scenario (normalise.reference.scenarios). Nothing is
written to store/. One day's figures, not a ranking: rows are ordered by destination, origin,
provider and amount, never by cost.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from normalise.reference import cost, scenarios  # noqa: E402

AMOUNTS = (500.0, 1000.0)
PLACE = {"FJD": "Fiji", "TOP": "Tonga", "WST": "Samoa"}
METHOD = {"public_quote": "quote from the provider's page",
          "client_api": "reconstructed from public rate feed and fees",
          "published_tariff": "reconstructed from published rate table"}


def main(run_id: str) -> int:
    store = ROOT / "store" / "observations"
    obs = pd.concat([pd.read_csv(p, dtype=str) for p in sorted(store.glob("*.csv"))], ignore_index=True)
    rows = obs[(obs.collection_run_id == run_id) & (obs.availability_status == "observed")
               & ~obs.connector_id.str.startswith("benchmarks.")].copy()
    rows["amt"] = rows.amount_sent.astype(float)
    rows = rows[rows.amt.isin(AMOUNTS)]
    c = cost.compute_for_store(store).set_index("observation_id")
    s = scenarios.compute_scenarios(store)
    s = s.set_index("observation_id") if not s.empty else s
    errs = obs[(obs.collection_run_id == run_id) & (obs.availability_status != "observed")]
    print(f"Run `{run_id}`. Observed provider rows at 500 and 1,000 units only.\n")
    print("| Destination | From | Provider | How the price was obtained | Sent | Received | Fee | Cost | Scenario cost (labelled) | Benchmark (its date, age) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    rows = rows.sort_values(["destination_currency", "origin_currency", "provider_name_raw", "amt"])
    for _, r in rows.iterrows():
        k = c.loc[r.observation_id]
        cst = f"{float(k.cost_pct):.2f}%" if k.cost_status == "computed" else f"not computed (`{k.cost_status}`)"
        scen = "—"
        if not s.empty and r.observation_id in s.index:
            q = s.loc[r.observation_id]
            scen = (f"{float(q.cost_pct):.2f}% (new customer, first transfer, fee 0; {q.rate_basis})"
                    if q.cost_status == "computed" else f"not computed (`{q.cost_status}`)")
        b = k if isinstance(k.benchmark_source_date, str) else (
            s.loc[r.observation_id] if not s.empty and r.observation_id in s.index else None)
        bench = "—"
        if b is not None and isinstance(b.benchmark_source_date, str):
            age = int(float(b.benchmark_age_days)) if str(b.benchmark_age_days) not in ("", "nan") else 0
            bench = (f"{str(b.benchmark_source).upper()} {b.benchmark_source_date}, "
                     + (f"{age} day{'s' if age != 1 else ''} old (flagged)" if str(b.benchmark_is_carried_forward) == "True" else "same day"))
        fee = f"{float(r.fee):g}" if isinstance(r.fee, str) and r.fee != "" else "not stated"
        print(f"| {PLACE.get(r.destination_currency, r.destination_currency)} ({r.destination_currency}) | {r.origin_currency} | "
              f"{r.provider_name_raw} | {METHOD.get(r.collection_method, r.collection_method)} | {r.amt:,.0f} | "
              f"{float(r.amount_received):,.2f} | {fee} | {cst} | {scen} | {bench} |")
    print(f"\nRows not observed in this run: {len(errs)}"
          + ("".join(f"\n- `{e.connector_id}` {e.origin_currency}->{e.destination_currency}: "
                     f"{e.availability_status}, {str(e.status_detail)[:160]}" for _, e in errs.iterrows())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
