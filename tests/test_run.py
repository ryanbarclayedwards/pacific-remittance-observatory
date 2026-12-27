"""collect/run.py: a connector that cannot import, or raises, becomes an archived error row and
never takes the other connectors down (reports/07-site.md §3.5, the 2026-10-03 outage)."""
from __future__ import annotations

import gzip
import importlib
import json
import sys
import types

import pytest

from collect import archive as archive_mod
from collect import run as run_mod


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """Redirect the archive and capture store appends -- tests never touch archive/ or store/."""
    monkeypatch.setattr(archive_mod, "ARCHIVE_ROOT", tmp_path / "archive")
    appended = []
    monkeypatch.setattr(run_mod, "append_observations", lambda obs, month: appended.extend(obs))
    return tmp_path, appended


def _fake_module(name, rows_fn):
    mod = types.ModuleType(name)
    mod.run = rows_fn
    return mod


def test_import_failure_becomes_error_row_and_others_still_run(sandbox, monkeypatch):
    tmp_path, appended = sandbox
    real_import = importlib.import_module

    def fake_import(name):
        if name == run_mod.CONNECTORS["benchmarks.nrbt"]["module"]:
            raise ImportError("Modest backend is deprecated since selectolax 1.0.")
        if name == run_mod.CONNECTORS["orbitremit"]["module"]:
            return _fake_module(name, lambda rid: [{
                "connector_id": "orbitremit", "availability_status": "observed",
                "collected_at": "2026-12-10T19:00:00+00:00", "status_detail": None,
            }])
        return real_import(name)

    monkeypatch.setattr(run_mod.importlib, "import_module", fake_import)
    # Only the two connectors this test is about: any other registered connector would be
    # imported for real and fetch live, and tests never touch the network.
    obs = run_mod.run_all(["benchmarks.nrbt", "orbitremit"])

    by_cid = {o["connector_id"]: o for o in obs}
    assert by_cid["orbitremit"]["availability_status"] == "observed"
    err = by_cid["benchmarks.nrbt"]
    assert err["availability_status"] == "error"
    assert "import failed" in err["status_detail"] and "selectolax" in err["status_detail"]
    assert len(appended) == 2

    # the error row traces to a real archived artefact holding the traceback (CLAUDE.md §1.2)
    path = tmp_path / err["raw_payload_path"]
    assert path.exists() and err["raw_payload_sha256"] in path.name
    with gzip.open(path, "rt", encoding="utf-8") as f:
        body = json.loads(json.load(f)["body"])
    assert body["stage"] == "import" and "Traceback" in body["traceback"]


def test_run_time_exception_becomes_error_row(sandbox, monkeypatch):
    def boom(rid):
        raise RuntimeError("upstream changed")

    monkeypatch.setattr(run_mod.importlib, "import_module", lambda name: _fake_module(name, boom))
    obs = run_mod.run_all(["orbitremit"])
    assert len(obs) == 1 and obs[0]["availability_status"] == "error"
    assert "run failed" in obs[0]["status_detail"]


def test_error_row_is_schema_valid(sandbox, monkeypatch):
    from normalise.validate import build_validator, load_schema

    def boom(name):
        raise ImportError("nope")

    monkeypatch.setattr(run_mod.importlib, "import_module", boom)
    for row in run_mod.run_all():
        build_validator(load_schema()).validate(row)


def test_main_exits_nonzero_when_nothing_written(monkeypatch):
    monkeypatch.setattr(run_mod, "run_all", lambda ids=None: [])
    assert run_mod.main(["--all"]) == 1


@pytest.mark.parametrize("cid", list(run_mod.CONNECTORS) + list(run_mod.PAUSED))
def test_registry_metadata_matches_connector_constants(cid):
    """The static error-row metadata must not drift from the connector's own constants.

    Every registered connector must import. A missing module, or an ImportError inside one (the
    2026-10-03 outage: a dependency's ImportError in the NRBT connector), fails the suite. It was
    a skip until Round 11 (reports/11-samoa.md §5.1), which let a registry entry pointing at a
    missing module pass CI. collect/run.py still survives such a failure at run time, writing an
    archived error row; the test suite must not."""
    meta = {**run_mod.CONNECTORS, **run_mod.PAUSED}[cid]
    try:
        mod = importlib.import_module(meta["module"])
    except Exception as exc:  # noqa: BLE001 -- any import failure is a failure here
        pytest.fail(f"registered connector {cid!r} cannot be imported from {meta['module']!r}: "
                    f"{type(exc).__name__}: {exc}")
    er = meta["error_row"]
    assert er["source_url"] == mod.SOURCE_URL
    assert er["connector_version"] == mod.CONNECTOR_VERSION
    assert er["methodology_version"] == mod.METHODOLOGY_VERSION
    assert er["provider_id"] == mod.PROVIDER_ID
    assert er["provider_name_raw"] == mod.PROVIDER_NAME_RAW
    assert meta["provider_slug"] == mod.PROVIDER_ID
    assert mod.CONNECTOR_ID == cid


def test_wise_is_paused_and_never_run(monkeypatch):
    """Maintainer decision 2026-12-27: Wise's terms prohibit automated access without written
    permission. No Wise connector is in the registry, and naming one is refused before any
    import or request."""
    assert not [c for c in run_mod.CONNECTORS if c.startswith("wise")]
    assert sorted(run_mod.PAUSED) == ["wise.aud_fjd", "wise.aud_wst", "wise.nzd_top", "wise.nzd_wst"]
    imported = []
    monkeypatch.setattr(run_mod.importlib, "import_module", lambda name: imported.append(name))
    with pytest.raises(SystemExit):
        run_mod.run_all(["wise.nzd_top"])
    assert imported == []
