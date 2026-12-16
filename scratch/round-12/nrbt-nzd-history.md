# Is NRBT's NZD offset old?

Round 12 analysis, 2026-12-16, following up CLAIMS I14. **Analysis only.** It uses two archived
artefacts and makes no fetches. It changes no cost definition and adds no stored rows. Recorded
in CLAIMS I14 (updated) and H3 (updated).

- Script: `scratch/round-12/nrbt_nzd_history.py`.
- Tables: `scratch/round-12/nrbt-nzd-history-tables.md`. Every figure below comes from there.
- Chart: `scratch/round-12/nrbt-nzd-history.svg`, written by the script (committed with the
  maintainer's one-off approval for an `.svg` under `scratch/`). Rerun the script with an output folder to
  regenerate it.

## 1. Sources

1. **NRBT's 2017–2026 history workbook**, as archived on 2026-09-09
   (`archive/nrbt/2026/09/09/0bca3100…`).
   - This is the file the backfill imported.
   - The analysis uses the MID block for AUD, NZD and USD: 2,378 dates, from 3 January 2017 to
     9 September 2026.
   - Rows dated outside their sheet's own years are excluded, as the backfill excludes them.
   - Two dates appear twice (CLAIMS H6). For those, the last row is used, which is the rule
     the old lookup used.
2. **The 2023 manual audit's own benchmark figures**, kept verbatim in each audit row's `notes`.
   - Audit wave 1 states both currencies on each row. Wave 2 states the row's own currency.
   - They are kept per date, per comparison website and per currency, and never merged. The
     audit read two websites a day, and each had its own benchmark.
   - The method behind them is undocumented. They are the only independent NZD reference this
     project holds for any date before December 2026.

**The test.** NRBT quotes AUD, NZD and USD against the paʻanga. Dividing one row by another
cancels the paʻanga and gives three implied rates: AUD/USD, NZD/USD, and the cross (AUD per
NZD). There is no independent historical NZD/USD, so the history can only be tested for internal
consistency over time. The exception is the 2023 audit windows (§3).

## 2. CLAIMS H3's jumps are moves in the NZD row alone

Over the whole file, the check flagged every day on which one row moved 3% or more while the
other two moved under 1%. **Ten days were flagged, and all ten were in the NZD row.** The AUD and
USD rows never moved alone like this.

| H3 date | AUD row | NZD row | USD row | Next published day, NZD row |
|---|---|---|---|---|
| 27 Nov 2023 | −0.23% | **−5.49%** | +0.14% | +5.02% (28 Nov) |
| 2 Feb 2024 | −0.02% | **−5.08%** | 0.00% | +5.64% (5 Feb) |
| 14 Mar 2025 | +0.30% | **−4.89%** | −0.12% | +4.68% (17 Mar) |
| 19 May 2025 | +0.13% | **−9.91%** | +0.07% | reverts +9.38% on 5 Jun |
| 7 Sep 2026 | +0.03% | **−10.63%** | 0.00% | +10.74% (8 Sep) |

The moves are in NZD per TOP; a fall means more TOP per NZD. Each spike reverts on the next
published day. The 19 May 2025 spike reverts after 12 published days.

**The 19 May – 4 June 2025 span**, against the 10 published days on either side:

| Row | Change |
|---|---|
| AUD | +0.19% |
| USD | −0.14% |
| NZD | **−8.95%** |
| Implied NZD/USD | **+9.67%** |

So in that span, NRBT's own rows say the New Zealand dollar rose almost 10% against the US
dollar while the Australian dollar did not move.

**The exception is 26 January 2017.** H3 lists it as an NZD jump, but on that day all three rows
fell together: AUD −13.5%, NZD −14.0%, USD −13.8%. All three recovered the next day. The implied
cross rates hardly moved (AUD/USD 0.7562; NZD/USD 0.7252). That is a move in the whole table, or
in the paʻanga itself, not in the NZD row. H3's note that AUD also moved about 14.5% that day
already hinted at this.

**What this shows.**

- **The cause is still not known.** This does not settle whether the cause is NRBT's own
  figures or how the backfill read them. One thing points away from a backfill read error: the
  AUD and USD columns, read by the same code from the same rows, are unaffected.
- **Interpretation:** isolated, short-lived errors in NRBT's published NZD row look likely. They
  are not established.

## 3. Did the December 2026 offset exist in 2023? No, against the audit's benchmarks

The test pairs the audit's own AUD and NZD benchmarks with NRBT's published rates for the same
date and the same comparison website. There are 47 such pairs, on 28 dates; only 12 of them fall
in July–August 2023.

The **cross gap** is NRBT's AUD-per-NZD divided by the audit's, minus 1. The paʻanga cancels, so
the cross gap isolates NZD against AUD. This is the same quantity that is offset by about
+1.0–1.35% in December 2026.

| Window | Pairs | Cross gap (median) | Range |
|---|---|---|---|
| Mar–Apr 2023, saverpacific.com | 17 | −0.49% | −1.39% to +0.13% |
| Mar–Apr 2023, sendmoneypacific.org | 18 | −0.33% | −1.51% to +0.66% |
| **Jul–Aug 2023, both websites** | **12** | **−0.34%** | −1.19% to +0.83% |

**The offset was not there in 2023.** In both audit windows, NRBT's NZD was, if anything, about a
third of a percent *less* generous relative to its AUD than the audit's benchmark. In December
2026 it is 1.0–1.35% *more* generous.

**Its share of Round 4's 0.44-point gap is none.** Split by origin currency, Round 4's 780
matched rows give:

| Origin | NRBT-based cost minus the audit's Cost_PP |
|---|---|
| AUD | −0.25 points (mean) |
| NZD | −0.64 points (mean) |

- NZD runs 0.39 points further below the audit than AUD does.
- That matches the 2023 cross gap of about −0.34% in both size and direction. NRBT's NZD being
  slightly less generous than the audit's makes NRBT-based NZD costs slightly lower.
- An offset in December 2026's direction would have pushed NZD costs *above* the audit's.

So the NZD-versus-AUD part of the 0.44 is explained by a small 2023 difference in the opposite
direction to today's offset. The common part, about −0.25 points, sits in both currencies. It is
the difference in the paʻanga's level between NRBT and the audit's undocumented benchmark. It is
not an NZD effect.

**Caveats.**

- The audit's benchmark method is undocumented.
- July–August has only 12 pairs.
- So "absent in 2023" means absent against that reference. It is not checked against market
  data.

## 4. When did it start? The file cannot say

- **Daily noise is too large.** NRBT's cross rate moves by up to about 1% on ordinary days, in
  both directions. Those moves are mostly reversed within two weeks, so a lasting step of about
  1% cannot be told apart from noise using NRBT alone. A search for NZD-only moves of 0.8% or
  more that did not reverse found nothing clear apart from the H3 spikes.
- **The big 2025–26 fall in the cross is mostly real.** The cross fell from about 0.92 AUD per
  NZD (2023–2025 H1, by half-year median) to 0.83–0.84 in 2026. NRBT's AUD/USD rose from 0.63
  to 0.70 while its NZD/USD stayed near 0.58–0.59. This is the largest sustained change in the
  file. The December 2026 figures show it is mostly real:

  | Source, 16 Dec 2026 | AUD per NZD |
  |---|---|
  | RBF | 0.8335 |
  | CBS | 0.8325 |
  | ANZ midpoint | 0.8348 |
  | NRBT | 0.8415 |

  The other banks put the cross at the same low level as NRBT. NRBT sits about 1% above them,
  which is the I14 offset. The offset is a small part of that fall, not the fall itself.
- **So the onset lies somewhere** between August 2023 (absent) and 10 December 2026 (present: on
  10 December NRBT's NZD/USD was 1.2% above RBF's). The archive cannot narrow this. RBF has no
  public history (CLAIMS I2).
- **A source that could narrow it:** CBS's history workbook, 2008–2026 (CLAIMS I13). It has AUD
  and NZD against the tala, so its daily AUD-per-NZD cross can be compared with NRBT's on every
  shared date. It cannot give NZD/USD, because the triage summary records only AUD and NZD
  columns. The cross is still the quantity that is offset.

  The file was already fetched in Round 11 triage. It is **not archived under `archive/`**.
  Only its summary (`scratch/round-11/triage/cbs/xlsx-summary.txt`) is committed. Using it means
  either the CBS history import (deferred to a later round) or a one-off archived fetch. Both
  are your call.

## 5. What this does not change

- No cost definition, benchmark or stored row has changed.
- The H3 rows are still drawn as published.
- The site note on NZD→Tonga costs (pushed in 3300903) says the offset was checked on 10–16
  December 2026, and that is still accurate. It does not claim the offset is older. On this
  evidence, it should not be read back into 2023 costs.

## 6. Options, not acted on

- (a) Compare NRBT's and CBS's AUD-per-NZD cross over 2017–2026 to date the offset's onset. This
  needs the CBS history to be archived first: either the deferred import, or one fetch of the
  workbook.
- (b) Mark the five NZD-only H3 spikes in the store's analysis outputs as "suspected NRBT
  publication errors". That would be a methodology change and needs a plan. They are already
  drawn with a note.
- (c) Nothing further until the fortnight's rerun of the consistency script (around
  30 December).

**My recommendation is (c) now, and (a) as part of the CBS history import** when you schedule
it, since that import was already deferred to a later round.
