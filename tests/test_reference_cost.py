"""normalise/reference/cost.py against Round 4 Task C's committed results (the regression fixture:
tests/golden/round04_task_c_cost_pct.csv, extracted unchanged from
scratch/round-04/task_c_full_comparison.csv). If this fails, the implementation has drifted
from the validated figures -- investigate; never adjust either side to make them agree."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from collect.benchmark_lookup import load_published_rates_from_store
from normalise.reference import cost

GOLDEN = Path(__file__).parent / "golden" / "round04_task_c_cost_pct.csv"


@pytest.fixture(scope="module")
def golden():
    return pd.read_csv(GOLDEN, dtype={"observation_id": str})


@pytest.fixture(scope="module")
def same_day():
    return cost.compute_for_store(carry_forward=False).set_index("observation_id")


@pytest.fixture(scope="module")
def carried():
    return cost.compute_for_store(carry_forward=True).set_index("observation_id")


def test_formula_is_round4_arithmetic():
    # 200 NZD at a 1.5 benchmark = 300 TOP; 285 received -> 5% cost
    assert cost.cost_pct_value(200.0, 285.0, 1.5) == pytest.approx(5.0)


def test_reproduces_round4_row_by_row(golden, same_day):
    got = same_day.loc[golden["observation_id"]]
    expected = golden.set_index("observation_id")["cost_pct_nrbt"]
    assert (got["cost_pct"].isna().values == expected.isna().values).all()
    m = expected.notna()
    assert (got["cost_pct"][m.values].astype(float).values - expected[m].values).max() == pytest.approx(0, abs=1e-9)
    assert (got["cost_pct"][m.values].astype(float).values - expected[m].values).min() == pytest.approx(0, abs=1e-9)
    assert m.sum() == 780


def test_reproduces_round4_summary_statistics(golden, same_day):
    g = golden.set_index("observation_id")
    g["mine"] = same_day.loc[g.index, "cost_pct"].astype(float)
    matched = g.dropna(subset=["mine", "cost_pp_paper"])
    assert len(matched) == 780
    assert round(matched["mine"].corr(matched["cost_pp_paper"]), 3) == 0.988
    matched = matched.assign(date=matched["collected_at"].str[:10],
                             key=matched["origin_currency"] + "_" + matched["source_url"])
    agree = total = 0
    for _, grp in matched.groupby(["date", "key"]):
        if len(grp) < 2:
            continue
        total += 1
        agree += grp.loc[grp["mine"].idxmin(), "provider_id"] == grp.loc[grp["cost_pp_paper"].idxmin(), "provider_id"]
    assert (agree, total) == (110, 110)


def test_carry_forward_only_adds_flagged_rows(golden, same_day, carried):
    ids = golden["observation_id"]
    exact = same_day.loc[ids, "cost_status"] == "computed"
    # rows Round 4 matched are unchanged and not flagged
    assert (carried.loc[ids[exact.values], "cost_pct"].astype(float).values
            == same_day.loc[ids[exact.values], "cost_pct"].astype(float).values).all()
    assert not carried.loc[ids[exact.values], "benchmark_is_carried_forward"].astype(bool).any()
    # every newly computed row is flagged, with its age
    new = carried.loc[ids[~exact.values]]
    new = new[new["cost_status"] == "computed"]
    assert len(new) > 0
    assert new["benchmark_is_carried_forward"].astype(bool).all()
    assert (new["benchmark_age_days"].astype(int) >= 1).all()


def test_fee_unknown_is_not_computed_and_says_why():
    published = {}
    row = {"observation_id": "x", "availability_status": "observed", "amount_received": "1678.94",
           "fee": None, "amount_sent": "1000", "collected_at": "2026-09-10T21:26:11+00:00",
           "origin_currency": "AUD"}
    r = cost.compute_for_observation(row, published)
    assert r.cost_pct is None and r.cost_status == "fee_unknown" and "fee" in r.cost_reason


def test_every_orbitremit_row_is_fee_unknown(carried):
    store = pd.concat([pd.read_csv(p, dtype=str) for p in sorted(cost.STORE_DIR.glob("2026-*.csv"))])
    ids = store.loc[(store["connector_id"] == "orbitremit") & (store["availability_status"] == "observed"),
                    "observation_id"]
    assert len(ids) > 0
    assert set(carried.loc[ids, "cost_status"]) == {"fee_unknown"}


def test_non_observed_row_is_not_computed():
    r = cost.compute_for_observation({"observation_id": "e", "availability_status": "error"}, {})
    assert r.cost_pct is None and r.cost_status == "not_observed"


def test_no_benchmark_is_not_computed():
    row = {"observation_id": "x", "availability_status": "observed", "amount_received": "280",
           "fee": "0", "amount_sent": "200", "collected_at": "2001-01-01T00:00:00+00:00",
           "origin_currency": "NZD"}
    r = cost.compute_for_observation(row, load_published_rates_from_store(),
                                     publications=load_published_rates_from_store(basis="time"))
    assert r.cost_pct is None and r.cost_status == "no_benchmark"


def test_benchmark_is_chosen_by_destination_never_substituted(tmp_path):
    """Round 8: an FJD row is compared with the Reserve Bank of Fiji only. With no RBF rate it
    is no_benchmark -- the NRBT AUD rate for the same day is never used in its place."""
    cols = ["observation_id", "provider_id", "connector_id", "availability_status", "collected_at",
            "provider_quote_timestamp", "origin_currency", "destination_currency", "amount_sent",
            "amount_received", "fee", "provider_fx_rate"]
    rows = [
        ["b1", "nrbt", "benchmarks.nrbt", "observed", "2026-12-10T19:00:00+00:00", "", "AUD", "TOP", "1", "1.6", "", "1.6"],
        ["p1", "x", "x.aud_fjd", "observed", "2026-12-10T19:00:00+00:00", "", "AUD", "FJD", "100", "150", "0", ""],
        ["p2", "x", "x.aud_top", "observed", "2026-12-10T19:00:00+00:00", "", "AUD", "TOP", "100", "150", "0", ""],
        ["p3", "x", "x.aud_vuv", "observed", "2026-12-10T19:00:00+00:00", "", "AUD", "VUV", "100", "150", "0", ""],
    ]
    pd.DataFrame(rows, columns=cols).to_csv(tmp_path / "2026-12.csv", index=False)
    out = cost.compute_for_store(tmp_path).set_index("observation_id")
    assert out.loc["p1", "cost_status"] == "no_benchmark" and "Reserve Bank of Fiji" in out.loc["p1", "cost_reason"]
    assert out.loc["p2", "cost_status"] == "computed" and out.loc["p2", "benchmark_source"] == "nrbt"
    # VUV has no benchmark defined (Round 11 moved this case from WST, which now has CBS)
    assert out.loc["p3", "cost_status"] == "no_benchmark" and "'VUV'" in out.loc["p3", "cost_reason"]
    # add an RBF rate for the day: now p1 computes against it
    rows.append(["b2", "rbf", "benchmarks.rbf", "observed", "2026-12-10T19:00:00+00:00",
                 "2026-12-10T00:00:00+00:00", "AUD", "FJD", "1", "1.5", "", "1.5"])
    pd.DataFrame(rows, columns=cols).to_csv(tmp_path / "2026-12.csv", index=False)
    out = cost.compute_for_store(tmp_path).set_index("observation_id")
    assert out.loc["p1", "benchmark_source"] == "rbf"
    assert out.loc["p1", "cost_pct"] == pytest.approx(0.0)


# --- METHODOLOGY v0.16 §2.2: a fee charged on top of the amount sent (maintainer decision 2026-12-23) ---

FEE_COLS = ["observation_id", "provider_id", "connector_id", "availability_status", "collected_at",
            "provider_quote_timestamp", "origin_currency", "destination_currency", "amount_sent",
            "amount_received", "fee", "fee_currency", "amount_sent_includes_fee", "provider_fx_rate"]


def _fee_store(tmp_path, rows):
    bench = ["b1", "nrbt", "benchmarks.nrbt", "observed", "2026-12-10T19:00:00+00:00", "", "NZD", "TOP",
             "1", "1.5", "", "", "", "1.5"]
    pd.DataFrame([bench] + rows, columns=FEE_COLS).to_csv(tmp_path / "2026-12.csv", index=False)
    return cost.compute_for_store(tmp_path).set_index("observation_id")


def _p(oid, fee, fee_cur, includes):
    # NZ$1,000 at 1.29 -> 1,290 TOP received; benchmark 1.5 -> 1,500 TOP; 210 TOP margin
    return [oid, "x", "x.nzd_top", "observed", "2026-12-10T20:00:00+00:00", "", "NZD", "TOP",
            "1000", "1290", fee, fee_cur, includes, "1.29"]


def test_fee_on_top_in_sending_currency_is_added_at_the_benchmark_rate(tmp_path):
    out = _fee_store(tmp_path, [_p("s", "7", "NZD", "false")])
    # (210 + 7 x 1.5) / 1500 = 14.7%
    assert out.loc["s", "cost_status"] == "computed"
    assert out.loc["s", "cost_pct"] == pytest.approx(14.7)
    assert "charged on top" in out.loc["s", "cost_reason"]


def test_fee_on_top_in_receiving_currency_is_added_as_is(tmp_path):
    out = _fee_store(tmp_path, [_p("r", "7", "TOP", "false")])
    # (210 + 7) / 1500
    assert out.loc["r", "cost_pct"] == pytest.approx(217 / 1500 * 100)


@pytest.mark.parametrize("fee_cur", ["", "USD"])
def test_fee_on_top_with_unknown_currency_is_not_computed(tmp_path, fee_cur):
    out = _fee_store(tmp_path, [_p("u", "7", fee_cur, "false")])
    assert pd.isna(out.loc["u", "cost_pct"]) and out.loc["u", "cost_status"] == "fee_currency_unknown"


@pytest.mark.parametrize("includes", ["true", ""])
def test_fee_included_or_not_stated_is_unchanged(tmp_path, includes):
    """true or null: the Round 4 arithmetic exactly, fee not added (it is in amount_received if deducted)."""
    out = _fee_store(tmp_path, [_p("n", "7", "NZD", includes)])
    assert out.loc["n", "cost_pct"] == pytest.approx(cost.cost_pct_value(1000, 1290, 1.5))
    assert out.loc["n", "cost_pct"] == pytest.approx(14.0)


def test_fee_on_top_formula_reduces_to_round4_with_no_fee():
    assert cost.cost_pct_fee_on_top(200.0, 285.0, 1.5, 0.0) == pytest.approx(cost.cost_pct_value(200.0, 285.0, 1.5))


def test_conflicting_publication_reason_names_the_conflict():
    """CLAIMS H7, maintainer-approved wording 2026-12-27: a quote whose latest available NRBT
    date carries two different rates is still no_benchmark (rule 5 unchanged), but its reason
    says why. A plain gap keeps the old reason."""
    from datetime import datetime, timezone
    from collect.benchmark_lookup import ConflictingPublication, Publication, PUBLISHER_TZ, is_conflict_at
    import datetime as dt
    tz = PUBLISHER_TZ["nrbt"]
    seen = datetime(2026, 12, 22, 23, 40, tzinfo=timezone.utc)
    pubs = {(dt.date(2026, 12, 23), "NZD"): ConflictingPublication((1.336898, 1.339047), seen)}
    at = datetime(2026, 12, 23, 23, 39, tzinfo=timezone.utc)
    assert is_conflict_at(at, "NZD", pubs, publisher_tz=tz)
    assert not is_conflict_at(at, "AUD", pubs, publisher_tz=tz)
    row = {"observation_id": "x", "availability_status": "observed", "amount_received": "1300",
           "fee": "0", "amount_sent": "1000", "origin_currency": "NZD", "destination_currency": "TOP",
           "collected_at": at.isoformat(), "connector_id": "imex", "amount_sent_includes_fee": ""}
    res = cost.compute_for_observation(row, {}, benchmark_source="nrbt", publications=pubs)
    assert res.cost_status == "no_benchmark"
    assert "two different rates" in res.cost_reason
    row["origin_currency"] = "AUD"
    res = cost.compute_for_observation(row, {}, benchmark_source="nrbt", publications=pubs)
    assert res.cost_reason == "No National Reserve Bank of Tonga rate for this date and origin currency."
