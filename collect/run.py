"""python -m collect.run --all

Connector registry and CLI, matching the entrypoint .github/workflows/collect.yml expects.

Round 7 (reports/07-site.md §3.5): connectors are now imported *inside* the per-connector
guard, not at module level. Until then, `from selectolax.parser import HTMLParser` failing in
one connector (selectolax 1.0.0, 2026-10-03) took the whole collector down before any fetch,
including connectors that never used selectolax, and wrote nothing at all -- no observation,
no error row, no archive file -- for 66 days. Now a connector that cannot be imported, or
that raises, is recorded like any other failure: an archived artefact holding the traceback,
and an `availability_status = "error"` row that traces to it (CLAUDE.md section 1.2).

The static metadata in CONNECTORS exists so that an error row can still be written when the
connector's own module cannot even be imported. tests/test_run.py checks it stays identical
to each module's own constants.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
import traceback
import uuid
from datetime import datetime, timezone

from collect import archive as archive_mod
from collect.store import append_observations

# Adding a connector here is a deliberate decision, not a side effect of this file's structure.
# "error_row" holds the fields an error row needs that cannot come from the failed module:
# the same corridor and placeholder amount_sent the connector's own error_observation() uses.
CONNECTORS: dict[str, dict] = {
    "benchmarks.nrbt": {
        "module": "collect.benchmarks.nrbt.connector",
        "provider_slug": "nrbt",
        "error_row": {
            "source_url": "https://www.reservebank.to/index.php/financial-system/financial-markets/exchange-rates",
            "connector_version": "0.3.0",
            "methodology_version": "0.14",
            "collection_method": "published_tariff",
            "origin_country_iso3": "NZL",
            "origin_currency": "NZD",
            "destination_country_iso3": "TON",
            "destination_currency": "TOP",
            "amount_sent": 1.0,
            "provider_id": "nrbt",
            "provider_name_raw": "National Reserve Bank of Tonga",
        },
    },
    "orbitremit": {
        "module": "collect.orbitremit.connector",
        "provider_slug": "orbitremit",
        "error_row": {
            "source_url": "https://www.orbitremit.com/currency-converter/aud-to-top",
            "connector_version": "0.3.0",
            "methodology_version": "0.12",
            "collection_method": "public_quote",
            "origin_country_iso3": "AUS",
            "origin_currency": "AUD",
            "destination_country_iso3": "TON",
            "destination_currency": "TOP",
            "amount_sent": 500.0,
            "provider_id": "orbitremit",
            "provider_name_raw": "OrbitRemit",
        },
    },
    # Round 8 (reports/08-expansion.md).
    "benchmarks.rbf": {
        "module": "collect.benchmarks.rbf.connector",
        "provider_slug": "rbf",
        "error_row": {
            "source_url": "https://www.rbf.gov.fj/",
            "connector_version": "0.2.0",
            "methodology_version": "0.14",
            "collection_method": "published_tariff",
            "origin_country_iso3": "AUS",
            "origin_currency": "AUD",
            "destination_country_iso3": "FJI",
            "destination_currency": "FJD",
            "amount_sent": 1.0,
            "provider_id": "rbf",
            "provider_name_raw": "Reserve Bank of Fiji",
        },
    },
    # Round 11 (scratch/round-11/): the Samoa benchmark, built before any WST provider.
    "benchmarks.cbs": {
        "module": "collect.benchmarks.cbs.connector",
        "provider_slug": "cbs",
        "error_row": {
            "source_url": "https://www.cbs.gov.ws/daily-exchange-rates",
            "connector_version": "0.2.0",
            "methodology_version": "0.14",
            "collection_method": "published_tariff",
            "origin_country_iso3": "AUS",
            "origin_currency": "AUD",
            "destination_country_iso3": "WSM",
            "destination_currency": "WST",
            "amount_sent": 1.0,
            "provider_id": "cbs",
            "provider_name_raw": "Central Bank of Samoa",
        },
    },
    "orbitremit.aud_fjd": {
        "module": "collect.orbitremit.aud_fjd",
        "provider_slug": "orbitremit",
        "error_row": {
            "source_url": "https://www.orbitremit.com/currency-converter/aud-to-fjd",
            "connector_version": "0.2.0",
            "methodology_version": "0.12",
            "collection_method": "public_quote",
            "origin_country_iso3": "AUS",
            "origin_currency": "AUD",
            "destination_country_iso3": "FJI",
            "destination_currency": "FJD",
            "amount_sent": 500.0,
            "provider_id": "orbitremit",
            "provider_name_raw": "OrbitRemit",
        },
    },
    "orbitremit.nzd_top": {
        "module": "collect.orbitremit.nzd_top",
        "provider_slug": "orbitremit",
        "error_row": {
            "source_url": "https://www.orbitremit.com/currency-converter/nzd-to-top",
            "connector_version": "0.2.0",
            "methodology_version": "0.12",
            "collection_method": "public_quote",
            "origin_country_iso3": "NZL",
            "origin_currency": "NZD",
            "destination_country_iso3": "TON",
            "destination_currency": "TOP",
            "amount_sent": 500.0,
            "provider_id": "orbitremit",
            "provider_name_raw": "OrbitRemit",
        },
    },
    # Round 11: OrbitRemit Samoa, after benchmarks.cbs was observed from GitHub Actions.
    "orbitremit.aud_wst": {
        "module": "collect.orbitremit.aud_wst",
        "provider_slug": "orbitremit",
        "error_row": {
            "source_url": "https://www.orbitremit.com/currency-converter/aud-to-wst",
            "connector_version": "0.1.0",
            "methodology_version": "0.13",
            "collection_method": "public_quote",
            "origin_country_iso3": "AUS",
            "origin_currency": "AUD",
            "destination_country_iso3": "WSM",
            "destination_currency": "WST",
            "amount_sent": 500.0,
            "provider_id": "orbitremit",
            "provider_name_raw": "OrbitRemit",
        },
    },
    "orbitremit.nzd_wst": {
        "module": "collect.orbitremit.nzd_wst",
        "provider_slug": "orbitremit",
        "error_row": {
            "source_url": "https://www.orbitremit.com/currency-converter/nzd-to-wst",
            "connector_version": "0.1.0",
            "methodology_version": "0.13",
            "collection_method": "public_quote",
            "origin_country_iso3": "NZL",
            "origin_currency": "NZD",
            "destination_country_iso3": "WSM",
            "destination_currency": "WST",
            "amount_sent": 500.0,
            "provider_id": "orbitremit",
            "provider_name_raw": "OrbitRemit",
        },
    },
    "anz_au": {
        "module": "collect.anz_au.connector",
        "provider_slug": "anz-australia",
        "error_row": {
            "source_url": "https://www.anz.com/productdata/fxrates/fxrates.asp",
            "connector_version": "0.2.0",
            "methodology_version": "0.13",
            "collection_method": "client_api",
            "origin_country_iso3": "AUS",
            "origin_currency": "AUD",
            "destination_country_iso3": "FJI",
            "destination_currency": "FJD",
            "amount_sent": 200.0,
            "provider_id": "anz-australia",
            "provider_name_raw": "ANZ",
        },
    },
    "imex": {
        "module": "collect.imex.connector",
        "provider_slug": "imex",
        "error_row": {
            "source_url": "https://api.imexpacificmoney.com/api/currency_rates",
            "connector_version": "0.1.0",
            "methodology_version": "0.16",
            "collection_method": "client_api",
            "origin_country_iso3": "NZL",
            "origin_currency": "NZD",
            "destination_country_iso3": "TON",
            "destination_currency": "TOP",
            "amount_sent": 200.0,
            "provider_id": "imex",
            "provider_name_raw": "IMEX",
        },
    },
    "rocket_remit": {
        "module": "collect.rocket_remit.connector",
        "provider_slug": "rocket-remit",
        "error_row": {
            "source_url": "https://api.rocketremit.com/v3/remit/corridor/AU/TO",
            "connector_version": "0.1.0",
            "methodology_version": "0.16",
            "collection_method": "client_api",
            "origin_country_iso3": "AUS",
            "origin_currency": "AUD",
            "destination_country_iso3": "TON",
            "destination_currency": "TOP",
            "amount_sent": 200.0,
            "provider_id": "rocket-remit",
            "provider_name_raw": "Rocket Remit",
        },
    },
    # "bnz" (NZD->TOP, Tier 1 published_tariff, Round 8) was removed 2026-12-13: reclassified
    # to Tier 3, unobservable -- unreachable from cloud infrastructure (GitHub Actions), three
    # consecutive ReadTimeouts on 11-13 Dec 2026, issue #3; reachable from a residential
    # connection on 10 Dec 2026 (PROVIDERS.md, scratch/round-09/plan-bnz-tier3.md). Its code,
    # fixtures and golden tests are kept for the quarterly re-check and manual collection.
    # Do not re-add it from another network: that would be a way round a block (CLAUDE.md 1.5).
}

# Paused by the maintainer, 2026-12-27 (PROVIDERS.md; scratch/round-14/terms-review.md): Wise's
# Australian and New Zealand Customer Agreements, clause 8.2(c), prohibit using "any robot,
# spider, other automatic device, or manual process to monitor or copy our websites without our
# prior written permission". These connectors are not in CONNECTORS, so `--all` never runs them,
# no request is made to wise.com, and the health checks (collect/report_failures.py, which read
# CONNECTORS) do not treat the gap as a failure. Code, tests, stored rows and archive are kept.
# Re-adding one to CONNECTORS is a maintainer decision.
PAUSED: dict[str, dict] = {
    "wise.aud_fjd": {
        "module": "collect.wise.aud_fjd",
        "provider_slug": "wise",
        "error_row": {
            "source_url": "https://wise.com/au/currency-converter/aud-to-fjd-rate",
            "connector_version": "0.1.0",
            "methodology_version": "0.13",
            "collection_method": "public_quote",
            "origin_country_iso3": "AUS",
            "origin_currency": "AUD",
            "destination_country_iso3": "FJI",
            "destination_currency": "FJD",
            "amount_sent": 1000.0,
            "provider_id": "wise",
            "provider_name_raw": "Wise",
        },
    },
    "wise.nzd_top": {
        "module": "collect.wise.nzd_top",
        "provider_slug": "wise",
        "error_row": {
            "source_url": "https://wise.com/nz/currency-converter/nzd-to-top-rate",
            "connector_version": "0.1.1",
            "methodology_version": "0.13",
            "collection_method": "public_quote",
            "origin_country_iso3": "NZL",
            "origin_currency": "NZD",
            "destination_country_iso3": "TON",
            "destination_currency": "TOP",
            "amount_sent": 1000.0,
            "provider_id": "wise",
            "provider_name_raw": "Wise",
        },
    },
    "wise.aud_wst": {
        "module": "collect.wise.aud_wst",
        "provider_slug": "wise",
        "error_row": {
            "source_url": "https://wise.com/au/currency-converter/aud-to-wst-rate",
            "connector_version": "0.1.0",
            "methodology_version": "0.13",
            "collection_method": "public_quote",
            "origin_country_iso3": "AUS",
            "origin_currency": "AUD",
            "destination_country_iso3": "WSM",
            "destination_currency": "WST",
            "amount_sent": 1000.0,
            "provider_id": "wise",
            "provider_name_raw": "Wise",
        },
    },
    "wise.nzd_wst": {
        "module": "collect.wise.nzd_wst",
        "provider_slug": "wise",
        "error_row": {
            "source_url": "https://wise.com/nz/currency-converter/nzd-to-wst-rate",
            "connector_version": "0.1.0",
            "methodology_version": "0.13",
            "collection_method": "public_quote",
            "origin_country_iso3": "NZL",
            "origin_currency": "NZD",
            "destination_country_iso3": "WSM",
            "destination_currency": "WST",
            "amount_sent": 1000.0,
            "provider_id": "wise",
            "provider_name_raw": "Wise",
        },
    },
}
PAUSED_SINCE = "2026-12-27"


def new_collection_run_id() -> str:
    return f"run-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"


def _relative_archive_path(path) -> str:
    try:
        return str(path.relative_to(archive_mod.ARCHIVE_ROOT.parent))
    except ValueError:  # ARCHIVE_ROOT redirected (tests) -- keep the archive/... shape
        return str("archive" / path.relative_to(archive_mod.ARCHIVE_ROOT))


def connector_failure_row(cid: str, stage: str, exc: BaseException, collection_run_id: str) -> dict:
    """Archive the traceback as the artefact, then build an error row that traces to it."""
    meta = CONNECTORS[cid]
    now = datetime.now(timezone.utc)
    tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    body = json.dumps(
        {
            "connector_id": cid,
            "module": meta["module"],
            "stage": stage,
            "attempted_at": now.isoformat(),
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            "traceback": tb,
        },
        sort_keys=True,
    ).encode("utf-8")
    sha256, path = archive_mod.archive_bytes(
        meta["provider_slug"], meta["error_row"]["source_url"], 0, {}, body, fetched_at=now
    )
    last_line = tb.strip().splitlines()[-1] if tb.strip() else repr(exc)
    row = {
        "observation_id": str(uuid.uuid4()),
        "collection_run_id": collection_run_id,
        "collected_at": now.isoformat(),
        "source_system": "collector",
        "connector_id": cid,
        "amount_sent_includes_fee": None,
        "provider_name_canonical": meta["error_row"]["provider_name_raw"],
        "availability_status": "error",
        "status_detail": f"connector {stage} failed: {last_line} (full traceback in the archived artefact)",
        "raw_payload_sha256": sha256,
        "raw_payload_path": _relative_archive_path(path),
    }
    row.update(meta["error_row"])
    return row


def run_all(connector_ids: list[str] | None = None) -> list[dict]:
    ids = connector_ids or list(CONNECTORS)
    paused = [cid for cid in ids if cid in PAUSED]
    if paused:
        # Never a request to a paused provider, even when named on the command line.
        raise SystemExit(f"collect.run: {', '.join(paused)} paused since {PAUSED_SINCE}; not run (see PAUSED)")
    collection_run_id = new_collection_run_id()
    all_observations: list[dict] = []

    for cid in ids:
        # One connector failing -- at import or at run time -- never takes down the others
        # (CLAUDE.md section 4.1), and never fails silently: it becomes an error row.
        try:
            module = importlib.import_module(CONNECTORS[cid]["module"])
        except Exception as exc:  # noqa: BLE001 -- deliberately broad
            print(f"collect.run: {cid} failed to import: {exc!r}", file=sys.stderr)
            all_observations.append(connector_failure_row(cid, "import", exc, collection_run_id))
            continue
        try:
            observations = module.run(collection_run_id)
        except Exception as exc:  # noqa: BLE001 -- deliberately broad
            print(f"collect.run: {cid} raised {exc!r}", file=sys.stderr)
            observations = [connector_failure_row(cid, "run", exc, collection_run_id)]
        all_observations.extend(observations)

    if all_observations:
        by_month: dict[str, list[dict]] = {}
        for obs in all_observations:
            by_month.setdefault(obs["collected_at"][:7], []).append(obs)
        for month, obs_list in by_month.items():
            append_observations(obs_list, month=month)

    return all_observations


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--connector", action="append", dest="connectors")
    args = parser.parse_args(argv)

    if args.all:
        observations = run_all()
    elif args.connectors:
        observations = run_all(args.connectors)
    else:
        parser.error("specify --all or --connector <id>")
        return 2

    not_observed = [o for o in observations if o["availability_status"] != "observed"]
    print(f"collect.run: {len(observations)} observation(s), {len(not_observed)} not 'observed'")
    for o in not_observed:
        print(f"  - {o['connector_id']}: {o['availability_status']}: {o['status_detail']}")
    # Zero rows is a failure, never a quiet day (reports/07-site.md §3.5). The workflow's
    # health check enforces this independently too, in case this process never gets here.
    return 0 if observations else 1


if __name__ == "__main__":
    raise SystemExit(main())
