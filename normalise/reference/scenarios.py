"""Labelled price scenarios derived from stored rows plus archived evidence (Round 9,
reports/09-fees-timing.md; maintainer decision 2026-12-11).

A scenario is **derived, never an observation**: nothing here is written to store/. It pairs a
stored quote with a fee the provider's own archived page states for a named kind of customer,
and computes total cost for that customer only. It is never "the provider's cost", and the
site shows it under its label, beside other providers, never merged with them.

Built:

- **`new_customer_first_transfer` (OrbitRemit).** The converter's rates are new-customer
  rates: promotional on the first $500 (in the currency sent), blended with the standard rate
  above that, as OrbitRemit's promo terms say ("We will display an Effective Rate for
  transfers above the Promo Rate Cap"). The country page states "First transfer is
  fee-free: The fee-free promotion is valid on your first transfer only and applies when you
  pay via bank transfer or PayID." So: the stored rate, fee 0, for a new customer's first
  transfer paid by bank transfer or PayID. Built only for rows that carry an archived fee
  statement (connector versions from Round 9), and only where that archived page still
  contains the fee-free sentence and the converter page states its rates are promotional.
  It is never applied to earlier rows.

Not built:

- **Returning customer (OrbitRemit).** The maintainer approved it only if OrbitRemit's pages
  say the table shows the rate a returning customer pays. They do not. Above the cap the
  table shows a blend for new customers, not the standard rate. No page says what rate a
  returning customer gets, and the "$4 per transaction" does not say which currency or
  payment method it covers. See RETURNING_CUSTOMER_NOT_BUILT, which the site repeats.

    python -m normalise.reference.scenarios --out site/_data/scenarios.csv
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from collect.archive import read_archived_body
from collect.benchmark_lookup import load_published_rates_from_store
from collect.orbitremit.corridor import parse_promotion
from collect.orbitremit.fee_statement import COUNTRY_PAGES, FIRST_TRANSFER_SENTENCE_RE, parse_fee_statement
from normalise.reference.cost import BENCHMARK_BY_DESTINATION, STORE_DIR, benchmark_flags, compute_for_observation

REPO_ROOT = Path(__file__).resolve().parents[2]

NEW_CUSTOMER = "new_customer_first_transfer"
NEW_CUSTOMER_LABEL = "New customer, first transfer, paid by bank transfer or PayID"
RETURNING_CUSTOMER_NOT_BUILT = (
    "A returning-customer price is not shown. OrbitRemit's pages do not say what exchange rate a "
    "returning customer gets: its converter table shows new-customer rates (\"The promotional rates "
    "displayed above apply to new customers only.\"), and above the $500 cap its terms say it shows a "
    "blend: \"We will display an Effective Rate for transfers above the Promo Rate Cap\", \"the blended "
    "average of the Promo Rate (applied to the first $500 AUD/NZD) and the Standard Rate (applied to the "
    "remaining amount)\". The stated \"$4 per transaction\" (Tonga) or \"$1\" (Fiji) cannot be paired "
    "with a rate the page does not publish."
)


@dataclass
class ScenarioResult:
    observation_id: str
    scenario: str
    scenario_label: str
    provider_id: str
    origin_currency: str
    destination_currency: str
    amount_sent: float
    amount_received: float
    collected_at: str
    rate_basis: str            # "promotional" | "blended promotional and standard"
    fee_assumed: float
    fee_currency: str
    fee_basis: str             # the archived sentence the fee rests on, verbatim
    fee_evidence_sha256: str
    cost_pct: float | None
    cost_status: str
    cost_reason: str
    benchmark_source: str | None = None
    benchmark_rate: float | None = None
    benchmark_source_date: str | None = None
    benchmark_is_carried_forward: bool | None = None
    benchmark_age_days: int | None = None
    benchmark_match_basis: str | None = None
    benchmark_available_from: str | None = None
    benchmark_quality_flag: bool | None = None  # the matched benchmark row's flag, as stored (METHODOLOGY v0.14 §2.3)


def _blank(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == ""


def new_customer_scenario(row: dict, lookups: dict, pubs: dict, repo_root: Path = REPO_ROOT,
                          flags: dict | None = None) -> ScenarioResult | None:
    """None when the row does not qualify (not OrbitRemit, not observed, no archived fee
    statement, or the archived evidence does not support the scenario)."""
    if row.get("provider_id") != "orbitremit" or row.get("availability_status") != "observed":
        return None
    if _blank(row.get("fee_statement_raw_payload_path")) or _blank(row.get("raw_payload_path")):
        return None
    if str(row.get("rate_is_promotional")).strip().lower() != "true":
        return None
    dst = row["destination_currency"]
    if dst not in COUNTRY_PAGES or dst not in BENCHMARK_BY_DESTINATION:
        return None
    country_page = read_archived_body(repo_root / row["fee_statement_raw_payload_path"])
    if parse_fee_statement(country_page, COUNTRY_PAGES[dst][1]) is None:
        return None
    m = FIRST_TRANSFER_SENTENCE_RE.search(country_page)
    if not m or "bank transfer or PayID" not in m.group(1):
        return None
    stated, cap = parse_promotion(read_archived_body(repo_root / row["raw_payload_path"]))
    if not stated or cap is None:
        return None
    amount_sent = float(row["amount_sent"])
    basis = "promotional" if amount_sent <= cap else "blended promotional and standard"

    bid = BENCHMARK_BY_DESTINATION[dst][0]
    derived = {**row, "fee": "0"}  # the scenario's fee; the stored row is untouched
    c = compute_for_observation(derived, lookups[bid], benchmark_source=bid, match="time", publications=pubs[bid])
    return ScenarioResult(
        observation_id=row["observation_id"], scenario=NEW_CUSTOMER, scenario_label=NEW_CUSTOMER_LABEL,
        provider_id=row["provider_id"], origin_currency=row["origin_currency"], destination_currency=dst,
        amount_sent=amount_sent, amount_received=float(row["amount_received"]), collected_at=row["collected_at"],
        rate_basis=basis, fee_assumed=0.0, fee_currency=row["origin_currency"],
        fee_basis=f"First transfer is fee-free: {m.group(1)}",
        fee_evidence_sha256=row["fee_statement_raw_payload_sha256"],
        cost_pct=c.cost_pct, cost_status=c.cost_status, cost_reason=c.cost_reason,
        benchmark_source=c.benchmark_source, benchmark_rate=c.benchmark_rate,
        benchmark_source_date=c.benchmark_source_date, benchmark_is_carried_forward=c.benchmark_is_carried_forward,
        benchmark_age_days=c.benchmark_age_days, benchmark_match_basis=c.benchmark_match_basis,
        benchmark_available_from=c.benchmark_available_from,
        benchmark_quality_flag=(flags or {}).get(c.benchmark_observation_id),
    )


def compute_scenarios(store_dir: Path = STORE_DIR, repo_root: Path = REPO_ROOT) -> pd.DataFrame:
    bids = [b for b, _ in BENCHMARK_BY_DESTINATION.values()]
    lookups = {b: load_published_rates_from_store(provider_id=b, store_dir=store_dir) for b in bids}
    pubs = {b: load_published_rates_from_store(provider_id=b, store_dir=store_dir, basis="time") for b in bids}
    frames = [pd.read_csv(p, dtype=str, keep_default_na=False, na_values=[""]) for p in sorted(store_dir.glob("*.csv"))]
    df = pd.concat(frames, ignore_index=True)
    if "fee_statement_raw_payload_path" not in df.columns:
        return pd.DataFrame(columns=list(ScenarioResult.__dataclass_fields__))
    flags = benchmark_flags(df)
    out = []
    for r in df[df["provider_id"] == "orbitremit"].to_dict("records"):
        res = new_customer_scenario(r, lookups, pubs, repo_root, flags)
        if res is not None:
            out.append(asdict(res))
    df_out = pd.DataFrame(out, columns=list(ScenarioResult.__dataclass_fields__))
    df_out["benchmark_age_days"] = df_out["benchmark_age_days"].astype("Int64")  # whole days
    return df_out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--store-dir", default=str(STORE_DIR))
    args = ap.parse_args(argv)
    out = compute_scenarios(Path(args.store_dir))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    print(f"normalise.reference.scenarios: {len(out)} rows -> {args.out}; "
          f"{out['cost_status'].value_counts().to_dict() if len(out) else {}}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
