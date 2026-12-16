"""Round 12 analysis: is NRBT's NZD offset (CLAIMS I14) old?

Analysis only. Reads two archived artefacts and nothing else; fetches nothing; writes nothing
to store/.

1. NRBT's 2017-present history workbook, as archived on 2026-09-09
   (archive/nrbt/2026/09/09/0bca3100...json.gz; the file the backfill imported). MID block,
   columns AUD, NZD, USD (offsets as collect/backfill_nrbt_historical.py). Rows dated outside
   their sheet's own years are excluded, as the backfill does.
2. The 2023 manual audit's own benchmark figures, kept verbatim in each audit row's `notes`
   ("original audit AUD benchmark (200 AUD->TOP): x; NZD benchmark (200 NZD->TOP): y").
   An independent, undocumented reference for both origin currencies on the same dates.

Run: PYTHONPATH=. .venv/bin/python scratch/round-12/nrbt_nzd_history.py <out_dir_for_chart>
Prints Markdown to stdout; writes nrbt-nzd-history.svg to <out_dir_for_chart> if given.
"""
from __future__ import annotations

import glob
import io
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from collect.archive import read_archived_bytes
from collect.backfill_nrbt_historical import CURRENCY_OFFSETS, MID_BLOCK_START

ROOT = Path(__file__).resolve().parents[2]
HIST = ROOT / "archive/nrbt/2026/09/09/0bca3100bd6ac8a784b2d8f7fbace9588aaee644770905c603802fc9e06f0962.json.gz"
H3_DATES = ["2017-01-26", "2023-11-27", "2024-02-02", "2025-03-14", "2025-05-19", "2026-09-07"]
H3_SPAN = ("2025-05-19", "2025-06-04")
H6_DATES = ["2019-11-28", "2021-08-09"]
CCYS = ("AUD", "NZD", "USD")


def load_history() -> pd.DataFrame:
    book = pd.read_excel(io.BytesIO(read_archived_bytes(HIST)), sheet_name=None, header=None)
    rows = []
    for sheet, df in book.items():
        lo, hi = (int(x) for x in sheet.split(" to "))
        dates = pd.to_datetime(df.iloc[6:, 0], errors="coerce")
        for idx, date in dates.items():
            if pd.isna(date) or not (lo <= date.year <= hi):
                continue
            vals = {}
            for c in CCYS:
                v = pd.to_numeric(df.iloc[idx, MID_BLOCK_START + CURRENCY_OFFSETS[c]], errors="coerce")
                vals[c] = float(v) if pd.notna(v) else np.nan
            rows.append({"date": date.normalize(), "sheet": sheet, **vals})
    h = pd.DataFrame(rows).dropna(subset=list(CCYS))
    return h.sort_values(["date", "sheet"]).reset_index(drop=True)


def main(out_dir: Path | None) -> None:
    h = load_history()
    dup = h[h.duplicated("date", keep=False)]
    h1 = h.drop_duplicates("date", keep="last").set_index("date")  # same rule the old lookup used; H6 dates flagged
    h1["audusd"] = h1.USD / h1.AUD      # USD per AUD (TOP cancels)
    h1["nzdusd"] = h1.USD / h1.NZD      # USD per NZD
    h1["nzdaud"] = h1.AUD / h1.NZD      # AUD per NZD
    for c in ("AUD", "NZD", "USD", "nzdaud"):
        h1[f"d_{c}"] = np.log(h1[c]).diff() * 100   # % move against the previous published day

    p = print
    p(f"History rows (MID, AUD/NZD/USD all numeric): {len(h1)}, {h1.index.min().date()} to {h1.index.max().date()}. "
      f"Dates listed twice: {sorted(set(dup.date.dt.date.astype(str)))}.\n")

    # --- 1. Days on which one row moves alone ---------------------------------------------
    p("## 1. Days on which one row moves and the others do not\n")
    p("Move = change in that row's MID against the previous published day, in %. "
      "Flagged when one row moves 3% or more while the other two move under 1%.\n")
    p("| Date | AUD row | NZD row | USD row | AUD per NZD (cross) | Alone |\n|---|---|---|---|---|---|")
    big = []
    for dt, r in h1.iterrows():
        m = {c: r[f"d_{c}"] for c in ("AUD", "NZD", "USD")}
        if any(np.isnan(v) for v in m.values()):
            continue
        for c in m:
            others = [abs(v) for k, v in m.items() if k != c]
            if abs(m[c]) >= 3 and max(others) < 1:
                big.append((dt, c))
                p(f"| {dt.date()} | {m['AUD']:+.2f}% | {m['NZD']:+.2f}% | {m['USD']:+.2f}% | {r.nzdaud:.4f} | {c} |")
    alone = pd.Series([c for _, c in big]).value_counts().to_dict() if big else {}
    p(f"\nCount by row: {alone or 'none'}.\n")

    # --- 2. CLAIMS H3 dates -------------------------------------------------------------
    p("## 2. CLAIMS H3's dates: which rows moved\n")
    p("| Date | AUD row | NZD row | USD row | Implied NZD/USD | Implied AUD/USD |\n|---|---|---|---|---|---|")
    for d in H3_DATES:
        t = pd.Timestamp(d)
        if t not in h1.index:
            p(f"| {d} | not in history | | | | |")
            continue
        i = h1.index.get_loc(t)
        for j in (i, i + 1):
            r = h1.iloc[j]
            p(f"| {h1.index[j].date()} | {r.d_AUD:+.2f}% | {r.d_NZD:+.2f}% | {r.d_USD:+.2f}% | {r.nzdusd:.4f} | {r.audusd:.4f} |")
    span = h1.loc[H3_SPAN[0]:H3_SPAN[1]]
    before = h1.loc[:H3_SPAN[0]].iloc[-11:-1]
    after = h1.loc[H3_SPAN[1]:].iloc[1:11]
    p(f"\n**{H3_SPAN[0]} to {H3_SPAN[1]}** ({len(span)} published days) against the 10 published days either side:\n")
    p("| Row | Mean before | Mean in span | Mean after | Span vs average of before and after |\n|---|---|---|---|---|")
    for c, lab in (("AUD", "AUD row (AUD per TOP)"), ("NZD", "NZD row (NZD per TOP)"), ("USD", "USD row (USD per TOP)"),
                   ("nzdusd", "implied NZD/USD"), ("audusd", "implied AUD/USD")):
        b, s, a = before[c].mean(), span[c].mean(), after[c].mean()
        p(f"| {lab} | {b:.4f} | {s:.4f} | {a:.4f} | {(s / ((b + a) / 2) - 1) * 100:+.2f}% |")
    p("")

    # --- 3. Level of the cross over time --------------------------------------------------
    p("## 3. Implied rates by half-year (median of published days)\n")
    p("| Half-year | Days | Implied AUD/USD | Implied NZD/USD | AUD per NZD |\n|---|---|---|---|---|")
    hy = h1.groupby([h1.index.year, (h1.index.month > 6).astype(int) + 1])
    for (y, half), g in hy:
        p(f"| {y} H{half} | {len(g)} | {g.audusd.median():.4f} | {g.nzdusd.median():.4f} | {g.nzdaud.median():.4f} |")
    p("")

    # --- 4. 2023 audit benchmarks vs NRBT --------------------------------------------------
    obs = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(str(ROOT / "store/observations/2023-*.csv")))])
    aud = obs[obs.collection_method == "manual_audit"]
    # The audit's own benchmark, verbatim in `notes`. Wave audit1 states both currencies
    # ("AUD benchmark (200 AUD->TOP): x; NZD benchmark (200 NZD->TOP): y"); wave audit2 states
    # the row's own ("benchmark (200 AUD->TOP): x"). Kept per (date, comparison website,
    # currency): the audit read two websites a day, each with its own benchmark; never merged.
    pat = re.compile(r"benchmark \(200 (AUD|NZD)->TOP\): ([\d.]+)")
    ab = {}
    for _, r in aud.iterrows():
        for ccy, v in pat.findall(r.notes or ""):
            ab.setdefault((r.collected_at[:10], r.source_url, ccy), set()).add(float(v))
    multi = {k: v for k, v in ab.items() if len(v) > 1}
    pairs = {}
    for (d, site, ccy), v in ab.items():
        if len(v) == 1:
            pairs.setdefault((d, site), {})[ccy] = next(iter(v))
    rows = []
    for (d, site), v in sorted(pairs.items()):
        if set(v) != {"AUD", "NZD"} or pd.Timestamp(d) not in h1.index:
            continue
        a200, n200 = v["AUD"], v["NZD"]
        r = h1.loc[pd.Timestamp(d)]
        rows.append({"date": d, "site": site, "aud_ratio": (1 / r.AUD) / (a200 / 200), "nzd_ratio": (1 / r.NZD) / (n200 / 200),
                     "audit_cross": n200 / a200, "nrbt_cross": r.nzdaud})
    x = pd.DataFrame(rows)
    x["cross_gap"] = (x.nrbt_cross / x.audit_cross - 1) * 100
    x["aud_gap"] = (x.aud_ratio - 1) * 100
    x["nzd_gap"] = (x.nzd_ratio - 1) * 100
    x["month"] = x.date.str[:7]
    p("## 4. July–August 2023 (and the whole audit): NRBT against the audit's own benchmarks\n")
    p(f"Audit (date, website, currency) benchmarks: {len(ab)}; conflicting within one (excluded): {len(multi)}; "
      f"on an NRBT published day: {len(x)} ({x.date.nunique()} dates). Websites: {sorted(x.site.unique())}.\n")
    p("NRBT vs audit = NRBT's TOP per unit / the audit's TOP per unit − 1. Cross gap = NRBT's AUD-per-NZD / the audit's − 1 "
      "(the TOP level cancels, so this isolates NZD against AUD).\n")
    p("| Month | Days | NRBT vs audit, AUD (median) | NRBT vs audit, NZD (median) | Cross gap (median) | Cross gap range |\n|---|---|---|---|---|---|")
    for (mth, site), g in x.groupby(["month", "site"]):
        p(f"| {mth}, {site.split('//')[1].strip('/')} | {len(g)} | {g.aud_gap.median():+.2f}% | {g.nzd_gap.median():+.2f}% | {g.cross_gap.median():+.2f}% | "
          f"{g.cross_gap.min():+.2f}% to {g.cross_gap.max():+.2f}% |")
    for site, g in x.groupby("site"):
        g2 = g[g.month.isin(["2023-03", "2023-04"])]
        p(f"| **Mar–Apr 2023, {site.split('//')[1].strip('/')}** | {len(g2)} | {g2.aud_gap.median():+.2f}% | {g2.nzd_gap.median():+.2f}% | "
          f"**{g2.cross_gap.median():+.2f}%** | {g2.cross_gap.min():+.2f}% to {g2.cross_gap.max():+.2f}% |")
    for site, g in x.groupby("site"):
        g2 = g[g.month.isin(["2023-07", "2023-08"])]
        p(f"| **Jul–Aug 2023, {site.split('//')[1].strip('/')}** | {len(g2)} | {g2.aud_gap.median():+.2f}% | {g2.nzd_gap.median():+.2f}% | "
          f"**{g2.cross_gap.median():+.2f}%** | {g2.cross_gap.min():+.2f}% to {g2.cross_gap.max():+.2f}% |")
    ja = x[x.month.isin(["2023-07", "2023-08"])]
    p(f"| **Jul–Aug 2023, both** | {len(ja)} | {ja.aud_gap.median():+.2f}% | {ja.nzd_gap.median():+.2f}% | **{ja.cross_gap.median():+.2f}%** | "
      f"{ja.cross_gap.min():+.2f}% to {ja.cross_gap.max():+.2f}% |")
    p("")

    # --- 5. Round 4's 0.44 by origin -------------------------------------------------------
    t = pd.read_csv(ROOT / "scratch/round-04/task_c_full_comparison.csv").dropna(subset=["cost_pct_nrbt", "cost_pp_paper"])
    t["gap"] = t.cost_pct_nrbt - t.cost_pp_paper
    t["month"] = t.date.str[:7]
    p("## 5. Round 4's gap (NRBT-based cost − audit's Cost_PP), split by origin\n")
    p(f"All matched rows: n = {len(t)}, mean {t.gap.mean():+.3f}, median {t.gap.median():+.3f} points (Round 4: −0.44).\n")
    p("| Origin | Rows | Mean | Median |\n|---|---|---|---|")
    for o, g in t.groupby("origin_currency"):
        p(f"| {o} | {len(g)} | {g.gap.mean():+.3f} | {g.gap.median():+.3f} |")
    p("\n| Origin, month | Rows | Mean |\n|---|---|---|")
    for (o, mth), g in t.groupby(["origin_currency", "month"]):
        p(f"| {o} {mth} | {len(g)} | {g.gap.mean():+.3f} |")
    p("")

    if out_dir:
        chart(h1, out_dir)


def chart(h1: pd.DataFrame, out_dir: Path) -> None:
    """Three stacked panels, one y-scale each (never a dual axis), as a plain SVG: no plotting
    dependency. Drawn exactly as published, H3 dates included."""
    W, PH, L, R, T, GAP = 760, 150, 62, 16, 80, 34
    H = T + 3 * PH + 2 * GAP + 60
    x0, x1 = h1.index.min(), h1.index.max()
    X = lambda d: L + (d - x0) / (x1 - x0) * (W - L - R)
    ink, ink2, grid, band = "#191919", "#666666", "#e6e6e6", "#f2f2f2"
    panels = [("audusd", "Implied AUD/USD (USD per AUD)", "#257de0"),
              ("nzdusd", "Implied NZD/USD (USD per NZD)", "#f47230"),
              ("nzdaud", "Implied AUD per NZD (the cross)", "#008a17")]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="system-ui, sans-serif"><rect width="100%" height="100%" fill="#ffffff"/>',
         f'<text x="{L}" y="22" font-size="14" fill="{ink}">NRBT history file (MID): rates implied by its own AUD, NZD and USD rows, 2017–2026</text>',
         f'<text x="{L}" y="40" font-size="11" fill="{ink2}">One row divided by another, so the paʻanga cancels. Shaded: the 2023 audit windows.</text>',
         f'<text x="{L}" y="55" font-size="11" fill="{ink2}">Drawn as published; the spikes are CLAIMS H3 dates.</text>']
    for k, (col, title, colour) in enumerate(panels):
        top = T + k * (PH + GAP)
        v = h1[col]
        lo, hi = float(v.quantile(0.0)), float(v.quantile(1.0))
        pad = (hi - lo) * 0.05
        lo, hi = lo - pad, hi + pad
        Y = lambda y: top + 18 + (hi - y) / (hi - lo) * (PH - 18)
        s.append(f'<text x="{L}" y="{top + 10}" font-size="12" fill="{ink}">{title}</text>')
        for lo_d, hi_d in (("2023-03-01", "2023-04-30"), ("2023-07-01", "2023-08-31")):
            xa, xb = X(pd.Timestamp(lo_d)), X(pd.Timestamp(hi_d))
            s.append(f'<rect x="{xa:.1f}" y="{top + 18}" width="{xb - xa:.1f}" height="{PH - 18}" fill="{band}"/>')
        for tick in np.linspace(lo + pad, hi - pad, 4):
            s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(tick):.1f}" y2="{Y(tick):.1f}" stroke="{grid}"/>'
                     f'<text x="{L - 6}" y="{Y(tick) + 4:.1f}" font-size="10" fill="{ink2}" text-anchor="end">{tick:.2f}</text>')
        pts = " ".join(f"{X(d):.1f},{Y(y):.1f}" for d, y in v.items())
        s.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="1.5" stroke-linejoin="round"/>')
    base = T + 3 * PH + 2 * GAP
    for yr in range(x0.year + 1, x1.year + 1):
        xx = X(pd.Timestamp(f"{yr}-01-01"))
        s.append(f'<text x="{xx:.1f}" y="{base + 16}" font-size="10" fill="{ink2}" text-anchor="middle">{yr}</text>')
    s.append(f'<text x="{L}" y="{H - 12}" font-size="10" fill="{ink2}">Source: archive/nrbt/2026/09/09/0bca3100… (NRBT history workbook, fetched 2026-09-09). '
             f'Script: scratch/round-12/nrbt_nzd_history.py</text></svg>')
    (out_dir / "nrbt-nzd-history.svg").write_text("\n".join(s), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
