"""One combined download for the Data page: every stored observation with its cost joined.

Round 13 (scratch/round-13/plan-site-pre-publication.md, approved 2026-12-19). Run by
site/prep.sh after the reference cost: `python site/build_combined.py <repo root> <out dir>`.

Writes <out dir>/observations-with-costs.csv and .dta (Stata 14 format, version 118, with a
variable label on every variable from docs/DATA-DICTIONARY.csv). Nothing is computed here: rows
come byte-for-byte from the store (every row, in file order), and the cost columns come from
the reference implementation's cost.csv, left-joined on observation_id and renamed with a cost_
prefix (empty where no cost exists). Value labels are left for the first release (maintainer
decision, 2026-12-19).
"""
import csv
import glob
import json
import sys
from pathlib import Path

import pandas as pd

COST_RENAME = {
    "cost_pct": "cost_pct",
    "cost_status": "cost_status",
    "cost_reason": "cost_reason",
    "benchmark_source": "cost_bench_source",
    "benchmark_rate": "cost_bench_rate",
    "benchmark_observation_id": "cost_bench_obs_id",
    "benchmark_source_date": "cost_bench_date",
    "benchmark_is_carried_forward": "cost_bench_carried_fwd",
    "benchmark_age_days": "cost_bench_age_days",
    "benchmark_match_basis": "cost_bench_match_basis",
    "benchmark_available_from": "cost_bench_avail_from",
    "benchmark_quality_flag": "cost_bench_quality_flag",
}
NUMERIC_COST = {"cost_pct", "cost_bench_rate", "cost_bench_age_days"}


def main(root, out):
    root, out = Path(root), Path(out)
    files = sorted(glob.glob(str(root / "store" / "observations" / "*.csv")))
    obs = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in files], ignore_index=True)
    cost = pd.read_csv(out / "cost.csv", dtype=str, keep_default_na=False)
    missing = set(COST_RENAME) - set(cost.columns)
    if missing:
        sys.exit(f"build_combined: cost.csv lacks {sorted(missing)}")
    cost = cost[["observation_id", *COST_RENAME]].rename(columns=COST_RENAME)
    if cost.observation_id.duplicated().any():
        sys.exit("build_combined: duplicate observation_id in cost.csv")
    df = obs.merge(cost, on="observation_id", how="left", validate="many_to_one").fillna("")
    if len(df) != len(obs):
        sys.exit("build_combined: row count changed in the join")
    df.to_csv(out / "observations-with-costs.csv", index=False, quoting=csv.QUOTE_MINIMAL)

    # Stata: numeric schema fields as doubles (empty -> missing); everything else as strings.
    with open(root / "docs" / "DATA-DICTIONARY.csv", newline="") as f:
        labels = {r["field"]: r["label"] for r in csv.DictReader(f)}
    unlabelled = [c for c in df.columns if c not in labels]
    if unlabelled:
        sys.exit(f"build_combined: no label in docs/DATA-DICTIONARY.csv for {unlabelled}")
    schema = json.loads((root / "schema" / "observation.schema.json").read_text())
    numeric = {k for k, p in schema["properties"].items()
               if {"number", "integer"} & set([p.get("type")] if isinstance(p.get("type"), str) else p.get("type", []))}
    numeric |= NUMERIC_COST
    dta = df.copy()
    for c in dta.columns:
        if c in numeric:
            dta[c] = pd.to_numeric(dta[c].replace("", None), errors="raise").astype("float64")
    strl = [c for c in dta.columns if c not in numeric and dta[c].str.len().max() > 244]
    dta.to_stata(out / "observations-with-costs.dta", write_index=False, version=118,
                 variable_labels={c: labels[c] for c in dta.columns}, convert_strl=strl,
                 data_label="Pacific Remittance Observatory: observations with costs")
    print(f"build_combined: {len(df)} rows, {df.shape[1]} columns; "
          f"{(df.cost_status == 'computed').sum()} with a computed cost; strL: {strl}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
