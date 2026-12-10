"""OrbitRemit AUD -> FJD (Tier 2, public_quote). Round 8, reports/08-expansion.md.

Thin wrapper: the parser and row builder are in collect/orbitremit/corridor.py. Benchmark:
Reserve Bank of Fiji (collect/benchmarks/rbf/connector.py), never NRBT (CLAUDE.md §6.5).
"""
from __future__ import annotations

from collect.orbitremit.corridor import PROVIDER_ID, PROVIDER_NAME_RAW, Corridor, run_corridor

SOURCE_URL = "https://www.orbitremit.com/currency-converter/aud-to-fjd"
CONNECTOR_ID = "orbitremit.aud_fjd"
CONNECTOR_VERSION = "0.2.0"  # 0.2.0 (Round 9): records the country page's fee statement
METHODOLOGY_VERSION = "0.12"

CORRIDOR = Corridor(
    connector_id=CONNECTOR_ID,
    connector_version=CONNECTOR_VERSION,
    methodology_version=METHODOLOGY_VERSION,
    source_url=SOURCE_URL,
    origin_country_iso3="AUS",
    origin_currency="AUD",
    destination_country_iso3="FJI",
    destination_currency="FJD",
    error_amount_sent=500.0,
)

__all__ = ["PROVIDER_ID", "PROVIDER_NAME_RAW", "SOURCE_URL", "CONNECTOR_ID",
           "CONNECTOR_VERSION", "METHODOLOGY_VERSION", "CORRIDOR", "run"]


def run(collection_run_id: str) -> list[dict]:
    return run_corridor(CORRIDOR, collection_run_id)
