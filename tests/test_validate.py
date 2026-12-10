"""normalise.validate (Round 9): every check runs or the validator fails loudly; date-time is
enforced; pre-existing bad values are exempted only by exact (observation_id, field, value)."""
from __future__ import annotations

import jsonschema
import pandas as pd
import pytest

import normalise.validate as v

REAL_STORE_DIR = v.STORE_DIR
REAL_FORMAT_CHECKER = jsonschema.FormatChecker


def _row(oid: str, **over) -> dict:
    """A real stored live-NRBT row (so every required field is genuine), with overrides."""
    df = pd.read_csv(REAL_STORE_DIR / "2026-12.csv", dtype=str, keep_default_na=False, na_values=[""])
    row = df[(df.connector_id == "benchmarks.nrbt") & (df.availability_status == "observed")].iloc[0].to_dict()
    row.update({"observation_id": oid, "source_last_updated": "2026-12-10T00:00:00+13:00", **over})
    return row


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(v, "STORE_DIR", tmp_path)
    monkeypatch.setattr(v, "check_archive_resolves", lambda obs: None)

    def write(rows):
        pd.DataFrame(rows).to_csv(tmp_path / "2026-12.csv", index=False)
    return write


def test_the_real_checker_passes_its_self_test():
    v.build_validator(v.load_schema())  # raises if date-time is not really enforced


def test_cannot_run_when_no_date_time_checker_is_installed():
    with pytest.raises(v.CheckCannotRun, match="no checker"):
        v.build_validator(v.load_schema(), jsonschema.FormatChecker(formats=()))


def test_cannot_run_when_the_checker_accepts_a_bad_value():
    lax = jsonschema.FormatChecker(formats=())
    lax.checks("date-time")(lambda value: True)  # what jsonschema does without rfc3339-validator
    with pytest.raises(v.CheckCannotRun, match="self-test failed"):
        v.build_validator(v.load_schema(), lax)


def test_cannot_run_for_a_format_with_no_self_test():
    schema = {"type": "object", "properties": {"x": {"type": "string", "format": "email"}}}
    with pytest.raises(v.CheckCannotRun, match="no self-test"):
        v.build_validator(schema)


def test_main_exits_2_and_says_so_when_a_check_cannot_run(monkeypatch, capsys):
    monkeypatch.setattr(v.jsonschema, "FormatChecker", lambda: REAL_FORMAT_CHECKER(formats=()))
    assert v.main(["--strict"]) == 2
    assert "VALIDATOR CANNOT RUN" in capsys.readouterr().out


def test_page_text_in_a_date_time_field_is_rejected(store):
    store([_row("r1", source_last_updated="10 December 2026")])
    n, errors = v.validate_all(exemptions={})
    assert n == 1 and len(errors) == 1 and "date-time" in errors[0]


def test_exemption_covers_only_the_exact_stored_value(store):
    store([_row("r1", source_last_updated="10 December 2026"),
           _row("r2", source_last_updated="11 December 2026")])
    n, errors = v.validate_all(exemptions={("r1", "source_last_updated"): "10 December 2026"})
    assert len(errors) == 1 and "2026-12.csv:3" in errors[0]


def test_a_stale_exemption_is_an_error(store):
    store([_row("r1")])
    n, errors = v.validate_all(exemptions={("r1", "source_last_updated"): "10 December 2026"})
    assert len(errors) == 1 and "matched no stored value" in errors[0]


def test_committed_exemptions_are_the_54_live_nrbt_rows():
    ex = v.load_format_exemptions()
    assert len(ex) == 54
    assert {field for _, field in ex} == {"source_last_updated"}
