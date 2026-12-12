"""Round 9: cost_pct under the old (utc-date) and new (time) benchmark-matching rules, plus a
sensitivity check reading the 2023 audit's midnight-UTC dates as instants (which they are not)."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from normalise.reference import cost

OUT = Path(__file__).resolve().parent
old = cost.compute_for_store(match="utc-date").set_index("observation_id")
new = cost.compute_for_store(match="time").set_index("observation_id")
old.to_csv(OUT / "cost-old-utc-date.csv"); new.to_csv(OUT / "cost-new-time.csv")
both = old.join(new, suffixes=("_old", "_new"))
lines = [f"rows: {len(both)}",
         f"status old: {old.cost_status.value_counts().to_dict()}",
         f"status new: {new.cost_status.value_counts().to_dict()}",
         f"basis new: {new.benchmark_match_basis.value_counts(dropna=False).to_dict()}"]
st = both.cost_status_old != both.cost_status_new
lines.append(f"status changed: {int(st.sum())}")
c = both[(both.cost_status_old == "computed") & (both.cost_status_new == "computed")]
d = (c.cost_pct_new.astype(float) - c.cost_pct_old.astype(float))
ch = d.abs() > 1e-12
lines.append(f"computed under both: {len(c)}; cost_pct changed: {int(ch.sum())}")
if ch.any():
    lines.append(f"  change in pp: mean {d[ch].mean():+.4f}, min {d[ch].min():+.4f}, max {d[ch].max():+.4f}, mean |change| {d[ch].abs().mean():.4f}")
flag = (c.benchmark_is_carried_forward_old.astype(str) != c.benchmark_is_carried_forward_new.astype(str)) | \
       (c.benchmark_source_date_old != c.benchmark_source_date_new)
lines.append(f"benchmark date or carry-forward flag changed (computed under both): {int(flag.sum())}")
cols = ["cost_status_old", "cost_status_new", "cost_pct_old", "cost_pct_new", "benchmark_source_date_old",
        "benchmark_source_date_new", "benchmark_age_days_old", "benchmark_age_days_new", "benchmark_available_from_new"]
nonaudit = new[new.benchmark_match_basis == "time"].index
lines.append("\ntime-basis (non-audit) computed rows:")
lines.append(both.loc[nonaudit][cols][both.loc[nonaudit].cost_status_new == "computed"].to_string())
if st.any() or ch.any() or flag.any():
    lines.append("\nrows that changed:"); lines.append(both[st | both.index.isin(c.index[ch | flag])][cols].to_string())

# Sensitivity: the audit read as instants (wrong, for comparison only).
saved = cost.DATE_ONLY_CONNECTORS
cost.DATE_ONLY_CONNECTORS = set()
try:
    sens = cost.compute_for_store(match="time").set_index("observation_id")
finally:
    cost.DATE_ONLY_CONNECTORS = saved
a = new.join(sens, suffixes=("_n", "_s"))
a = a[a.benchmark_match_basis_n == "date"]
cc = a[(a.cost_status_n == "computed") & (a.cost_status_s == "computed")]
dd = cc.cost_pct_s.astype(float) - cc.cost_pct_n.astype(float)
lines.append(f"\nSENSITIVITY (audit midnight-UTC read as an instant; NOT the rule): audit rows {len(a)}; "
             f"status changed {int((a.cost_status_n != a.cost_status_s).sum())}; computed under both {len(cc)}; "
             f"cost_pct changed {int((dd.abs() > 1e-12).sum())}"
             + (f"; mean |change| {dd[dd.abs() > 1e-12].abs().mean():.4f} pp, max |change| {dd.abs().max():.4f} pp" if (dd.abs() > 1e-12).any() else ""))
(OUT / "cost-compare.txt").write_text("\n".join(lines) + "\n")
