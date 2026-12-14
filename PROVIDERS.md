# PROVIDERS.md — collection triage

One row per provider. Filled in Sprint 1, Session 3 (Round 1, 2026-09-09). **Not** a coverage
target: a map of what is and isn't observable, published as a finding in its own right.

Candidate list drawn from the operators publicly listed as serving AU/NZ → Pacific corridors as
at 2026-09-09. That is market-structure information, not another platform's data.

**Evidence.** Every claim below is backed by a fetch saved under `scratch/round-01/` (one file
per provider, kebab-case slug of the name) or, for rows re-verified in Round 2, under
`scratch/round-02/verify/` (raw response headers and bodies, same slug convention). Round 1
method, scope and confidence caveats are in `reports/01-triage.md`; the Round 2 verification
sweep and its implications are in `reports/02-connectors.md` §5.1 — read whichever is current
alongside this table, not this table alone.

**Re-run triage every few months.** Sites change in both directions. Round 8 (2026-12-10)
found BNZ — Tier 3 (provisional) in Round 2 because its rate table was client-rendered — now
serves the whole table in plain HTML and is built as Tier 1; OrbitRemit gained an NZD→TOP page
that Round 2 could not find. The opposite also happens: a working page can gain a block. A
tier here is a dated observation, not a property of the provider, so the whole register
should be re-triaged on the same method roughly quarterly (CLAUDE.md §3's Tier 3 re-check),
not only when a connector breaks.

## Tiers

- **1 — reachable without defeating anything.** Revised 2026-09-09 (`reports/02-connectors.md`
  §10, maintainer ruling opening Round 3): defined by reachability, not markup shape. A quote
  is reconstructed arithmetically from a daily FX rate and a fee schedule, both retrievable by
  a plain, honestly-identified HTTP client — no account, no browser, no control defeated. Two
  collection methods: `published_tariff` (server-rendered HTML) and `client_api` (a public
  JSON/XHR endpoint the page's own script calls, fetched directly — not a workaround, see
  CLAUDE.md §1.5). Stable, cheap, low-brittleness; `client_api` carries its own brittleness
  profile and is never folded into `published_tariff`.
- **2 — public quote calculator.** Public page returns a quote for fixed inputs, no account.
  Flag `collection_method = public_quote`.
- **3 — unobservable.** No public surface, credentials required, automated access blocked, or a
  `client_api` endpoint that fails either of CLAUDE.md §1.5's two conditions (robots.txt
  disallow, or a key/token/session required). Flag `availability_status = unobservable`.
  Re-check quarterly. Do not work around.

A tier suffixed **(provisional)** means Round 1 found supporting evidence but did not fully
exercise the surface (e.g. a calculator confirmed to exist by page text, not by submitting a
real quote and reading back a number). Treat these as the tier the evidence points to, not as
settled — see `reports/01-triage.md` §9 for what would upgrade them to firm.

Two entries carry a status outside 1/2/3, recorded 2026-09-09 on maintainer decisions against
`reports/01-triage.md` §5.2: **UNRESOLVED** (MoneyGram — a robots.txt signal conflict is not
reconciled; no collection either way until it is) and **PENDING_PERMISSION** (Central Bank of
Solomon Islands, Bank of Papua New Guinea — the maintainer is asking the banks directly; not
treated as Tier 3 while that's pending).

## Verification method — added 2026-09-09, permanent

Round 2 (`reports/02-connectors.md` §5.1) found that ANZ New Zealand's Round 1 Tier 1 finding —
"confirmed via WebFetch" — did not survive a fresh, honest raw fetch: the page turned out to be
behind an Incapsula bot challenge that a plain HTTP client cannot pass, which `WebFetch`'s own
fetching infrastructure apparently can. A raw-fetch verification sweep of every other Tier 1/2
candidate then found the more common failure mode is different in kind: most bank rate pages
are not blocked at all (they return real content, sometimes through Cloudflare, Akamai Bot
Manager or Incapsula infrastructure that simply didn't challenge the request) — they are
**client-rendered**, with no rate data embedded in the raw HTML a plain collector receives.
Only ANZ NZ's specific rate-table endpoint issued an actual, unpassable challenge.

Every row now carries a `verification_method`:

- **`raw_fetch`** — the determining fact for this row's Tier (or block/unobservable finding) was
  established from a direct byte-for-byte fetch or a protocol-level observation (an HTTP status
  code, a TLS handshake failure, a DNS resolution failure, a robots.txt file read directly) —
  not from `WebFetch`'s content summarisation.
- **`webfetch_summary`** — the determining fact rests on `WebFetch`'s parsed/summarised
  understanding of page content, from Round 1, not independently re-verified since.

**Any row marked `webfetch_summary` should be treated as provisional, regardless of what its
Tier cell says**, until it gets a `raw_fetch` re-check — this is the permanent distinction the
maintainer asked for, not a footnote confined to one report. `raw_fetch` is not itself a
guarantee of correctness (a raw fetch can still misread a page), but it rules out the specific
failure mode that just proved real: a tier call resting on rendering infrastructure a production
collector doesn't have.

## Columns

`provider` · `type` (bank / global MTO / corridor specialist / fintech) · `AU origin` ·
`NZ origin` · `Pacific destinations served` · `public FX table?` · `public fee schedule?` ·
`public calculator?` · `account required?` · `CAPTCHA / bot wall?` · `robots.txt permits?` ·
`verification method` (`raw_fetch` / `webfetch_summary` — see above) · `tier` · `priority` ·
`date checked` · `notes`

`priority` is a Round 1 judgement about which candidates are worth Session 4/7 attention first,
given Tier and the corridor sequencing in CLAIMS.md §F (Tonga first, AU–Fiji second). It is not
a coverage target — see the caveat in `reports/01-triage.md` §5 about what it does and doesn't
mean for AU→Tonga specifically.

---

## Banks

| Provider | Type | AU origin | NZ origin | Pacific destinations served | Public FX table? | Public fee schedule? | Public calculator? | Account required? | CAPTCHA/bot wall? | robots.txt permits? | Verification method | Tier | Priority | Date checked | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ANZ (New Zealand) | Bank | – | Y | Fiji, Solomon Is, Samoa, Tonga, Vanuatu, Cook Is, PNG, Kiribati, New Caledonia, Timor-Leste | **BLOCKED** — see below | Y, exact figures, confirmed via fresh fetch 2026-09-09 | n/a | N (fee schedule) / N/A (rate table blocked before an account question arises) | **Y — Incapsula bot-challenge, confirmed 2026-09-09** | Y (allow all; no robots.txt on tools subdomain) | raw_fetch | **Split: fee schedule Tier 1-observable; FX rate table BLOCKED** | **High (fee schedule); blocked (rate table)** | 2026-09-09 (Round 1 tier), 2026-09-09 (Round 2 correction) | **Corrected 2026-09-09** (`reports/02-connectors.md` §5/§6): Round 1's "confirmed via WebFetch" finding does not survive a fresh, honest `curl` fetch. `tools.anz.co.nz/foreign-exchange/fx-rates/` — the only URL ANZ's own site links to for rates, confirmed by following their own navigation and redirect chain — returns an Incapsula bot-challenge page to a plain HTTP client. The fee schedule page is genuinely open and was independently re-confirmed. No workaround was attempted. |
| Kiwibank | Bank | – | Y | Currencies listed; destinations not itemised on the page checked | Probable — server-rendered currency rows confirmed; numeric rate value is JS-injected, not captured | Y, exact figures | Not found | N | N | Y | raw_fetch | **1 (probable)** | **High** | 2026-09-09 | Re-confirmed via raw fetch Round 2 (`reports/02-connectors.md` §6): identical result to Round 1 -- `data-rate="240"` is a small sequential widget-row ID, not a real FX rate magnitude. No WAF/bot-management signal detected on this page at all -- this is purely a client-rendering gap, not an access-control one. |
| ANZ (Australia) | Bank | Y | – | Fiji, Tonga, Samoa, Vanuatu, Solomon Is, PNG, Kiribati, Cook Is | **N -- confirmed via raw fetch 2026-09-09.** Real page (HTTP 200, genuine title "Foreign currency exchange rates \| ANZ", not blocked); an Incapsula fingerprinting script (`_Incapsula_Resource`) is present but did not challenge this request. No currency codes present in raw HTML -- rate data is client-rendered, not embedded server-side. | Y, exact figures | Linked, not confirmed | N (for fee/calculator pages checked) | N | Y (allow all) | raw_fetch | **1, `client_api` — BUILT 2026-12-13 (connector `anz_au`, AUD→FJD and AUD→TOP)** | **Built** | 2026-09-09, 2026-12-10 (Round 8), **2026-12-13 (Round 10, built)** | **Built 2026-12-13** (Round 10, `scratch/round-10/plan.md`, CLAIMS I12). Reconstructed, not live, exactly as ANZ's own public converter builds its estimate: amount × `ttsel` ("Transfer money overseas") from the unauthenticated JSONP feed `www.anz.com/productdata/fxrates/fxrates.asp`, plus the fees in the converter's config `fx.js`. Option collected: Internet Banking, sent in foreign currency, under A$10k (ANZ transfer fee A$0; estimated correspondent fee 0 for FJD to Fiji and TOP to Tonga when built). The A$7 "sent in AUD" option has no published rate, so it cannot be reconstructed and is not collected. **The fee table is undated:** `fee_schedule_date` is null, and `fx.js`'s own `"effectiveDate": "2016/12/19"` field is never used as the schedule's date (maintainer condition). AUD→WST (Samoa) is deferred to the next round, alongside a Central Bank of Samoa benchmark (maintainer decision 2026-12-13). Provider id `anz-australia`, the same as in the 2023 audit. **This is the test of "Banks from a cloud collector"** (below): not yet run from GitHub Actions when built. *Round 8 note follows:* **Re-triaged 2026-12-10** (`reports/08-expansion.md` §3.1): the rates page's own script fetches an unauthenticated JSONP feed (`www.anz.com/productdata/fxrates/fxrates.asp`; robots has no rule against it), and fees are in the page's own config `fx.js` (Internet Banking to Pacific, foreign currency, under A$10k: A$0). **Caveat that must travel with any build: the fee table is undated** — `fx.js` carries `"effectiveDate": "2016/12/19"`, which cannot be taken as the fee schedule's date, so `fee_schedule_date` would be null. The page itself is real; our challenge detector's old false positive on its Incapsula script is fixed (Round 8). Recorded, not built. *Round 2 note follows:* Round 1's flagged gap (rates page not independently confirmed) is now resolved: not blocked, but genuinely no rate data in raw bytes. See `reports/02-connectors.md` §3.1's sweep and §5.1's implications for the Tier 1 premise generally. |
| Commonwealth Bank | Bank | Y | – | None named in the fee PDF | Page exists; no currency data found in raw HTML | **Y** — confirmed via dated (23 Jul 2026) static, machine-fetchable PDF | Linked, not tested | N (for PDF/fee info) | N | Y | raw_fetch | **2** | **Medium** | 2026-09-09 | Re-confirmed via raw fetch Round 2: identical result to Round 1's own direct `curl` check -- real page (Cloudflare bot-management cookie `__cf_bm` present but not blocking), no currency codes in raw HTML. Fee PDF (Round 1) remains the strongest first-party evidence for this provider. |
| St. George | Bank | Y | – | FJD only, named | Y, exact figures | Y, exact figures | Linked, untested | Unclear | N | Y (but `/bt-calc/` specifically disallowed — relevance to the FX calculator unclear) | raw_fetch | **2 (probable)** | **Low–Medium** | 2026-09-09 | Re-checked via raw fetch Round 2: real page, no WAF signal detected. Round 1's uncertain "TOP" sighting traced to a false positive (an HTML comment, "SBGRP TOPNavigation") -- the converter page carries **no** Pacific currency data in raw bytes at all. Fee schedule (Round 1) remains solid; the converter itself is unconfirmed beyond existing. |
| BNZ | Bank | – | Y | Not named on the fee page checked | Page exists; table not confirmed (client-rendered, not in raw HTML) | Y, exact figures | Not found | Unclear | N | Y (only blocks `/XMLFeed/` rates feed, not the HTML page) | raw_fetch | **3 — `unobservable` (2026-12-13)**; candidate for occasional manual collection (`manual_audit`). Was 1, `published_tariff`, built Round 8 | n/a (Tier 3); re-check by 2027-03-13 | 2026-09-09 (Round 2), 2026-12-10 (Round 8, reversed), **2026-12-13 (reclassified)** | **Reclassified to Tier 3, 2026-12-13** (maintainer decision; `scratch/round-09/plan-bnz-tier3.md`, issue #3, CLAIMS I10). Reason: *unreachable from cloud infrastructure (GitHub Actions); reachable from a residential connection on 10 Dec 2026.* Three consecutive scheduled runs timed out (ReadTimeout on the exchange-rates page: runs 48755492469, 48960723802, 49084062107, 11–13 Dec 2026). BNZ was never observed from Actions; its only observed rows are a manual run on 10 Dec 2026. No challenge page or HTTP error was ever returned, so whether the drop is deliberate is unknown, and the record says unreachable, not blocked. Not retried, not given a longer timeout, and **not moved to another network**: if BNZ drops cloud traffic, collecting from elsewhere would be a way round a block (CLAUDE.md §1.5) and would make the series depend on one machine. Connector `collect/bnz/` and its golden tests are kept for the quarterly re-check and for manual collection. **Broader finding:** see "Banks from a cloud collector" below this table. *Superseded Round 8 note follows:* **Round 2 result reversed, 2026-12-10** (`reports/08-expansion.md` §3.1): the exchange-rates page now server-renders its full table in a `ForeignExchangeRatesTable` component's `data-parameters` JSON (TT sell per NZ$1, with a stated effective time), and the service-fees page states self-service online payments in a foreign currency are "No charge". Built as Tier 1 `published_tariff` against the NRBT NZD benchmark; quotes are reconstructed, not live. The fee schedule states no date of its own, so `fee_schedule_date` is null (CLAIMS I4). A zero fee is not a low cost: the margin is in the rate. *Superseded Round 2 note follows:* Round 1's open question (did WebFetch just fail to parse the table, or is it genuinely JS-only?) is resolved via raw fetch Round 2: real page shell (Akamai present, not blocking), `window.__PRELOADED_STATE__` inspected directly and contains navigation/feature-flag data only -- no rate table. Genuinely requires a separate client-side API call this round did not pursue. |
| NAB | Bank | Y | – | Widest list of any bank checked: 21 Pacific/Micronesian entities named | Not confirmed (no currency codes in raw HTML) | Prose only, 2 figures, not a table | Not found for anonymous users (rates behind login) | Y (for rates) | N | Y | raw_fetch | **3** | n/a | 2026-09-09 | Notable finding: broadest *stated* destination coverage of any bank, but no table, no calculator, incomplete public fee info — coverage claims and observability diverge sharply here. |
| Suncorp Bank | Bank | Y | – | Currency list confirms only FJD, PGK of the six target currencies | Referenced, not fetched | Y ($0 online / $30 branch) | Referenced, not fetched | N | N | Y (allow all) | webfetch_summary | **3** (full set) / possible 2 for FJD+PGK only | n/a | 2026-09-09 | Even best case, TOP/WST/VUV/SBD are outside Suncorp's product scope entirely — a currency-scope limit, not an access limit. |
| ASB | Bank | – | Y | Not established | Not confirmed | Ambiguous (may be a receiving-bank fee, not ASB's own) | Not found | Unknown | **Y** — honest-UA connection reset on robots.txt itself | Blocked at connection level before readable | webfetch_summary | **3** | n/a | 2026-09-09 | Automated access refused outright for an honestly-identified client. |
| HSBC (Australia) | Bank | Y | – | None named | Not confirmed | Partial (correspondent fee only) | Not found (app-only) | Y (app required to transact) | N | Y | webfetch_summary | **3** | n/a | 2026-09-09 | Site states HSBC is closing its Australian retail banking business over the next 18 months — moot as a build target regardless of tier. |
| Westpac (Australia) | Bank | Y | – | All 6 named | Byte-verified: the "currency converter" is a static supported-currency list, **not a live rate table** | Y, exact figures | The "converter" link redirects to the same static list — not a working calculator | Y (real rates require app/online banking or a phone call) | N | Y (explicitly allows calculator paths) | webfetch_summary | **3** | n/a | 2026-09-09 | Byte-level check specifically ruled out treating the "converter" as Tier 2 — it returns no rate. |
| Westpac (New Zealand) | Bank | – | Y | Not established | Blocked | Blocked | Blocked | Unknown | **Y** — Akamai WAF 403 on robots.txt itself | Blocked before robots.txt was readable | webfetch_summary | **3** | n/a | 2026-09-09 | Outright automated-access block for an honestly-identified client. |

**Confidence note (whole batch):** no browser session was available this round (Chrome
extension not connected), so every "client-rendered, not confirmed" or "requires login" finding
above rests on static HTTP fetches only. A real browser render is the single highest-value next
check for BNZ, ANZ (Australia), Commonwealth Bank, NAB and St. George before any tier is treated
as final or a connector is built against it.

**Banks from a cloud collector (finding, 2026-12-13; CLAIMS I10).** BNZ was the only bank with
a built connector that collected automatically. It was observed with a plain fetch from a
residential connection (10 Dec 2026) and timed out on every attempt from GitHub Actions (11, 12
and 13 Dec 2026). This is one bank and one cloud host, so it is a lead, not a measured pattern.
It does suggest that a bank page reachable to a person may still be unobservable from where an
automated public collector runs, and that a Tier 1 finding made from a desk does not establish
that the collector can reach the page. No bank tier in this table was established from the
collector's own GitHub Actions runner. **Update 2026-12-14:** the next bank tried, **ANZ
(Australia)**, built in Round 10 against its public JSONP rate feed and fee config, *was*
collected from GitHub Actions (manual run 49096948294, 2026-12-13). So one bank fails from the
cloud host and one works. BNZ's surface was an HTML page, ANZ's a data feed, so whether the
kind of surface matters is unknown. Until a bank is confirmed from the collector's own runs,
treat its tier in this table as "reachable when checked", not "collectable by the collector".

## Global MTOs

| Provider | Type | AU origin | NZ origin | Pacific destinations served | Public FX table? | Public fee schedule? | Public calculator? | Account required? | CAPTCHA/bot wall? | robots.txt permits? | Verification method | Tier | Priority | Date checked | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Remitly | Global MTO | Y | Unconfirmed | Fiji, Tonga, Samoa, Vanuatu, Solomon Is, PNG — all six listed | N | Not located directly | **Y**, login-free | N | N | Y | raw_fetch | **2** | **High** | 2026-09-09, **2026-12-10 (Round 8)** | **Hard stop, 2026-12-10** (`reports/08-expansion.md` §3.1): the raw page holds only a new-customer "Welcome rate"; the calculator's public GraphQL endpoint requires a server-issued `remitly-deviceenvironmentid` on every request — a session identity under CLAUDE.md §1.5, so automated collection is **unobservable** and the endpoint was not called. *Round 2 note follows:* Re-confirmed via raw fetch Round 2: real page (istio-envoy backend, no bot-management signal), no embedded rate -- expected for a Tier 2 calculator that needs interactive input, not evidence of a problem. |
| Wise | Global MTO | Y | Unconfirmed | Fiji listed as a supported destination (text mention only, not a worked rate — see Notes); Tonga/Samoa/Vanuatu/Solomon Is/PNG not found on the page checked | N | N | **Y**, login-free -- existence confirmed, but no first-party worked rate for any Pacific currency has actually been captured in either round (Round 1 saw a PHP worked example plus Fiji mentioned as text; Round 2's raw fetch found TOP/FJD only inside a currency-catalogue metadata blob, not a computed quote). | N (for the Fiji example) | N | Y | raw_fetch | **2, `public_quote` — BUILT 2026-12-13 (connectors `wise.aud_fjd`, `wise.nzd_top`; Wise's own quote at 1,000 only)** | **Built** | 2026-09-09, 2026-12-10 (Round 8), **2026-12-13 (Round 10, built)** | **Built 2026-12-13** (Round 10, `scratch/round-10/plan.md`, CLAIMS I11). Reads only the one entry in the converter page's `__NEXT_DATA__` `comparisonTable.quotes` whose `alias` is "wise": rate, fee, amount received and Wise's own `dateCollected`, at the page's fixed 1,000 units. (1000 − fee) × rate is checked to the cent against the amount received, as a guard on the parse. The page does not state whether the fee is deducted, so `amount_sent_includes_fee` is null (METHODOLOGY §2.2: never back-solved). It does not label the fee's currency either; it is recorded as the sending currency, and every row says so. Pay-in method not stated, so `funding_method` is null. **Other firms' quotes:** the same page holds quotes for other firms that Wise collected. They are never read, stored or used (CLAUDE.md §1.4), and `tests/test_wise.py` proves no value from them can reach a row. **The archived page incidentally contains them:** the raw page is archived as served (CLAUDE.md §1.2), like every third-party page under `archive/` (verification only, outside the project's licence). Maintainer decision 2026-12-13. Not yet run from GitHub Actions when built. *Round 8 note follows:* **Re-triaged 2026-12-10** (`reports/08-expansion.md` §3.1): the converter page's server data includes Wise's **own** quote for 1,000 units (rate, fee and amount received, arithmetic checks) for AUD→FJD and NZD→TOP. **Rule for any build: collect Wise's own quote at 1,000 only. The same page also holds quotes for other firms (WU, Remitly, banks) that Wise collected; they are Wise's data about other firms and must never be read, stored or used** (CLAUDE.md §1.4). Whether other amounts can be requested was not tested. Recorded, not built. *Round 2 note follows:* **Downgraded from "2 for Fiji, confirmed" 2026-09-09.** Re-reading Round 1's own evidence: the "live worked example" it saw was AUD→PHP, not Fiji -- Fiji was only mentioned as a supported-destination label. Raw fetch Round 2 confirms real content (Cloudflare present, not blocking) but likewise no computed Pacific-currency rate in raw bytes. Still Tier 2 on the calculator's evident existence; "confirmed for Fiji" was never actually earned. |
| Western Union | Global MTO | Y | Unconfirmed | FJD/TOP/WST/VUV/SBD/PGK all present on the currency converter | N | N | **Y**, login-free converter confirmed for all six currencies | Unconfirmed for the actual send/quote flow | N | Y | raw_fetch | **2 (provisional)** | Medium | 2026-09-09, **2026-12-10 (Round 8)** | **Hard stop, 2026-12-10** (`reports/08-expansion.md` §3.1): no rate in the raw page, and its API calls carry `x-wu-sessionid` and `Authorization: Bearer` headers — a session and a token, so automated collection is **unobservable**. No workaround attempted. The NZD→TOP page is a 404. *Round 2 note follows:* Re-confirmed via raw fetch Round 2: real page (Akamai Bot Manager cookies present -- `_abck`, `bm_sz` -- but not blocking), FJD appears only as a currency-picker dropdown label, no rate number in raw bytes. Consistent with a genuine Tier 2 calculator needing interactive input. |
| WorldRemit | Global MTO | Y | Y (sitemap locale only, page not fetched) | Fiji, Samoa confirmed on the AU page; Tonga/Vanuatu/Solomon Is/PNG not found there | N | N | No calculator on the landing page checked; only a worked example | Quote step not reached | N | Y | webfetch_summary | **2/3 boundary (provisional)** | Low | 2026-09-09 | Only 2 of 6 target destinations confirmed present; genuinely on the tier boundary. |
| Ria Money Transfer | Global MTO | Y | Inferred only (sitemap locale) | Currency pages exist for all six; actual transfer service to each unconfirmed | N | N | Homepage widget exists but untested; rate pages explicitly state "login to see actual send rates" | Y (for real quotes) | N | Y | webfetch_summary | **3 (provisional)** | Low | 2026-09-09 | Only unauthenticated figures found are labelled mid-market reference rates, not real send quotes. |
| Xe Money Transfer | Global MTO | Unconfirmed | Unconfirmed | Not confirmed for any of the six | N | N | Push toward login before a rate is shown | Appears Y | N | Y (same old bad-bot list naming `WebFetch` as Wise's) | webfetch_summary | **3 (provisional, weakly evidenced)** | n/a — needs follow-up before trusting | 2026-09-09 | Weakest finding of the batch: one page fetched, two follow-up URLs 404'd. Not a settled Tier 3. |
| MoneyGram | Global MTO | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | 403 on the one AU page fetched, independent of robots | **N** — `User-agent: ClaudeBot` / `Disallow: /`, site-wide | raw_fetch | **UNRESOLVED** | n/a | 2026-09-09 | **Changed 2026-09-09** (maintainer decision, `reports/01-triage.md` §5.2): not settled Tier 3. MoneyGram's general `User-agent: *` rule carries `Content-Signal: ai-train=no, use=reference` — a first-party statement that reference use is permitted — alongside the ClaudeBot-specific `Disallow: /`. These two signals conflict and are not reconciled here. No collection either way until decided. |
| Revolut | Global MTO / fintech | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | Unconfirmed | Y (banking app, by design) | Y — 403 on the one page fetched | Y (the path checked wasn't in the locale-disallow list) | webfetch_summary | **3 (provisional)** | n/a | 2026-09-09 | Independently Tier 3 by design (account-based banking app) regardless of the 403's cause, which wasn't investigated further. |
| OFX | Global MTO | Y (locale exists) | Y (locale exists) | Not confirmed for any of the six | Plausible (a "daily currency update" is referenced) but URL unconfirmed | Not located | Login-free converter exists | Unconfirmed | N | Y | webfetch_summary | **Unconfirmed — no tier asserted** | n/a — needs follow-up | 2026-09-09 | Evidence genuinely too thin to call a tier; declined to guess. |
| OrbitRemit | Global MTO | Y | Y | Fiji, Samoa, Tonga, Vanuatu (+50 countries worldwide) | **N, but a live rate is genuinely embedded server-side** -- confirmed via raw fetch 2026-09-09: the meta description on both `/currency-converter/aud-to-fjd` and `/currency-converter/aud-to-top` states a real figure ("$1 AUD = 1.57014 FJD", "$1 AUD = 1.69237 TOP"), present in raw HTML with no JS required. The interactive widget itself still bails out to client-side rendering (`BAILOUT_TO_CLIENT_SIDE_RENDERING`), but the number doesn't depend on it. | Still no first-party fee **amount** found in raw bytes (only generic "fixed transfer fees" text) -- fee figures remain third-party-corroborated only, per Round 1. | **Likely Y (provisional)** — a rate is served even to a static fetch, and the vendor's own text describes a login-free calculator | Only to actually send, not to get a quote | Not observed on the main site (a support subdomain 403'd, separate infra) | Y (`Allow: /`, a few promo paths disallowed) | raw_fetch | **2, `public_quote` — BUILT: AUD→TOP (`orbitremit`), AUD→FJD (`orbitremit.aud_fjd`), NZD→TOP (`orbitremit.nzd_top`)** | **Built** | 2026-09-09, **2026-12-10 (Round 8)** | **Updated 2026-12-10** (`reports/08-expansion.md`): Round 2's "no NZD→TOP page" no longer holds; `/currency-converter/nzd-to-top` now exists with the same server-rendered comparison table, and AUD→FJD uses the same shape. Both built in Round 8. The page states no fee, so `fee` is null and cost is not computed. The new-customer promotion applies to the first $500 in the currency sent; its size differs by corridor and is parsed, not assumed (CLAIMS I3). *Round 2 note follows:* **Upgraded from "2 (provisional)" 2026-09-09** -- this is the one candidate in the Round 2 sweep that survives with real numbers in raw bytes (`reports/02-connectors.md` §5.1). Covers AU-origin AUD→TOP and AUD→FJD; **no NZD→TOP page was found** (only NZD→AUD/INR/LKR/NPR/PHP/VND listed) -- this does not serve the NZ→Tonga corridor Session 4 currently targets. Cloudflare present, not blocking. |

## Pacific corridor specialists

These matter most and are hardest to reach. In the 2023 audit the corridor specialists were
repeatedly the cheapest options — a panel that silently omits them overstates the cost of
remitting. Most of Round 1's Tier 3 findings sit here, which is the honest result, not a
shortfall in the triage.

| Provider | Type | AU origin | NZ origin | Pacific destinations served | Public FX table? | Public fee schedule? | Public calculator? | Account required? | CAPTCHA/bot wall? | robots.txt permits? | Verification method | Tier | Priority | Date checked | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Samoa Money Transfer | Corridor specialist | N | Y | Samoa (implied) | No dedicated table; a rate figure appears on the homepage itself | A static fee figure appears on the homepage itself ($10/$12) | N | Unclear | N | Y (blocks only `/wp-admin/`) | webfetch_summary | **2 (borderline)** | Low–Medium | 2026-09-09 | The figures are undated with no visible refresh mechanism — closer to a stale placeholder than a genuine daily tariff. Needs a re-check on a different date before this tier is trusted. |
| IMEX Money Transfer | Corridor specialist | Unconfirmed (found only via a third-party page) | Y | Samoa, Tonga | N (homepage rate widget unresolved — static-fetch limitation) | Partial — flat $8 NZD fee disclosed in prose/T&Cs, no tiered schedule | Not confirmed (JS-rendered rate widget, could not evaluate) | Y (ID + proof of address to send) | Not observed | Y (empty Disallow) | webfetch_summary | **3 (provisional — boundary)** | Low | 2026-09-09 | The unresolved rate widget is the one thing that could move this to Tier 2 — worth a browser-based re-check. |
| Rocket Remit | Corridor specialist | Y | Y (per other sources, not re-verified) | Cook Is, Fiji, Samoa, Tonga, Vanuatu, PNG (Solomon Is per an unverified press release) | N | N (PNG page gives only a vague "$0–5" range) | N — quote appears gated behind signup/login per FAQ text | Y (per FAQ text) | Not observed | Y (empty Disallow) | webfetch_summary | **3** | Low | 2026-09-09 | The homepage's "Get Rate" button's actual behaviour is unconfirmed — no browser session was available to click it. Worth a follow-up before treating Tier 3 as final. |
| 'Ave Pa'anga Pau | Corridor specialist (a TDB bank product) | Y | Y | Tonga | N (only a prose "~4.5% typical margin" claim) | N (only a prose "no fees" claim) | N — the site's own "how it works" copy states live quotes require account creation | Y | Not observed | AU: no robots.txt (404). NZ: fetch inconclusive, unconfirmed — needs re-check | webfetch_summary | **3** | n/a | 2026-09-09 | Own copy states live quotes are gated behind account creation. |
| Lotus Foreign Exchange | Corridor specialist / FX bureau | Y | Not checked this round | Fiji (eWire); also a MoneyGram agent for wider Pacific reach | N — the exchange-rates page is descriptive only, no live table | N | N | Unclear (login links present, not confirmed mandatory for a quote) | Not observed | No robots.txt (404) | webfetch_summary | **3** | n/a | 2026-09-09 | Talks about rates but shows none; no calculator. |
| Island Flexi Transfer | Corridor specialist | Y | – | Tonga (third-party corroborated, not first-party confirmed) | N | N | N — intake is a Google Form, not a quote mechanism | De facto (manual, via form + bank deposit) | Not observed | No robots.txt (404) | webfetch_summary | **3** | n/a | 2026-09-09 | No quote surface of any kind exists to observe. |
| Pacific Ezy | Corridor specialist | N | Y | Samoa (per the page checked) | N | N | N | Unclear — "members"-based model, not tested | Not observed | Y (empty Disallow) | webfetch_summary | **3** | n/a | 2026-09-09 | No public quote/tariff surface found on the pages checked. |
| KlickEx | Corridor specialist / fintech | Y (per third-party sources) | Y (per third-party sources) | Tonga, Samoa, Fiji, Vanuatu, PNG, Cook Is, Solomon Is (per third-party sources, not first-party confirmed) | Unknown — homepage blocked | Unknown — homepage blocked | Unknown — homepage blocked | Unknown | **Y** — homepage returned HTTP 403 to automated fetch | robots.txt names ClaudeBot and other AI crawlers as disallowed; otherwise permits with a 10s crawl-delay | raw_fetch | **3** | n/a | 2026-09-09 | Active bot wall plus explicit AI-crawler exclusion in robots.txt. |
| KlickEx Pacific | Same entity as KlickEx | – | – | – | – | – | – | – | – | – | webfetch_summary | **3** | n/a | 2026-09-09 | klickex.com is run by KlickEx Pacific Limited — this is not a separate provider on the evidence found. Kept as its own row to match the original candidate list. |
| The Ink Patch Money Transfer | Corridor specialist | Unknown | Presumed (Auckland-registered) | Samoa (inferred from name/context, not confirmed) | N | N | N | n/a — no crawlable site | n/a | n/a — no crawlable site found | webfetch_summary | **3** | n/a | 2026-09-09 | No discoverable website at all; only a Facebook page and regulator/registry listings. |
| TransCrypt | Corridor specialist (per original candidate list) | n/a | n/a | None found | N | N | N | n/a | Not observed | Y | raw_fetch | **3** | n/a | 2026-09-09 | Brand appears discontinued/absorbed into Triple-A, a B2B stablecoin infrastructure company — whole-domain 301 redirect, no Pacific consumer offering found. |
| WanTok Money | Corridor specialist | Not stated on marketing pages | Not stated on marketing pages | Vanuatu, Tonga (by domain split) | N | N | N | Unknown | n/a | n/a for wantokmoney.com (does not resolve); marketing subsites permit crawling | raw_fetch | **3** | n/a | 2026-09-09 | The actual transactional domain (wantokmoney.com) does not resolve in DNS at all — this reads as a real outage or abandonment, not a temporary blip, but was only checked once. |
| Pacific Way Money Transfer | Corridor specialist | Unverified (search snippets only) | Unverified (search snippets only) | Unverified | Unknown | Unknown | Unknown | Unknown | n/a | Could not fetch | raw_fetch | **3** | n/a | 2026-09-09 | A hard unknown, not a normal Tier 3: the server's TLS certificate doesn't cover its own hostname, so it's unreachable to any certificate-validating client. No attempt was made to bypass certificate validation. |

## Benchmark sources

Same triage, under `collect/benchmarks/`. Receiving-country central banks publishing daily
indicative rates. This scoping feeds the benchmark-choice options memo in
`reports/01-triage.md` §5 — the choice itself (CLAIMS.md E1) is the maintainer's, not made here.

| Bank | AUD rate published? | NZD rate published? | Format | Update frequency | History available? | Page stability | robots.txt | Verification method | Date checked |
|---|---|---|---|---|---|---|---|---|---|
| Reserve Bank of Fiji | Y — homepage "Exchange Rates" panel (foreign units per FJ$1, four decimals, labelled indicative) | Y — same | Server-rendered HTML on the homepage; **today only** | Business days | **None public** — no history found in the public sitemaps (1,766 URLs searched, 2026-12-10); the Round 1 `.xlsx` was not used. The series therefore starts the day collection starts (2026-12-10), with no backfill | Homepage markup; parsed by heading + date + `<h4>` currency pairs, refuses on any missing piece | Open (allow all) | raw_fetch | **BUILT 2026-12-10** as `benchmarks.rbf` (Round 8; CLAIMS I1, I2). Inverted to FJD per AUD/NZD |
| National Reserve Bank of Tonga | Y | Y | HTML table (buy/mid/sell) + downloadable `.xlsx`, 2017–current | **Confirmed daily 2026-09-09** (Round 2, `reports/02-connectors.md` §3.2) -- built, tested, run live, validated end to end. Historical file assessed separately (§3.3): 2,473 clean rows, 2017-01-02 through today, 3 stray out-of-range dates. | **Best of six** — single multi-year file, 2017–present | Joomla component route, not date-keyed; no change observed | Open (Joomla defaults, no AI-crawler rules) | raw_fetch | 2026-09-09 |
| Central Bank of Samoa | Y | Y | HTML table + downloadable, date-stamped-filename `.xlsx` | Daily (inferred: filename date matches page date, single observation) | Exists; depth unconfirmed (not opened) | Historical-file filename appears to re-date each publication — a collector would need to discover the current filename each run, not assume a fixed URL | **No robots.txt file (404)** — unrestricted by omission | webfetch_summary | 2026-09-09 |
| Reserve Bank of Vanuatu | Y | Y | HTML table, one row per business day on the page itself | **Best-evidenced daily cadence** — ~10 distinct weekday-only dated rows directly observed in one fetch | Built into the same paginated page; depth beyond ~10 days not probed | Joomla component route, not date-keyed. **TLS certificate chain is broken** — standard clients refuse the connection; this is a bigger stability risk than the URLs | robots.txt redirects into a 404 (no file actually served) — reads as unrestricted but delivery is unusual | raw_fetch | 2026-09-09 |
| Central Bank of Solomon Islands | Y | Y | HTML table only, no download found on the page checked | **Ambiguous** — page claims ~9am daily but its own "previous rate" column is dated a full week earlier, not one day earlier | None found on this page (a general "download centre" exists elsewhere, unconfirmed) | Clean CMS route, no date-keying observed | **PENDING_PERMISSION** — maintainer emailing the bank directly to ask (2026-09-09); not Tier 3. robots.txt as observed explicitly disallows `ClaudeBot` by name (Cloudflare AI-crawler blocklist) | webfetch_summary | 2026-09-09 |
| Bank of Papua New Guinea | **Not established** | **Not established** | **Not established** | **Not established** | **Not established** | **Not established** | **PENDING_PERMISSION** — maintainer emailing the bank directly to ask (2026-09-09); not Tier 3. Same Cloudflare blocklist as CBSI, explicitly disallows `ClaudeBot` | raw_fetch | 2026-09-09 |

## Next round (recorded 2026-12-10, not built)

Candidates the maintainer has approved for a later round, with the condition each build must
honour (`reports/08-expansion.md` §3.1):

| Provider | Corridor(s) | Method | Condition that must travel with the build |
|---|---|---|---|
| Wise (**built 2026-12-13**) | AUD→FJD, NZD→TOP | Tier 2, `public_quote` | Wise's **own** quote at 1,000 units only. Never the other firms' quotes on the same page: those are Wise's data about its competitors (CLAUDE.md §1.4). |
| ANZ (Australia) (**built 2026-12-13 for FJD and TOP; WST next round**) | AUD→FJD, AUD→TOP, AUD→WST | Tier 1, `client_api` | The fee table (`fx.js`) is **undated**: store `fee_schedule_date` as null, never the file's 2016 `effectiveDate`. |

## Known corridor exceptions

**Niue.** Shares a banking system with New Zealand; ordinary bank transfers are free. A
cheapest-provider ranking for NZ → Niue is misleading without annotation. The same may apply
to Cook Islands and Tokelau. Decide the exclusion or annotation rule before publication, not
after someone notices.
