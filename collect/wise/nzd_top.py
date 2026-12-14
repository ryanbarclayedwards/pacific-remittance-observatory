"""Wise NZD -> TOP (Tier 2, public_quote). Round 10, scratch/round-10/plan.md.

Thin wrapper: the parser and row builder are in collect/wise/corridor.py, which reads Wise's own
quote at 1,000 units only and never the other firms' quotes on the same page. Benchmark:
National Reserve Bank of Tonga, NZD (collect/benchmarks/nrbt/connector.py).
"""
from __future__ import annotations

from collect.wise.corridor import PROVIDER_ID, PROVIDER_NAME_RAW, Corridor, run_corridor

SOURCE_URL = "https://wise.com/nz/currency-converter/nzd-to-top-rate"
CONNECTOR_ID = "wise.nzd_top"
CONNECTOR_VERSION = "0.1.1"  # 0.1.1: status_detail states the served page's canonical (US-locale) URL
METHODOLOGY_VERSION = "0.13"

CORRIDOR = Corridor(
    connector_id=CONNECTOR_ID,
    connector_version=CONNECTOR_VERSION,
    methodology_version=METHODOLOGY_VERSION,
    source_url=SOURCE_URL,
    origin_country_iso3="NZL",
    origin_currency="NZD",
    destination_country_iso3="TON",
    destination_currency="TOP",
)

__all__ = ["PROVIDER_ID", "PROVIDER_NAME_RAW", "SOURCE_URL", "CONNECTOR_ID",
           "CONNECTOR_VERSION", "METHODOLOGY_VERSION", "CORRIDOR", "run"]


def run(collection_run_id: str) -> list[dict]:
    return run_corridor(CORRIDOR, collection_run_id)
