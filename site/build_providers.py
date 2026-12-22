"""Reader-facing provider table for the Coverage page, generated from PROVIDERS.md at build time.

Round 13 (scratch/round-13/plan-site-pre-publication.md, approved 2026-12-19). Run by
site/prep.sh: `python site/build_providers.py <repo root> <out json>`.

Only the register's fixed columns are read (type, AU origin, NZ origin, account required,
CAPTCHA/bot wall, robots.txt, tier, date checked). The free-text Notes column is never read: it
holds working notes and internal references. Whether a provider is collected now comes from the
collector's registry and the store, never from the register's text.

A row the fixed rule cannot place is shown as "Not classified" with a pointer to the full
register, and listed in a build warning, so nothing is guessed.
"""
import csv
import json
import re
import sys
from pathlib import Path

TYPE_PLAIN = {"bank": "Bank", "global mto": "Money transfer company", "corridor specialist": "Pacific specialist"}
METHOD_PLAIN = {
    "public_quote": "A public calculator on its website gives a quote without an account",
    "rendered_quote": "A public calculator on its website gives a quote without an account (read in an automated browser)",
    "client_api": "Its published exchange rate and fees can be read without an account",
    "published_tariff": "Its published exchange rate and fees can be read without an account",
}
UNCONFIRMED_PREFIXES = ("unconfirmed", "inferred", "unverified", "presumed", "not stated", "unknown",
                        "not checked", "per other", "per third")


def clean(s):
    return re.sub(r"[*`]", "", s).strip()


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def tables(md):
    """Yield (header cells, row cells) for every row of every pipe table under the provider sections."""
    section, header = None, None
    for line in md.splitlines():
        if line.startswith("## "):
            section, header = line[3:].strip(), None
            continue
        if not line.startswith("|"):
            header = None
            continue
        # Split on unescaped pipes only: a cell may contain "\|" (e.g. a quoted page title).
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if header is None:
            header = cells
        elif set("".join(cells)) <= set("-: "):
            continue
        else:
            yield section, header, cells


def origin(au, nz):
    out = []
    for label, v in (("Australia", au), ("New Zealand", nz)):
        v = clean(v).lower()
        if v.startswith("y"):
            out.append(label)
        elif v.startswith(UNCONFIRMED_PREFIXES):
            out.append(f"{label} (unconfirmed)")
    return "; ".join(out) or "Not established"


def cap(s):
    return s[:1].upper() + s[1:]


def reasons(acct, captcha, robots, fx_table="", calculator=""):
    acct, captcha, robots = clean(acct).lower(), clean(captcha).lower(), clean(robots).lower()
    fx_table, calculator = clean(fx_table).lower(), clean(calculator).lower()
    out = []
    if captcha.startswith("y") or "403" in captcha:
        out.append("blocks automated access")
    if robots.startswith("n ") or robots.startswith("n—") or robots == "n" or robots.startswith("n —"):
        out.append("its site asks automated collectors not to read it")
    if robots.startswith("n/a") or robots.startswith("could not fetch") or "does not resolve" in robots:
        out.append("no website the collector could read")
    if acct.startswith("y"):
        out.append("an account is needed to see prices")
    if acct.startswith("de facto"):
        out.append("sending is arranged by hand, with no public price")
    # Only when no other reason is recorded: no FX table and no calculator on the pages checked.
    if not out and re.match(r"n\b(?!/)", fx_table) and re.match(r"n\b(?!/)", calculator):
        out.append("no public price found on the pages checked")
    return out


def classify(tier, acct, captcha, robots, fx_table="", calculator=""):
    """(observable, reason, placed) from the register's tier text and fixed columns."""
    t = clean(tier)
    if t.lower().startswith("not yet established"):
        return "Not yet established", "The evidence recorded so far does not settle it", True
    if t.lower().startswith("not collected: terms prohibit"):  # maintainer decision, CLAUDE.md §1.5
        return "Observable; its terms prohibit collecting", "Its terms of use prohibit automated collection", True
    unconfirmed = bool(re.search(r"provisional|probable|borderline", t, re.I))
    if t.upper().startswith("UNRESOLVED"):
        r = reasons(acct, captcha, robots, fx_table, calculator)
        return "Not collected: unresolved", (cap("; ".join(r)) if r else "Not yet established"), bool(r)
    m = re.match(r"(\d)(?!/)", t)
    if not m:
        return "Not yet established", "Not yet established", False
    lead = m.group(1)
    if lead in ("1", "2"):
        why = METHOD_PLAIN["public_quote"] if lead == "2" else METHOD_PLAIN["published_tariff"]
        if unconfirmed:
            why = why.replace(" gives a quote", " probably gives a quote").replace(" can be read", " can probably be read")
        return ("Probably observable; not collected" if unconfirmed else "Observable; not collected yet"), why, True
    # lead == "3"
    r = reasons(acct, captcha, robots, fx_table, calculator)
    if re.search(r"\bWas [12]\b", t):
        r = ["was collected; reclassified on 13 December 2026 (see above)"] + r
    label = "Probably cannot be observed" if unconfirmed else "Cannot be observed"
    if r:
        return label, cap("; ".join(r)), True
    return label, "Not yet established", False


def main(root, out):
    root, out = Path(root), Path(out)
    md = (root / "PROVIDERS.md").read_text()
    manifest = json.loads((out.parent / "manifest.json").read_text())
    active = set(manifest["active_connectors"])
    # Which provider ids are collected now: an active connector with an observed row in the newest
    # store file. provider_id -> collection_method of that row.
    newest = sorted((out.parent / "store").glob("*.csv"))[-1]
    collected = {}
    with newest.open(newline="") as f:
        for r in csv.DictReader(f):
            if r["connector_id"] in active and not r["connector_id"].startswith("benchmarks.") \
                    and r["availability_status"] == "observed":
                prev = collected.get(r["provider_id"], ("", ""))
                if r["collected_at"] >= prev[1]:
                    collected[r["provider_id"]] = (r["collection_method"], r["collected_at"])

    rows, warnings, seen = [], [], set()
    for section, header, cells in tables(md):
        if section not in ("Banks", "Global MTOs", "Pacific corridor specialists"):
            continue
        h = {name: i for i, name in enumerate(header)}
        get = lambda col: cells[h[col]] if h.get(col) is not None and h[col] < len(cells) else ""
        name, typ = clean(get("Provider")), clean(get("Type"))
        if typ.lower().startswith("same entity"):
            continue
        tier = get("Tier")
        dates = re.findall(r"\d{4}-\d{2}-\d{2}", get("Date checked"))
        pid = slug(name)
        last_collected = None
        seen.add(pid)
        if pid in collected:
            method, last = collected[pid]
            obs, why, placed = "Collected now", METHOD_PLAIN.get(method, method), True
            dates = []
            last_collected = last
        else:
            obs, why, placed = classify(tier, get("Account required?"), get("CAPTCHA/bot wall?"),
                                        get("robots.txt permits?"), get("Public FX table?"),
                                        get("Public calculator?"))
        if not placed:
            warnings.append(f"{name}: tier cell {clean(tier)[:70]!r}")
        type_key = next((k for k in TYPE_PLAIN if typ.lower().startswith(k)), None)
        rows.append({
            "provider": name,
            "type": TYPE_PLAIN[type_key] if type_key else typ,
            "from": origin(get("AU origin"), get("NZ origin")),
            "observable": obs,
            "reason": why,
            "date_checked": max(dates) if dates else None,
            "collected": pid in collected,
            "last_collected": last_collected,   # UTC timestamp of the newest price; the page shows its Sydney date
        })
    for pid in collected:
        if pid not in seen:
            warnings.append(f"collected provider {pid!r} has no row in PROVIDERS.md")
    out.write_text(json.dumps({"providers": rows, "unplaced": warnings}, indent=1))
    print(f"build_providers: {len(rows)} providers, {sum(r['observable'] == 'Collected now' for r in rows)} collected now")
    for w in warnings:
        print(f"build_providers: WARNING not placed by the fixed rule: {w}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
