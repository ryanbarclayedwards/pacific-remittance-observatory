"""Round 12 analysis: are the three benchmarks (NRBT, RBF, CBS) the same kind of rate?

Analysis only. Reads archived files with the connectors' own parsers; fetches nothing;
writes nothing to store/. Prints Markdown tables to stdout.

Run: PYTHONPATH=. .venv/bin/python scratch/round-12/benchmark_consistency.py > scratch/round-12/benchmark-consistency-tables.md
"""
import glob
import gzip
import json
import re
import statistics
from datetime import datetime
from pathlib import Path

from collect.benchmarks.cbs.connector import parse_page as cbs_parse
from collect.benchmarks.nrbt.connector import parse_last_updated, parse_rates as nrbt_parse
from collect.benchmarks.rbf.connector import parse_rates as rbf_parse

ROOT = Path(__file__).resolve().parents[2]
CBS_NAMES = {"United States Dollar": "USD", "Australian Dollar": "AUD", "New Zealand Dollar": "NZD",
             "Fijian Dollar": "FJD"}


def load(path):
    d = json.load(gzip.open(path))
    return d, d.get("body_text") or d.get("body")


def short(path):
    return Path(path).name[:12]


# Each bank: {publication date (ISO): {"rates": {ccy: foreign units per 1 home unit}, "src": [...]}}
banks = {"nrbt": {}, "rbf": {}, "cbs": {}}
conflicts = []


def put(bank, date, rates, src):
    slot = banks[bank].setdefault(date, {"rates": rates, "src": []})
    if slot["rates"] != rates:
        conflicts.append((bank, date, src))
    slot["src"].append(src)


for f in sorted(glob.glob(str(ROOT / "archive/nrbt/**/*.json.gz"), recursive=True)):
    d, b = load(f)
    try:
        x = nrbt_parse(b)
    except Exception:
        continue  # the same failures the connector recorded as error rows
    date = datetime.strptime(parse_last_updated(b), "%d %B %Y").date().isoformat()
    put("nrbt", date, {k: v["mid"] for k, v in x.items()}, short(f))

for f in sorted(glob.glob(str(ROOT / "archive/rbf/**/*.json.gz"), recursive=True)):
    d, b = load(f)
    t, r = rbf_parse(b)
    put("rbf", datetime.strptime(t, "%d %B %Y").date().isoformat(), r, short(f))

cbs_files = [(f, False) for f in sorted(glob.glob(str(ROOT / "archive/cbs/**/*.json.gz"), recursive=True))]
cbs_files += [(f, True) for f in sorted(glob.glob(str(ROOT / "scratch/round-11/triage/cbs/*.body")))]
for f, triage in cbs_files:
    b = open(f, encoding="utf-8", errors="replace").read() if triage else load(f)[1]
    try:
        t, r, _ = cbs_parse(b)
    except Exception:
        continue  # triage fetches of other CBS pages (no orientation heading)
    r = {CBS_NAMES[k]: v for k, v in r.items() if k in CBS_NAMES}
    put("cbs", datetime.strptime(t, "%d %b %Y").date().isoformat(), r,
        ("triage " if triage else "") + short(f))

# ANZ: one rates feed per run, keyed by the run's UTC date (the date its costs are paired on).
anz = {}
for f in sorted(glob.glob(str(ROOT / "archive/anz-australia/**/*.json.gz"), recursive=True)):
    d, b = load(f)
    m = re.match(r"^\s*getFxRates\((.*)\)\s*;?\s*$", b or "", re.S)
    if not m:
        continue
    j = json.loads(m.group(1))
    run_date = d["fetched_at"][:10]
    anz.setdefault(run_date, {"rates": j["rates"], "eff": j["effectiveDate"], "src": short(f)})


def anz_mid(day, ccy):
    r = anz[day]["rates"][ccy]
    return (r["ttbuy"] + r["ttsel"]) / 2


def pct(a, b):
    return (a / b - 1) * 100


out = []
p = out.append

p("## Sources read\n")
p("| Bank | Publication date | Archived files (sha256 prefix) |\n|---|---|---|")
for bank in banks:
    for date in sorted(banks[bank]):
        p(f"| {bank} | {date} | {', '.join(banks[bank][date]['src'])} |")
for day in sorted(anz):
    p(f"| anz-australia (rates feed) | run {day}, feed effective {anz[day]['eff']} | {anz[day]['src']} |")
p(f"\nConflicting rates for the same bank and publication date: {conflicts or 'none'}\n")

common = sorted(set(banks["nrbt"]) & set(banks["rbf"]) & set(banks["cbs"]))
two = sorted((set(banks["nrbt"]) & set(banks["rbf"])) - set(common))


def implied_usd(bank, day, origin):
    """USD per 1 unit of origin, from one bank's own two rates (home currency cancels)."""
    r = banks[bank][day]["rates"]
    return r["USD"] / r[origin]


for origin in ("AUD", "NZD"):
    p(f"## Implied {origin}/USD (USD per 1 {origin})\n")
    p(f"Each bank's USD rate divided by its {origin} rate. The bank's own currency cancels, so this "
      "tests whether the banks' foreign-currency rows come from the same market, not the level of "
      "the bank's own currency.\n")
    p("| Date | NRBT | RBF | CBS | ANZ midpoint* | NRBT vs median of 3 | RBF vs median | CBS vs median | ANZ* vs median |")
    p("|---|---|---|---|---|---|---|---|---|")
    for day in common + two:
        vals = {b: implied_usd(b, day, origin) for b in banks if day in banks[b]}
        med = statistics.median(vals.values())
        if day in anz:
            a = anz_mid(day, "USD") if origin == "AUD" else anz_mid(day, "USD") / anz_mid(day, "NZD")
        else:
            a = None
        cells = [f"{vals[b]:.5f}" if b in vals else "–" for b in ("nrbt", "rbf", "cbs")]
        devs = [f"{pct(vals[b], med):+.2f}%" if b in vals else "–" for b in ("nrbt", "rbf", "cbs")]
        label = day + ("" if day in common else " (two banks)")
        p(f"| {label} | {' | '.join(cells)} | {f'{a:.5f}' if a else '–'} | {' | '.join(devs)} | "
          f"{f'{pct(a, med):+.2f}%' if a else '–'} |")
    p("")

p("\\* ANZ midpoint = (ttbuy + ttsel) / 2 from the rates feed the same run archived, computed here "
  "for this analysis only. ANZ does not publish a mid. For NZD/USD it is ANZ's AUD/USD midpoint "
  "divided by its AUD/NZD midpoint. The feed is stamped about 19:30 UTC the day before the run.\n")

# Destination currencies per USD: issuer vs other banks' crosses vs ANZ.
p("## Pacific currencies per USD: issuing bank, other banks' cross rates, ANZ\n")
p("Units of the Pacific currency per 1 USD. The issuing bank's figure is 1 / its USD rate. "
  "NRBT publishes FJD and WST against TOP, and CBS publishes FJD against WST, so each can be "
  "turned into a per-USD figure through that bank's own USD rate. Differences are against the issuer.\n")
p("| Date | Currency | Issuer | Issuer's rate | Other bank's cross | vs issuer | ANZ midpoint* | ANZ* vs issuer |")
p("|---|---|---|---|---|---|---|---|")


def per_usd(bank, day, ccy):
    r = banks[bank][day]["rates"]
    home = {"nrbt": "TOP", "rbf": "FJD", "cbs": "WST"}[bank]
    if ccy == home:
        return 1 / r["USD"]
    if ccy not in r:
        return None
    return r[ccy] / r["USD"]


for day in common:
    for ccy, issuer in (("TOP", "nrbt"), ("FJD", "rbf"), ("WST", "cbs")):
        iss = per_usd(issuer, day, ccy)
        a = anz_mid(day, ccy) / anz_mid(day, "USD") if day in anz else None
        others = [(b, per_usd(b, day, ccy)) for b in banks if b != issuer and per_usd(b, day, ccy)]
        if not others:
            others = [(None, None)]
        for b, v in others:
            p(f"| {day} | {ccy} | {issuer.upper()} | {iss:.4f} | "
              f"{f'{b.upper()} {v:.4f}' if v else 'none published'} | {f'{pct(v, iss):+.2f}%' if v else '–'} | "
              f"{f'{a:.4f}' if a else '–'} | {f'{pct(a, iss):+.2f}%' if a else '–'} |")
p("")

# Direct Pacific crosses.
p("## Pacific cross rates\n")
p("| Date | Cross | Published directly | Via the two issuers' USD rates | ANZ midpoints* |")
p("|---|---|---|---|---|")
for day in common:
    n, r, c = (banks[b][day]["rates"] for b in ("nrbt", "rbf", "cbs"))
    rows = [
        ("FJD per TOP", f"NRBT {n['FJD']:.4f}", n["USD"] / r["USD"], "FJD", "TOP"),
        ("WST per TOP", f"NRBT {n['WST']:.4f}", n["USD"] / c["USD"], "WST", "TOP"),
        ("FJD per WST", f"CBS {c['FJD']:.5f}", c["USD"] / r["USD"], "FJD", "WST"),
    ]
    for name, direct, via, num, den in rows:
        a = anz_mid(day, num) / anz_mid(day, den) if day in anz else None
        p(f"| {day} | {name} | {direct} | {via:.4f} | {f'{a:.4f}' if a else '–'} |")
p("")

# ANZ cost decomposition.
p("## ANZ (Australia): cost against each benchmark, split in two\n")
p("ttsel / benchmark = (ANZ midpoint / benchmark) × (ttsel / ANZ midpoint). The first factor is "
  "where ANZ's own centre sits against the central bank; the second is ANZ's selling margin off "
  "its own centre. Fee is zero on all three corridors, so cost = 1 − ttsel / benchmark.\n")
p("| Run date | Corridor | Benchmark (per AUD) | ANZ ttsel | Cost | ANZ midpoint vs benchmark | ttsel vs ANZ midpoint | ANZ ttbuy–ttsel spread |")
p("|---|---|---|---|---|---|---|---|")
for day in sorted(set(anz) & set(common)):
    for ccy, bank in (("TOP", "nrbt"), ("FJD", "rbf"), ("WST", "cbs")):
        bench = 1 / banks[bank][day]["rates"]["AUD"]
        rr = anz[day]["rates"][ccy]
        mid = anz_mid(day, ccy)
        p(f"| {day} | AUD→{ccy} | {bank.upper()} {bench:.4f} | {rr['ttsel']:.4f} | "
          f"{(1 - rr['ttsel'] / bench) * 100:.2f}% | {pct(mid, bench):+.2f}% | {pct(rr['ttsel'], mid):+.2f}% | "
          f"{pct(rr['ttbuy'], rr['ttsel']):.2f}% |")
p("")
print("\n".join(out))
