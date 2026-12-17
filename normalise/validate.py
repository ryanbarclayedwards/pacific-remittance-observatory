"""python -m normalise.validate --strict

CI gate (CLAUDE.md section 5): validates every row in store/observations/*.csv against
schema/observation.schema.json, confirms every raw_payload_sha256 (and, from schema v0.5, every
fee_raw_payload_sha256; from v0.6, every fee_statement_raw_payload_sha256) resolves to a real file under archive/, and checks the arithmetic sanity gates (amount_received > 0, fee >= 0,
amount_sent > 0) for rows with availability_status = "observed". Read-only; never writes.

**Every check either runs or the validator fails loudly** (Round 9). Until Round 9 the schema's
`"format": "date-time"` was never checked: jsonschema only checks a format when a format
checker is passed and that format's optional package is installed, and neither was true, so
"10 December 2026" passed as a date-time. That is the same class of failure as the selectolax
outage (CLAIMS G8): a check that looks green and isn't. Now, before any row is read,
`build_validator()` requires every format the schema uses to have a registered checker AND to
pass a self-test (a known-good value accepted, known-bad values rejected). If not, the
validator exits 2 with "VALIDATOR CANNOT RUN", whatever the flags -- it never reports "all
rows valid" for a check it did not run. `rfc3339-validator` is pinned in requirements.txt.

Values that failed the date-time format before it was enforced stay as stored (append-only).
They are exempted one by one in normalise/format_exemptions.csv: exact observation_id, field
and stored value (CLAIMS H5). An exemption that no longer matches a stored row is itself an
error, so the list cannot quietly cover anything else.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import jsonschema
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schema" / "observation.schema.json"
STORE_DIR = REPO_ROOT / "store" / "observations"
ARCHIVE_ROOT = REPO_ROOT / "archive"
FORMAT_EXEMPTIONS_PATH = Path(__file__).resolve().parent / "format_exemptions.csv"

# Self-tests for every `format` the schema uses: (values that must pass, values that must fail).
# A format used by the schema with no entry here is itself a "cannot run" failure.
FORMAT_SELF_TESTS = {
    "date-time": (
        ["2026-12-10T08:04:25.567807+00:00", "2026-12-10T00:00:00+13:00", "2026-12-10T00:00:00Z"],
        ["10 December 2026", "2026-12-10", "2026-12-10T00:00:00"],
    ),
}


class CheckCannotRun(RuntimeError):
    """A check the validator is meant to run cannot run in this environment."""


def schema_formats(node) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        if isinstance(node.get("format"), str):
            found.add(node["format"])
        for v in node.values():
            found |= schema_formats(v)
    elif isinstance(node, list):
        for v in node:
            found |= schema_formats(v)
    return found


def build_validator(schema: dict, format_checker: jsonschema.FormatChecker | None = None):
    """The schema validator with every format it uses proven to be enforced. Raises
    CheckCannotRun otherwise."""
    fc = format_checker if format_checker is not None else jsonschema.FormatChecker()
    for fmt in sorted(schema_formats(schema)):
        if fmt not in fc.checkers:
            raise CheckCannotRun(
                f"the schema uses format {fmt!r} but no checker for it is installed "
                f"(for date-time: pip install -r requirements.txt, which pins rfc3339-validator)")
        if fmt not in FORMAT_SELF_TESTS:
            raise CheckCannotRun(f"the schema uses format {fmt!r} but FORMAT_SELF_TESTS has no self-test for it")
        good, bad = FORMAT_SELF_TESTS[fmt]
        wrongly_rejected = [v for v in good if not fc.conforms(v, fmt)]
        wrongly_accepted = [v for v in bad if fc.conforms(v, fmt)]
        if wrongly_rejected or wrongly_accepted:
            raise CheckCannotRun(
                f"format {fmt!r} self-test failed: rejected {wrongly_rejected}, accepted {wrongly_accepted}")
    cls = jsonschema.validators.validator_for(schema)
    cls.check_schema(schema)
    return cls(schema, format_checker=fc)


def load_format_exemptions(path: Path = FORMAT_EXEMPTIONS_PATH) -> dict[tuple[str, str], str]:
    """{(observation_id, field): stored_value}."""
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as f:
        return {(r["observation_id"], r["field"]): r["stored_value"] for r in csv.DictReader(f)}

BOOLEAN_FIELDS = {
    "amount_sent_includes_fee", "fee_is_promotional", "rate_is_promotional",
    "benchmark_is_carried_forward", "benchmark_quality_flag",
}
NUMBER_FIELDS = {
    "amount_sent", "amount_received", "fee", "provider_fx_rate", "benchmark_fx_rate",
    "speed_hours_min", "speed_hours_max",
}
# JSON Schema's "integer" type rejects a Python float (even 5.0) -- these need int(), not
# float(), or every row with a real value here would fail validation.
INTEGER_FIELDS = {"benchmark_age_days"}


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text())


def row_to_observation(row: dict, schema_props: dict) -> dict:
    """CSV cells are all strings; coerce back to the JSON types the schema expects. A cell
    that pandas parsed as NaN (i.e. the CSV cell was empty) becomes None, never a default."""
    obs: dict = {}
    for key, value in row.items():
        if key not in schema_props:
            continue
        if value is None or (isinstance(value, float) and pd.isna(value)):
            obs[key] = None
            continue
        if key in BOOLEAN_FIELDS:
            obs[key] = str(value).strip().lower() in ("true", "1")
            continue
        if key in INTEGER_FIELDS:
            obs[key] = int(float(value))
            continue
        if key in NUMBER_FIELDS:
            obs[key] = float(value)
            continue
        obs[key] = value
    return obs


def check_archive_resolves(obs: dict) -> str | None:
    sha = obs.get("raw_payload_sha256")
    if not sha:
        return "missing raw_payload_sha256"

    path = obs.get("raw_payload_path")
    if path:
        full = REPO_ROOT / path
        if not full.is_file():
            return f"raw_payload_path {path!r} does not exist"
        if full.name != f"{sha}.json.gz":
            return f"raw_payload_path {path!r} does not match raw_payload_sha256 {sha!r}"
        return None

    if not list(ARCHIVE_ROOT.rglob(f"{sha}.json.gz")):
        return f"raw_payload_sha256 {sha!r} does not resolve to any file under archive/"
    return None


def check_fee_archive_resolves(obs: dict, prefix: str = "fee") -> str | None:
    """Schema v0.5: a fee read from a second page carries that page's own archived artefact,
    which must resolve exactly like raw_payload_sha256 (CLAUDE.md section 1.2). Schema v0.6:
    the same for a fee statement (prefix="fee_statement")."""
    sha = obs.get(f"{prefix}_raw_payload_sha256")
    path = obs.get(f"{prefix}_raw_payload_path")
    if not sha:
        return f"{prefix}_raw_payload_path is set but {prefix}_raw_payload_sha256 is missing" if path else None
    if not path:
        return f"{prefix}_raw_payload_sha256 is set but {prefix}_raw_payload_path is missing"
    full = REPO_ROOT / path
    if not full.is_file():
        return f"{prefix}_raw_payload_path {path!r} does not exist"
    if full.name != f"{sha}.json.gz":
        return f"{prefix}_raw_payload_path {path!r} does not match {prefix}_raw_payload_sha256 {sha!r}"
    return None


def check_arithmetic(obs: dict) -> list[str]:
    errors = []
    if obs.get("availability_status") != "observed":
        return errors
    if obs.get("amount_sent") is not None and obs["amount_sent"] <= 0:
        errors.append(f"amount_sent must be > 0, got {obs['amount_sent']}")
    if obs.get("amount_received") is not None and obs["amount_received"] <= 0:
        errors.append(f"amount_received must be > 0, got {obs['amount_received']}")
    if obs.get("fee") is not None and obs["fee"] < 0:
        errors.append(f"fee must be >= 0, got {obs['fee']}")
    return errors


def validate_all(*, exemptions: dict[tuple[str, str], str] | None = None,
                 format_checker: jsonschema.FormatChecker | None = None) -> tuple[int, list[str]]:
    """Raises CheckCannotRun before reading any row if a check cannot run."""
    schema = load_schema()
    props = schema["properties"]
    validator = build_validator(schema, format_checker)
    exemptions = load_format_exemptions() if exemptions is None else exemptions
    used: set[tuple[str, str]] = set()

    csv_files = sorted(STORE_DIR.glob("*.csv")) if STORE_DIR.is_dir() else []
    if not csv_files:
        return 0, []

    total_rows = 0
    all_errors: list[str] = []

    for csv_path in csv_files:
        df = pd.read_csv(csv_path, dtype=str, keep_default_na=False, na_values=[""])
        for i, row in df.iterrows():
            row_label = f"{csv_path.name}:{i + 2}"  # +2: header row, 1-indexed
            total_rows += 1
            obs = row_to_observation(row.to_dict(), props)

            schema_errors = []
            for exc in validator.iter_errors(obs):
                field = exc.path[0] if exc.path else None
                key = (obs.get("observation_id"), field)
                if exc.validator == "format" and key in exemptions and exemptions[key] == exc.instance:
                    used.add(key)
                    continue
                schema_errors.append(f"{row_label}: schema violation: {exc.message}")
            if schema_errors:
                all_errors.extend(schema_errors)
                continue

            archive_error = check_archive_resolves(obs)
            if archive_error:
                all_errors.append(f"{row_label}: {archive_error}")
            for prefix in ("fee", "fee_statement"):
                fee_archive_error = check_fee_archive_resolves(obs, prefix)
                if fee_archive_error:
                    all_errors.append(f"{row_label}: {fee_archive_error}")

            for arithmetic_error in check_arithmetic(obs):
                all_errors.append(f"{row_label}: {arithmetic_error}")

    for oid, field in sorted(set(exemptions) - used):
        all_errors.append(
            f"format exemption ({oid}, {field}) matched no stored value that fails the format: "
            f"remove it from {FORMAT_EXEMPTIONS_PATH.name} or find what changed")

    return total_rows, all_errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="exit non-zero on any error (the CI mode)")
    parser.parse_args(argv)

    try:
        total_rows, errors = validate_all()
    except CheckCannotRun as exc:
        print(f"normalise.validate: VALIDATOR CANNOT RUN: {exc}")
        print("No row has been judged valid. Fix the environment; do not skip this check.")
        return 2
    print(f"normalise.validate: checked {total_rows} row(s) across store/observations/")

    if errors:
        print(f"{len(errors)} error(s):")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("all rows valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
