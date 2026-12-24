"""python -m collect.report_failures snapshot --out FILE
python -m collect.report_failures check --before FILE [--step NAME=OUTCOME ...] [--open-issues]

The collect workflow's health gate. Round 7 (reports/07-site.md §3.5) replaced a Round 2
stub that re-read the *last stored* run and never opened an issue -- so when collection
stopped writing anything on 2026-10-03, it re-examined the healthy 2026-10-02 run every day for
66 days and printed "no failures".

`snapshot` records how many rows each store CSV holds *before* collection. `check` compares
against it, so "this run's rows" means rows actually appended by this run (the store is
append-only, so they are always at the end of a file), never "whatever was last in the store".

Conditions, and what each does:

| Condition                                             | Issue | Job red |
|-------------------------------------------------------|-------|---------|
| a connector wrote an `error` or `blocked` row         | yes   | no      |
| an active connector wrote no row at all this run      | yes   | yes     |
| the run appended zero rows                            | yes   | yes     |
| an active connector's newest `observed` row > 3 days  | yes   | yes     |
| a workflow step (tests, collect, validate) failed     | yes   | yes     |
| a benchmark's values unchanged for 3+ business days   | yes   | no      |
| a benchmark row this run carries the quality flag     | yes   | no      |
| a watched provider's rates identical to previous day  | yes   | no      |

A connector's honest error row is the system working, so it alerts without turning the run
red; three days of it trips the staleness check, which does.

The staleness check asks whether we *collected*; the source-freshness check (added 2026-12-13,
scratch/round-09/plan-source-freshness.md) asks whether the *source moved*. For each benchmark
connector (`benchmarks.*`) it takes the last observed `provider_fx_rate` per origin currency on
each UTC collection date, keeps Monday to Friday only, and alerts if the three most recent such
days are identical for every origin currency. There is no holiday calendar, by maintainer
decision: Christmas, Boxing Day and New Year can raise a false alarm, which costs one issue. Issues are deduplicated by
title: an open issue with the same title gets a comment instead of a duplicate. GitHub emails
the repository owner on new issues -- that email is the alert.

Provider rates unchanged (maintainer decision 2026-12-24, for IMEX, whose rates are published to
two decimals): for each connector in PRICE_WATCH, the last observed `provider_fx_rate` per
corridor on each UTC collection date, any day of the week. If the latest date's rates equal the
previous date's for every corridor, it alerts, with the number of consecutive identical days.
At UNCHANGED_PROVIDER_WEEK days (a week) the alert says so: the maintainer is to be told before any
cost from that provider is shown on the site. One issue per connector; each further day comments.

Uses only the workflow's own GITHUB_TOKEN (permission `issues: write`), never a personal token
or any other account (CLAUDE.md section 1.4). If opening an issue itself fails, the job goes
red: an alert that cannot be delivered must not be silent either.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from collect.run import CONNECTORS

REPO_ROOT = Path(__file__).resolve().parent.parent
STORE_DIR = REPO_ROOT / "store" / "observations"
STALE_AFTER = timedelta(days=3)
UNCHANGED_BUSINESS_DAYS = 3
BENCHMARK_PREFIX = "benchmarks."
TITLE_PREFIX = "[collector]"
PRICE_WATCH = ("imex",)          # maintainer decision 2026-12-24
UNCHANGED_PROVIDER_WEEK = 7


@dataclass
class Alert:
    title: str
    body: str
    red: bool


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])


def snapshot(store_dir: Path) -> dict[str, int]:
    return {p.name: len(_read(p)) for p in sorted(store_dir.glob("*.csv"))}


def new_rows(store_dir: Path, before: dict[str, int]) -> pd.DataFrame:
    frames = []
    for p in sorted(store_dir.glob("*.csv")):
        df = _read(p)
        start = before.get(p.name, 0)
        if len(df) > start:
            frames.append(df.iloc[start:])
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def newest_observed(store_dir: Path) -> dict[str, datetime]:
    newest: dict[str, datetime] = {}
    for p in sorted(store_dir.glob("*.csv")):
        df = _read(p)
        if df.empty or "availability_status" not in df.columns:
            continue
        obs = df[df["availability_status"] == "observed"]
        for cid, ts in obs.groupby("connector_id")["collected_at"].max().items():
            t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if cid not in newest or t > newest[cid]:
                newest[cid] = t
    return newest


def evaluate(
    store_dir: Path,
    before: dict[str, int],
    *,
    connectors: list[str],
    steps: dict[str, str],
    now: datetime,
    title_prefix: str = TITLE_PREFIX,
) -> list[Alert]:
    alerts: list[Alert] = []
    rows = new_rows(store_dir, before)

    for name, outcome in steps.items():
        if outcome != "success":
            alerts.append(Alert(
                f"{title_prefix} workflow step failing: {name}",
                f"The `{name}` step's outcome was `{outcome}`.",
                red=True,
            ))

    if rows.empty:
        alerts.append(Alert(
            f"{title_prefix} run collected zero observations",
            "This run appended no rows to store/ -- not even an error row. Collection did not "
            "run, or died before writing anything. This is how the 2026-10-03 to 2026-12-10 "
            "outage looked (reports/07-site.md); read the Collect step's log.",
            red=True,
        ))
    else:
        for cid in connectors:
            mine = rows[rows["connector_id"] == cid]
            if mine.empty:
                alerts.append(Alert(
                    f"{title_prefix} {cid}: wrote no rows",
                    f"Connector `{cid}` is registered in collect/run.py but appended no row this run, "
                    "not even an error row.",
                    red=True,
                ))
                continue
            bad = mine[mine["availability_status"].isin(["error", "blocked"])]
            if not bad.empty:
                lines = "\n".join(
                    f"- `{r.availability_status}` at {r.collected_at}: {r.status_detail} "
                    f"(artefact `{r.raw_payload_path}`)"
                    for r in bad.itertuples()
                )
                alerts.append(Alert(
                    f"{title_prefix} {cid}: {', '.join(sorted(set(bad['availability_status'])))}",
                    f"Connector `{cid}` wrote {len(bad)} non-observed row(s) this run:\n\n{lines}\n\n"
                    "Input to the repair loop (CLAUDE.md section 4.1).",
                    red=False,
                ))

    newest = newest_observed(store_dir)
    for cid in connectors:
        t = newest.get(cid)
        if t is None or now - t > STALE_AFTER:
            age = "never observed" if t is None else f"newest observed row {t.isoformat()}, {(now - t).days} days old"
            alerts.append(Alert(
                f"{title_prefix} {cid}: stale (no observed row for more than 3 days)",
                f"Connector `{cid}`: {age}. Threshold: {STALE_AFTER.days} days.",
                red=True,
            ))

    alerts.extend(_unchanged_benchmarks(store_dir, connectors, title_prefix))
    alerts.extend(_flagged_benchmarks(rows, title_prefix))
    alerts.extend(_unchanged_provider_rates(store_dir, connectors, title_prefix))
    return alerts


def _unchanged_provider_rates(store_dir: Path, connectors: list[str], title_prefix: str) -> list[Alert]:
    """A watched provider (PRICE_WATCH) whose rates on the latest collection date are identical,
    for every corridor, to the previous collection date's. Compared as stored text."""
    wanted = [c for c in connectors if c in PRICE_WATCH]
    if not wanted:
        return []
    cols = ["connector_id", "availability_status", "collected_at", "origin_currency",
            "destination_currency", "provider_fx_rate", "raw_payload_path"]
    frames = []
    for p in sorted(store_dir.glob("*.csv")):
        df = _read(p)
        if df.empty or not set(cols) <= set(df.columns):
            continue
        frames.append(df[df["connector_id"].isin(wanted) & (df["availability_status"] == "observed")
                         & (df["provider_fx_rate"].fillna("") != "")].reindex(columns=cols))
    if not frames:
        return []
    obs = pd.concat(frames, ignore_index=True)
    if obs.empty:
        return []
    obs["t"] = pd.to_datetime(obs["collected_at"], utc=True, format="ISO8601")
    obs["day"] = obs["t"].dt.date
    obs["corridor"] = obs["origin_currency"] + "->" + obs["destination_currency"]
    alerts = []
    for cid, mine in obs.sort_values("t").groupby("connector_id"):
        last = mine.groupby(["day", "corridor"]).tail(1)
        by_day = {d: dict(zip(g["corridor"], g["provider_fx_rate"])) for d, g in last.groupby("day")}
        days = sorted(by_day)
        if len(days) < 2 or by_day[days[-1]] != by_day[days[-2]]:
            continue
        streak = 1
        while streak < len(days) and by_day[days[-1 - streak]] == by_day[days[-1]]:
            streak += 1
        rates = ", ".join(f"{k} {v}" for k, v in sorted(by_day[days[-1]].items()))
        week = (f"\n\n**{streak} days without a change, a week or more.** By maintainer decision, tell "
                f"the maintainer before any `{cid}` cost is shown on the site."
                if streak >= UNCHANGED_PROVIDER_WEEK else "")
        alerts.append(Alert(
            f"{title_prefix} {cid}: rates identical to the previous day's",
            f"`{cid}` rates on {days[-1]} (UTC) are identical to {days[-2]}'s for every corridor: {rates}. "
            f"Identical on {streak} consecutive collection days ({days[-streak]} to {days[-1]}). The "
            f"rates may simply not have moved; check the archived payloads before changing anything."
            f"{week}",
            red=False,
        ))
    return alerts


def _flagged_benchmarks(rows: pd.DataFrame, title_prefix: str) -> list[Alert]:
    """A benchmark row written this run with benchmark_quality_flag = true (METHODOLOGY v0.14
    section 2.3): its rate moved 3%+ alone. Not red -- the rate is recorded as published and the
    run is healthy -- but a person should look. One issue per bank, currency and the bank's own
    publication date, so the next run repeating the same page comments instead of duplicating."""
    if rows.empty or "benchmark_quality_flag" not in rows.columns:
        return []
    from collect.benchmark_quality import published_date
    flagged = rows[rows["connector_id"].fillna("").str.startswith(BENCHMARK_PREFIX)
                   & (rows["benchmark_quality_flag"].fillna("").str.lower() == "true")]
    alerts = []
    for r in flagged.to_dict("records"):
        d = published_date(r)
        alerts.append(Alert(
            f"{title_prefix} benchmark quality flag: {r['provider_name_raw']} {r['origin_currency']} "
            f"{d.isoformat() if d else 'date unknown'}",
            f"`{r['connector_id']}` wrote a flagged row at {r['collected_at']} "
            f"(observation `{r['observation_id']}`, artefact `{r['raw_payload_path']}`):\n\n"
            f"{r['status_detail']}\n\nThe rate is stored exactly as published and is never corrected; "
            "costs matched with it carry `benchmark_quality_flag`. Check the bank's page and, if it "
            "is an error, note it in CLAIMS.md (METHODOLOGY section 2.3).",
            red=False,
        ))
    return alerts


def _unchanged_benchmarks(store_dir: Path, connectors: list[str], title_prefix: str) -> list[Alert]:
    """Source-freshness: a benchmark whose values have not moved for 3+ business days."""
    wanted = [c for c in connectors if c.startswith(BENCHMARK_PREFIX)]
    if not wanted:
        return []
    cols = ["connector_id", "availability_status", "collected_at", "origin_currency",
            "provider_fx_rate", "provider_quote_timestamp", "raw_payload_path"]
    frames = []
    for p in sorted(store_dir.glob("*.csv")):
        df = _read(p)
        if df.empty or not {"origin_currency", "provider_fx_rate"} <= set(df.columns):
            continue
        df = df[df["connector_id"].isin(wanted) & (df["availability_status"] == "observed")]
        frames.append(df.reindex(columns=cols))
    if not frames:
        return []
    obs = pd.concat(frames, ignore_index=True)
    obs["t"] = pd.to_datetime(obs["collected_at"], utc=True, format="ISO8601")
    obs["day"] = obs["t"].dt.date
    obs = obs[obs["t"].dt.day_of_week < 5].sort_values("t")

    alerts = []
    for cid, mine in obs.groupby("connector_id"):
        # last value per (business day, origin currency); the store is append-only, so "last"
        # is the most recent collection that day
        last = mine.groupby(["day", "origin_currency"]).tail(1)
        days = sorted(last["day"].unique())[-UNCHANGED_BUSINESS_DAYS:]
        if len(days) < UNCHANGED_BUSINESS_DAYS:
            continue
        recent = last[last["day"].isin(days)]
        # every origin currency present on all three days, each with one distinct value
        # (compared as stored text: identical means byte-identical in the store)
        groups = list(recent.groupby("origin_currency"))
        stuck = bool(groups) and all(
            len(g) == UNCHANGED_BUSINESS_DAYS and g["provider_fx_rate"].nunique() == 1
            for _, g in groups
        )
        if not stuck:
            continue
        lines = "\n".join(
            f"- {r.day} ({r.collected_at}) {r.origin_currency}: {r.provider_fx_rate}; source date "
            f"{r.provider_quote_timestamp}; artefact `{r.raw_payload_path}`"
            for r in recent.sort_values(["day", "origin_currency"]).itertuples()
        )
        alerts.append(Alert(
            f"{title_prefix} {cid}: source values unchanged for {UNCHANGED_BUSINESS_DAYS}+ business days",
            f"Benchmark `{cid}` gave identical values for every origin currency on its last "
            f"{UNCHANGED_BUSINESS_DAYS} business-day collections (Monday to Friday, UTC dates):\n\n"
            f"{lines}\n\nIf the source date has not advanced, the page itself may be stuck; if it has "
            "advanced but the values have not, the connector may be reading a static element. Check "
            "the archived payloads before changing anything. A public holiday (no holiday calendar "
            "is kept) can also cause this.",
            red=False,
        ))
    return alerts


def deliver(alerts: list[Alert], *, repo: str, token: str, run_url: str) -> bool:
    """Open or comment on one issue per alert. Returns False if any delivery failed."""
    import httpx  # only needed when actually delivering

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    api = f"https://api.github.com/repos/{repo}"
    ok = True
    with httpx.Client(headers=headers, timeout=30) as client:
        open_issues = client.get(f"{api}/issues", params={"state": "open", "per_page": 100})
        if open_issues.status_code != 200:
            print(f"report_failures: listing issues failed: HTTP {open_issues.status_code} {open_issues.text}", file=sys.stderr)
            return False
        by_title = {i["title"]: i["number"] for i in open_issues.json() if "pull_request" not in i}
        for a in alerts:
            body = f"{a.body}\n\nRun: {run_url}"
            if a.title in by_title:
                r = client.post(f"{api}/issues/{by_title[a.title]}/comments", json={"body": f"Still happening.\n\n{body}"})
            else:
                r = client.post(f"{api}/issues", json={"title": a.title, "body": body})
            if r.status_code not in (200, 201):
                print(f"report_failures: delivering {a.title!r} failed: HTTP {r.status_code} {r.text}", file=sys.stderr)
                ok = False
            else:
                print(f"report_failures: delivered {a.title!r} -> {r.json().get('html_url')}")
    return ok


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("--out", required=True)
    s.add_argument("--store-dir", default=str(STORE_DIR))
    c = sub.add_parser("check")
    c.add_argument("--before", required=True)
    c.add_argument("--store-dir", default=str(STORE_DIR))
    c.add_argument("--step", action="append", default=[], help="NAME=OUTCOME, e.g. tests=success")
    c.add_argument("--open-issues", action="store_true")
    c.add_argument("--now", help="ISO timestamp; defaults to the current time (used by the self-test)")
    c.add_argument("--title-prefix", default=TITLE_PREFIX)
    args = parser.parse_args(argv)

    store_dir = Path(args.store_dir)
    if args.cmd == "snapshot":
        Path(args.out).write_text(json.dumps(snapshot(store_dir), indent=1))
        return 0

    before = json.loads(Path(args.before).read_text())
    steps = dict(s.split("=", 1) for s in args.step)
    now = datetime.fromisoformat(args.now) if args.now else datetime.now(timezone.utc)
    alerts = evaluate(store_dir, before, connectors=list(CONNECTORS), steps=steps, now=now,
                      title_prefix=args.title_prefix)

    if not alerts:
        print("report_failures: healthy -- every connector wrote observed rows, nothing stale, every step succeeded")
        return 0
    for a in alerts:
        print(f"report_failures: {'RED ' if a.red else ''}{a.title}\n    {a.body}")

    delivered = True
    if args.open_issues:
        token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
        if not token or not repo:
            print("report_failures: --open-issues needs GITHUB_TOKEN and GITHUB_REPOSITORY", file=sys.stderr)
            delivered = False
        else:
            run_url = (f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{repo}"
                       f"/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}")
            delivered = deliver(alerts, repo=repo, token=token, run_url=run_url)

    return 1 if (any(a.red for a in alerts) or not delivered) else 0


if __name__ == "__main__":
    sys.exit(main())
