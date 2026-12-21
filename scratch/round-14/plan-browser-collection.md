# Plan: automated-browser collection of public calculators (Round 14)

Maintainer decision, 2026-12-21: completeness with caveats over a perfect few. **Plan only.
Waiting for approval.** Nothing is built, installed or triaged until then.

There are three phases, each ending in a stop:

- **A.** Record the rule.
- **B.** Triage, with a report before anything is built.
- **C.** Build, one provider per push.

The workflow change in phase C is shown as a diff for approval before it is pushed.

## Phase A: the rule change (one push, diff shown first)

The schema version changes, so this is outside the standing push rule. I will show the diff and
wait.

### CLAUDE.md v2.3

- **§1.5:** add "What a browser may do":
  - Render a provider's public page in a headless browser and read the price its own calculator
    shows, for a fixed amount, as any visitor would.
  - The site's own automatic session or device identifier for anonymous visitors is allowed.
  - Everything else stays forbidden, unchanged: logins, accounts, CAPTCHAs, bot-challenge pages,
    stealth or anti-detection plugins, a user agent made to look like a person, ignoring
    robots.txt, or retrying to get past a block.
  - If a challenge appears, record `blocked` and stop.
- **§3:**
  - **Tier 2** gets two forms: `public_quote` (the price is in the raw HTML) and `rendered_quote`
    (the price is read from a page rendered in a browser).
  - **Tier 3** no longer covers a price that is "only in JavaScript". It keeps no public
    surface, credentials, blocks, and robots disallow.
- **§4, "Prefer boring":** reworded so the order of preference is explicit:
  1. raw HTML;
  2. the page's own public JSON;
  3. a rendered page, only when neither of the first two exists.

  A provider already collected without a browser is never moved to one.
- §6 is unchanged.
- The entry is dated, and the decision is attributed to you.

### METHODOLOGY v0.15, §3

- Add `rendered_quote` as its own method, never folded into `public_quote`.
- Its brittleness profile goes alongside it:
  - it depends on the page's layout and scripts;
  - it is more likely to be blocked from cloud servers;
  - the browser version is part of the method.

### Schema v0.8

`rendered_quote` is added to the `collection_method` enum. No other change.

### CHANGELOG

A migration note: there are no existing rows to change.

### Small knock-on changes

- `normalise/validate.py`: picks up the enum from the schema. I'll check it doesn't hard-code
  the list.
- **Data dictionary:** the definition of `collection_method` gains `rendered_quote`.
- **Site:** "Quote read from the provider's website calculator" in `METHOD_PLAIN`, and its own
  marker on Over time.
- **cost.py:** does not branch on method. I'll confirm with a test, not by assumption.

## Phase B: triage (one report, then stop)

### Who

| Group | Providers |
|---|---|
| Money transfer companies | Remitly, Western Union, WorldRemit, Xe, OFX |
| Australian banks | Commonwealth Bank, St. George, Suncorp, Westpac (Australia), NAB |
| New Zealand banks | Kiwibank |
| Pacific specialists ruled out for JavaScript only | **IMEX** ("JS-rendered rate widget, could not evaluate") and **Samoa Money Transfer** (a rate figure on the homepage; tier "borderline") |

The other specialists were ruled out for accounts, a manual process, a block, or no website, so
they are not re-checked. *(Question 7.)*

### How

- **Where:** from this machine, a residential connection, one visit per provider. A provider
  that works here may still be blocked from GitHub's servers (BNZ). The first cloud runs in
  phase C test that, and the report says which result is which.
- **Robots.txt first:** read once per site. If it disallows the calculator page, the provider is
  recorded as blocked and not visited.
- **Terms of use:** the provider's terms on automated access are read and quoted in the report
  as a finding. *(Question 4.)*
- **One visit per provider.** Within that visit, the calculator is set for each corridor the
  project covers and the provider serves:
  - AUD/NZD to TOP, FJD and WST;
  - A$1,000 / NZ$1,000 first;
  - 200 and 500 only if the same page does it with no extra steps.

  There is a pause of a few seconds between interactions, and nothing is retried.
- **Never:**
  - log in or start a sign-up;
  - go past the quote step;
  - solve or wait out a challenge.
- **Consent banners:** choose "reject" or "necessary only" where offered. *(Question 3.)*
- **Archived per visit:**
  - the rendered page (DOM snapshot);
  - a screenshot;
  - the visit log: URL, final URL, steps, timings, browser version, whether a session or device
    ID was issued.

  These go under `scratch/round-14/triage/`. *(Question 1.)*

### Report: `scratch/round-14/browser-triage.md`

One row per provider:

- robots and terms;
- whether a challenge appeared;
- whether a quote was shown, for which corridors and amounts, with the amount received and the
  fee as displayed;
- the steps needed, and whether the URL alone sets the amount and corridor (fewer steps means
  less fragile);
- the size of the snapshot;
- a recommendation: build, don't build, or not yet established.

`PROVIDERS.md` is updated from the report in the same push, with verification method
`browser_render`. The Coverage table picks it up.

## Phase C: build (one provider per push)

**Order:** Remitly, Western Union, then the banks (Commonwealth Bank, St. George, Kiwibank,
Westpac, NAB, Suncorp), then WorldRemit, Xe, OFX and the specialists. Only providers that the
triage showed working, and that you approve from the report, are built.

### Shared code: `collect/browser/`

- **One small runner,** Playwright for Python with Chromium.
  - The pip version is pinned in `requirements.txt`, which pins the Chromium build.
  - It records the browser version in every archive envelope.
- **User agent:** Chromium's own headless user agent, which already says "HeadlessChrome", with
  the project's name and contact URL appended. Nothing is removed or disguised, and
  `navigator.webdriver` is left as it is. *(Question 5.)*
- **Challenge detection,** before any parsing. It reuses the existing detector, plus known
  challenge titles and frames. A hit means `blocked`, the reason, stop.
- **Time budget** of 90 seconds per provider, enforced twice:
  - by the browser's own timeouts;
  - by a hard wall-clock limit around each provider, run in its own subprocess.

  A hang becomes an `error` row with the reason.
- **Archive (§1.2):** the parser reads only the archived snapshot, never the live page, so
  normalisation stays a pure function of an archived file.
  - The snapshot goes in the existing `.json.gz` envelope (same file type), with `final_url`,
    redirects and a `render` block (browser version, steps, timings).
  - Scripts, styles and inline SVG are removed by a fixed, documented rule. This keeps size
    down; the triage measures it first.

### Each connector

- **A "recipe":**
  - the URL, with the amount and corridor in the URL where the site accepts that;
  - otherwise, the fewest clicks and typing.
- **A parser** for the archived snapshot.
- **Fixtures** from the triage visit, plus golden tests.
- **Health checks:** the same failure reporting as the other connectors, with "[browser]" in
  issue titles. Three consecutive failures lead to reclassification as not observable (§4.1).
- **Amount:** 1,000 only to begin with, as Wise is. Other amounts later, once the archive's
  growth is measured.
- **Fortnight:** each new provider starts its own fortnight before it can appear in any
  comparison panel.

### Workflow: diff shown for approval before the first build push

A new job, `collect-browser`, in `collect.yml`:

- `needs: collect` and `if: ${{ !cancelled() }}`, so it runs after the existing collectors,
  whatever their result.
- `continue-on-error: true`, so a browser failure never turns the run red. Its health is
  reported through issues instead.
- `timeout-minutes: 25`.
- Runs on `ubuntu-24.04` (pinned) rather than `ubuntu-latest`.
- Installs:
  - `pip install -r requirements.txt`;
  - `python -m playwright install --with-deps chromium`, cached by Playwright version.
- Checks out the latest main after the first job's commit. It validates, then commits its own
  rows as "collect (browser): DATE", rebasing before the push.
- The existing job is not touched.

### Site

- **Coverage:**
  - describes the new method and its fragility;
  - updates the "reachable is not collectable" text;
  - shows browser-collected providers as "Collected now (website calculator)".
- **Methodology summary:** a paragraph on rendered quotes. The summary version becomes 0.15, and
  the drift guard is updated with it.
- **Latest and Over time:** the plain label, and its own chart marker.

## Risks to say out loud

- **Repository size.** The archive grows about 0.8 MB a day now (9.3 MB in total). A rendered
  page is much larger than a JSON response. Twenty pages a day at 50–200 KB each after
  stripping and gzip would add 1–4 MB a day, or 0.4–1.5 GB a year. Git is the database, so this
  matters. The triage measures real sizes before anything is built, and screenshots are not
  archived daily (Question 1).
- **Cloud blocks.** Expect several providers to work from here and fail from GitHub, as BNZ did.
  Each is recorded as blocked from the collector, never worked around.
- **Terms of use.** Several large providers' terms prohibit automated access in general words.
  robots.txt is the project's current test. Whether written terms also count is a decision for
  you (Question 4).
- **Brittleness.** Calculators change often. CLAUDE.md §3 already says they break weekly. The
  repair loop (§4.1) and the three-failure rule are what keep this honest.

## Questions

1. **Screenshots and file types.** Triage artefacts need two file types new to `scratch/`:
   `.png` and `.html.gz`. For daily runs I recommend:
   - no daily screenshots;
   - the snapshot in the existing `.json.gz` envelope;
   - a screenshot archived only when a run records `blocked` or `error`, as a `.png` under
     `archive/`. That is a new file type there, so it needs your approval.

   *I recommend approving `.png` and `.html.gz` under `scratch/round-14/triage/`, and `.png` in
   `archive/` for failures only.*
2. **Robots.txt and the page's own requests.** A rendered page fetches its own scripts and API
   calls. *I recommend checking robots.txt for the page URL and for the paths of the
   calculator's own API requests seen during the render.* If either is disallowed, record
   `blocked`.
3. **Consent banners.** *I recommend choosing "reject" or "necessary only".* If the only choice
   is "accept", record `blocked` ("consent required") rather than accept on the project's
   behalf.
4. **Terms of use.** *I recommend that an explicit prohibition on automated access to the
   calculator counts like a robots.txt disallow: record and don't build.* General wording
   ("you may not use the site for any unlawful purpose") does not count. Each provider's wording
   is quoted in the triage report, so you can decide row by row.
5. **User agent.** Is Chromium's own headless user agent, with the project's name and contact URL
   appended, what you mean by "identifies itself honestly"? *I recommend yes.* A user agent
   that drops "HeadlessChrome" would be the spoofing the rule forbids.
6. **Amounts.** 1,000 only for browser-collected providers until the archive's growth is
   measured? *I recommend yes.*
7. **Specialists.** Only IMEX and Samoa Money Transfer fit "ruled out for JavaScript only". Is
   that the set? *I recommend yes.* The others were ruled out for accounts, blocks or having no
   website.
8. **Local install.** Triage needs Playwright and Chromium (about 150 MB) installed into this
   project's `.venv`, at the version that will be pinned. Is that all right? *I recommend yes.*

## Approved 2026-12-21, with answers

1. Yes: `.png` and `.html.gz` under `scratch/round-14/triage/`; `.png` in `archive/` for failed or
   blocked runs only.
2. Yes: robots.txt covers the calculator's own request paths as well as the page.
3. Yes: reject or necessary-only; "accept only" counts as blocked.
4. Yes. Each provider's wording is quoted in the triage report; the maintainer decides row by row.
5. Yes: Chromium's headless user agent plus the project's name and contact URL.
6. Yes: 1,000 only to start.
7. Yes, plus **Rocket Remit**: its "Get Rate" button was never tested. If it asks for a sign-up
   or login, it is out.
8. Yes: Playwright and Chromium in `.venv`.

**Evidence design, changed by the maintainer.** Where the calculator's price arrives as a network
response captured by the browser (JSON or similar), that response is archived as the primary
evidence and the price is parsed from it, as with ANZ. It is small, and it is the real source of
the number. The rendered HTML and the screenshot are kept for triage, and for runs that fail or
are blocked, not daily. Consequences:

- **The triage records, for each provider,** which response carries the price and whether that
  response alone gives the amount received and the fee as displayed. The displayed figures are
  checked against it once, at triage.
- **If the response can be had by calling its endpoint directly,** without a key, token or
  session, the provider is `client_api` and no browser is used (CLAUDE.md §4's order).
  `rendered_quote` is for responses that only arrive inside the rendered page, for example
  because they depend on the session the site issues automatically.
- **Daily archive per provider:** the captured response in the existing `.json.gz` envelope,
  with the page URL, the response URL, its status, `final_url`, redirects, and a `render` block
  (browser version, steps, timings).
- **A provider whose price appears only in the page,** with no separate response, falls back to
  a stripped DOM snapshot as evidence. Each such case is shown in the triage report first.
