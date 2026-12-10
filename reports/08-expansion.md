# Round 8 — attribution, licence, small fixes, and provider triage under the client_api rule

**Date:** 2026-12-10 (begun)
**Scope:** (1) commit the site deploy workflow as manual-only and push the site source;
(2) re-attribute the project as the maintainer's personal project, not a Development Policy
Centre or ANU product; (3) add a licence, the `client_api` schema enum, an NZD-benchmark note
and a Quarto warning fix; (4) re-triage a named list of providers under CLAUDE.md §1.5's
`client_api` rule, report the results, then build at most two connectors.

**Explicitly out of scope:** enabling GitHub Pages or any automatic deploy; redesigning the
site (the maintainer will review it page by page); rewriting past reports.

This report follows `docs/REPORTING.md` and assumes no memory of the session. It is written as
the round proceeds.

---

## 2. What I did

1. Changed `.github/workflows/site.yml` to `workflow_dispatch` only (maintainer instruction):
   nothing builds or deploys automatically. The automatic triggers are kept as a comment, to
   restore later. Pages is not enabled. Committed it and pushed it together with Round 7's
   unpushed commits (the site source, CITATION.cff, CLAIMS C5 and the Round 7 report).
