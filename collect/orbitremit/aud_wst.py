"""OrbitRemit AUD -> WST (Tier 2, public_quote). Round 11, scratch/round-11/.

Thin wrapper: the parser and row builder are in collect/orbitremit/corridor.py. Benchmark:
Central Bank of Samoa (collect/benchmarks/cbs/connector.py), never another country's bank
(CLAUDE.md §6.5). Built only after that benchmark was observed from GitHub Actions (run
49564323457, 2026-12-15). Triage: scratch/round-11/triage/report.md §3. The country page's fee
statement (https://www.orbitremit.com/samoa, "$2 per transaction") is recorded verbatim and
never applied as the fee (CLAIMS I5, I6).
"""
from __future__ import annotations

from collect.orbitremit.corridor import PROVIDER_ID, PROVIDER_NAME_RAW, Corridor, run_corridor

SOURCE_URL = "https://www.orbitremit.com/currency-converter/aud-to-wst"
CONNECTOR_ID = "orbitremit.aud_wst"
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
    error_amount_sent=500.0,
)

__all__ = ["PROVIDER_ID", "PROVIDER_NAME_RAW", "SOURCE_URL", "CONNECTOR_ID",
           "CONNECTOR_VERSION", "METHODOLOGY_VERSION", "CORRIDOR", "run"]


def run(collection_run_id: str) -> list[dict]:
    return run_corridor(CORRIDOR, collection_run_id)
