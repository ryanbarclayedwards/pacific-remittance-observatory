# Report 11 (reports/11-samoa.md), §5 only: decisions for the maintainer

Extracted from the report as written on 2026-12-16. Section references are to that report.

## 5. Decisions I did not make

1. **[DECIDED 2026-12-16: fail, not skip. Done in 42ebbd0: any import failure of a registered connector fails the suite, mutation-checked.]** **The registry test skips a connector whose module cannot be imported.**
   `tests/test_run.py::test_registry_metadata_matches_connector_constants` does
   `except ImportError: pytest.skip(...)`. In this round a registered connector with no module
   reported `13 passed, 2 skipped` rather than failing (§6.4). In CI, a registry entry pointing
   at a missing or broken module would pass, and fail only at collection time.
   - *Options:* (a) make it fail for every entry in `CONNECTORS`; (b) fail only on
     `ModuleNotFoundError` for the connector's own module, and keep skipping other import
     errors (perhaps why it was written, e.g. an optional dependency); (c) leave it.
   - *Trade-off:* (a) is strictest, but may break if some connector really is optional
     somewhere. I have not found one.
   - **Recommendation: (a)**, as its own tests-only push.
2. **[DECIDED 2026-12-16: (a) accept late runs; record each run's fire time in the run table going forward.]** **Scheduled runs can be hours late.** The 15 December run fired at 14:33 UTC; earlier runs
   fired 07:52–10:00. GitHub delays scheduled workflows under load.
   - *Options:* (a) accept it, since the health gate's 3-day staleness check is unaffected;
     (b) move the cron earlier, which changes `.github/workflows/collect.yml` and needs your
     approval; (c) add a second daily schedule as a fallback, which doubles requests to every
     source.
   - *Trade-off:* a later run also changes which benchmark day a quote is matched with. That is
     handled and flagged, but it adds day-to-day noise.
   - **Recommendation: (a)**, recording the fire time of each run; revisit if a run is ever
     more than a day late.
3. **[DECIDED 2026-12-16: (a) draft the three-destination wording pass as one site push, diff to the maintainer first.]** **Site wording still written for Tonga.** Some text predates Fiji and Samoa. For example,
   Coverage says "The prices shown here are **not** the cheapest way to send money to Tonga".
   - *Options:* (a) I draft a wording pass for three destinations, as one site push, before
     your page-by-page review; (b) leave it all to your review.
   - *Trade-off:* (a) gives you less to fix; (b) keeps all public wording yours.
   - **Recommendation: (a)**, with the diff shown to you first.
4. **[DECIDED 2026-12-16: (a) state it on Coverage, in the same pass as item 3.]** **Recording on Coverage that no bank can be observed for NZ→Samoa.** NZ→Samoa is the
   second-largest corridor in CLAIMS B13 (13%). Only OrbitRemit and Wise are observed for it;
   BNZ is unreachable from the cloud and ANZ (New Zealand) is blocked.
   - *Options:* (a) state it on Coverage; (b) leave it to the provider register.
   - **Recommendation: (a)**, in the same wording pass as item 3. It is the kind of gap the
     project treats as a finding.
5. **[DECIDED 2026-12-16: (b) now, wider than ANZ: test the three benchmarks for consistency through each bank's USD rate, from archived files only; analysis only, no cost definition changed. Done: `scratch/round-12/benchmark-consistency.md`, CLAIMS I14.]** **ANZ's Samoa figure.** On 16 December ANZ's reconstructed AUD→WST cost was 7.34%, against
   3.16% to Fiji and 1.48% to Tonga (§3.5), from ANZ's own published rate.
   - *Options:* (a) record and watch; (b) check whether ANZ's WST rate and CBS's figure are the
     same kind of rate (`ttsel` is ANZ's "Transfer money overseas" rate; CBS's is an indicative
     figure that may be a mid). That would be triage only, using archived files.
   - **Recommendation: (a)** for a fortnight, then (b) if it persists. It may simply be ANZ's
     price.
6. **[DECIDED 2026-12-16: keep the fortnight, counting Samoa from 16 December. When a panel is built, its headline is amount received for the same amount within one destination, which needs no benchmark; cost is secondary and labelled with its benchmark.]** **When to show any cross-destination cost table on the site.** §3.5 is one day, in a report.
   Report 10 §5.3 decided no comparison panel for at least a fortnight of scheduled runs.
   - *Options:* keep that decision as it stands for Samoa, which starts its fortnight on
     16 December; or reconsider when Fiji's and Tonga's fortnight ends.
   - **Recommendation:** keep it, and count Samoa's fortnight from 16 December.
