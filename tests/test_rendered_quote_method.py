"""rendered_quote (schema v0.8; METHODOLOGY v0.15 section 3; CLAUDE.md v2.3 sections 1.5 and 3).

The new collection method is a valid value, an unknown one is still rejected, and the reference
cost treats a rendered quote exactly as a public quote: cost never branches on the method.
"""
from __future__ import annotations

import pandas as pd

import normalise.validate as v
from collect.benchmark_lookup import load_published_rates_from_store
from normalise.reference import cost
from tests.test_validate import _row, store  # noqa: F401  (pytest fixture)


def test_schema_accepts_rendered_quote(store):  # noqa: F811
    store([_row("r1", collection_method="rendered_quote")])
    n, errors = v.validate_all(exemptions={})
    assert n == 1 and errors == []


def test_schema_still_rejects_an_unknown_method(store):  # noqa: F811
    store([_row("r1", collection_method="browser_quote")])
    n, errors = v.validate_all(exemptions={})
    assert n == 1 and len(errors) == 1 and "'browser_quote' is not one of" in errors[0]


def test_cost_is_the_same_for_a_rendered_quote_as_for_a_public_quote():
    df = pd.read_csv(cost.STORE_DIR / "2026-12.csv", dtype=str, keep_default_na=False)
    rows = df[(df.connector_id == "wise.nzd_top") & (df.availability_status == "observed")]
    assert len(rows) > 0
    published = load_published_rates_from_store()
    publications = load_published_rates_from_store(basis="time")
    for _, r in rows.head(3).iterrows():
        row = {k: (None if val == "" else val) for k, val in r.to_dict().items()}
        public = cost.compute_for_observation(row, published, publications=publications)
        rendered = cost.compute_for_observation({**row, "collection_method": "rendered_quote"}, published,
                                                publications=publications)
        assert public.cost_status == "computed"
        assert rendered == public
