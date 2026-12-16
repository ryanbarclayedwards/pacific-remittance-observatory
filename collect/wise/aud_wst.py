"""Wise AUD -> WST (Tier 2, public_quote). Round 11, scratch/round-11/.

Thin wrapper: the parser and row builder are in collect/wise/corridor.py, which reads Wise's own
quote at 1,000 units only and never the other firms' quotes on the same page. Benchmark:
Central Bank of Samoa (collect/benchmarks/cbs/connector.py), never another country's bank.
Built only after that benchmark was observed from GitHub Actions (run 49564323457).
"""
from __future__ import annotations

from collect.wise.corridor import PROVIDER_ID, PROVIDER_NAME_RAW, Corridor, run_corridor

SOURCE_URL = "https://wise.com/au/currency-converter/aud-to-wst-rate"
CONNECTOR_ID = "wise.aud_wst"
CONNECTOR_VERSION = "0.1.0"
METHODOLOGY_VERSION = "0.13"

CORRIDOR = Corridor(
    connector_id=CONNECTOR_ID,
    connector_version=CONNECTOR_VERSION,
    methodology_version=METHODOLOGY_VERSION,
    source_url=SOURCE_URL,
    origin_country_iso3="AUS",
    origin_currency="AUD",
    destination_country_iso3="WSM",
    destination_currency="WST",
)

__all__ = ["PROVIDER_ID", "PROVIDER_NAME_RAW", "SOURCE_URL", "CONNECTOR_ID",
           "CONNECTOR_VERSION", "METHODOLOGY_VERSION", "CORRIDOR", "run"]


def run(collection_run_id: str) -> list[dict]:
    return run_corridor(CORRIDOR, collection_run_id)
