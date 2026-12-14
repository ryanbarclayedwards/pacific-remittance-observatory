# Report 10 (reports/10-providers.md), §5 only: decisions for the maintainer

Extracted from the report; decisions marked as the maintainer made them on 2026-12-14. Section references (§3.2 and so on) are to that report.

## 5. Decisions I did not make

1. **[DECIDED 2026-12-14: no. GitHub Pages has never been enabled, so nothing is served. `site.yml` is not to be run. Publishing waits until collection has been stable for a while and the maintainer has done a page-by-page pass; the maintainer will say when.]** **Deploy the site.** The changes in §3.5 and the BNZ section are on `main`, but the site is
   built and served only when `site.yml` is run by hand (CLAUDE.md §2.3: deployment currently
   switched off). *Options:* (a) run it now; (b) wait for the first scheduled run's rows, so the
   site shows two runs of the new connectors. *Trade-off:* (a) publishes the corrected wording
   sooner; (b) waits a day at most and shows more than one run. **Recommendation: (b),** then
   run it. This report does not know what, if anything, is currently served.
2. **[DECIDED 2026-12-14: (b). I10's ANZ result is provisional until a scheduled run confirms it.]** **Whether the manual and scheduled runs agree for ANZ.** Only the manual run exists (§3.2),
   and both were expected to use the same runner type. *Options:* (a) accept the manual run as
   the test of CLAIMS I10; (b) treat I10's ANZ result as provisional until the first scheduled
   run, and correct it then if they disagree. **Recommendation: (b).** I will check the
   scheduled run when it lands and record any disagreement in I10.
3. **[DECIDED 2026-12-14: (a). No comparison panel for at least a fortnight of scheduled runs.]** **Showing a cross-provider comparison at A$1,000.** §3.4 has three providers on one
   benchmark, but the site shows rows, not a comparison. *Options:* (a) leave it as is; (b) add
   a per-corridor "at 1,000" panel with no ranking language. *Trade-off:* (b) is what readers
   want. But after one run, with a carried-forward benchmark, ANZ's figure excluding the
   recipient bank's fee, and OrbitRemit's usual price not closable, it would invite exactly
   the comparison CLAUDE.md §6 warns against. **Recommendation: (a)** for at least a fortnight
   of scheduled runs.
4. **[DECIDED 2026-12-14: (a) now; Wise at 200 and 500 is a later triage item.]** **Wise at amounts other than 1,000.** The page's code has an amount parameter that was never
   tried. *Options:* (a) keep 1,000 only; (b) test whether the page serves Wise's own quote at
   200 and 500, in a separate triage round. *Trade-off:* (b) would align Wise with the
   2023 audit's A$200/NZ$200 and with ANZ's amounts. It is a new request pattern, and the
   competitor-data rule would have to be re-proved at each amount. **Recommendation: (a)** now;
   (b) could be a triage item next round.
5. **[DECIDED 2026-12-14: (a).]** **`anz_au` staleness is per connector, not per corridor.** If ANZ stopped serving TOP but kept
   FJD, the run would write a TOP error row, which opens an issue, but the 3-day staleness check
   would never fire, because FJD keeps being observed. *Options:* (a) accept this, since the
   error row already alerts; (b) split `anz_au` into one connector per corridor at the cost of
   two feed fetches per run. **Recommendation: (a).**
6. **[DECIDED 2026-12-14: (a); revisit if ANZ's fee becomes non-zero.]** **Recording ANZ's fee as "added on top" (`amount_sent_includes_fee = false`).** ANZ's own
   converter code states it (total payable = amount + fee). That is arguably the source saying
   so, not back-solving. *Options:* (a) leave it null; (b) set it to false, citing the code.
   *Trade-off:* it changes no figure while the fee is 0, and the code is a script, not a
   published statement. **Recommendation: (a)** until the fee is non-zero. Revisit then.
