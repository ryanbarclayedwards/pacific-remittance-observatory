# Round 14, Phase B: browser triage

**22 December 2026.** One report, then stop (plan: `scratch/round-14/plan-browser-collection.md`).
Nothing is built. Every row below needs your decision before Phase C.

## How this was done

- **Where:** this machine, on a residential connection. Nothing here has been tried from
  GitHub's servers. A provider that works here may still be blocked from the cloud (BNZ was),
  and the first Phase C runs test that.
- **Browser:** Playwright 1.66.1 with Chromium headless shell 161.0.8219.4. The user agent is
  Chromium's own headless one, unchanged, with
  `PacificRemittanceObservatory/0.3-browser-triage (+https://github.com/ryanbarclayedwards/pacific-remittance-observatory)`
  added. No stealth plugin and nothing removed.
- **Script:** `scratch/round-14/triage.py`. It checks robots.txt for the page and for every
  request the page makes, then answers a cookie banner "reject" if it can. It does the listed
  clicks and saves three files under `scratch/round-14/triage/<provider>/<UTC time>/`:
  - `page.html.gz`, the rendered page;
  - `screenshot.png`;
  - `visit.json`, with each XHR or fetch response, the request's header **names** (never their
    values) and the robots verdict for that response.
- **Passes:**

  | Pass | When | What | Log |
  |---|---|---|---|
  | 1 | 21 Dec | Landing pages | `pass1-log.txt` |
  | 2 | 22 Dec | Corridor and amount set where needed | `pass2-log.txt` |
  | 3 | 22 Dec | Fixes and New Zealand pages | `pass3-log.txt` |
  | 4 | 22 Dec | Terms of use | `pass4-terms-log.txt` |

  There were 5 seconds between visits and pauses of a few seconds between clicks. No failed
  step was retried within a visit.
- **Never:** logged in, started a sign-up, went past the quote step, or answered a challenge.
  None was shown.

### Two corrections to my own tooling, made during the triage

1. **The challenge detector was wrong twice in pass 1.** It flagged two pages that showed no
   challenge:
   - WorldRemit, for reCAPTCHA Enterprise's invisible badge;
   - Suncorp, for an Incapsula script tag.

   The screenshots show both pages working normally. The detector now counts a challenge only
   when one is *shown*: a challenge page title or text, a visible challenge frame, or HTTP
   403/429/503. An invisible widget or a script tag is now recorded under `notes`. (Round 8 had
   the same false positive with ANZ's Incapsula script.)
2. **Three pass-1 visits never reached the provider** (OFX, Suncorp, Westpac Australia),
   because this machine went offline. That was not a block, and they were visited again in
   pass 2.

### Something I could not do

I meant to check whether each price endpoint answers **one plain request**, without a browser.
That check decides `client_api` (no browser) versus `rendered_quote`. The command was refused
by this session's permission check, so I did not do it, and I did not try another way.

The `client_api` candidates below therefore rest on what the page's own requests carried: no
cookie, no session or device header, and no key in the URL. That is good evidence, not a
test. If you want the test done, it is one request per endpoint, honestly identified, and you
need to allow it.

### Redaction before commit

Some responses and requests carried this machine's public IP address, its city, or the
browser's timezone. These came from Remitly's own config response, geolocation and analytics
services, and a tracking pixel. Other responses carried third-party content, such as reviewers'
names.

Before committing I removed all of that from the visit files:

- every response or request body from a domain other than the provider's own;
- any first-party body holding the IP address, a location or telemetry;
- the timezone in two OFX pages.

The price responses and the requests for them are untouched. **For Phase C:** run the browser
in UTC, and keep only the price response, as already planned.

## Results

### At a glance

"Quote" means the calculator showed a price for A$1,000 or NZ$1,000 that matches the response
it came from.

| Provider | Challenge? | Robots | Quote seen | Session or device ID on the price request | Terms on automated access | Recommendation |
|---|---|---|---|---|---|---|
| Remitly | No | Allowed | AU: TOP, FJD, WST. NZ: TOP | **Yes**: device ID | **Prohibited** | Your decision; buildable |
| Western Union | No | Allowed | AU: TOP (FJD, WST not tried) | **Yes**: device ID, access code, cookie | Nothing found | Build candidate |
| WorldRemit | No (invisible reCAPTCHA) | Allowed | AU: FJD only | Cookie | Not read (PDF) | Not yet established |
| Xe | No | Allowed | AU: TOP, FJD, WST. NZ: TOP | **Yes**: anonymous and device IDs | **Prohibited**, explicitly including currency data | Don't build, unless you decide otherwise |
| OFX | No | Allowed | None: no public transfer quote found | n/a | Not read | Don't build (no public quote) |
| Commonwealth Bank | No | Allowed | AU: FJD only (the bank offers no TOP or WST) | None | No website terms located | No browser needed: `client_api` candidate |
| St. George | No | Allowed | None: rates need a logon | n/a | n/a | Tier 3 |
| Suncorp | No (script tag only) | Allowed | Calculator lists FJD only; not exercised | n/a | Not read | Not yet established; low value |
| Westpac (Australia) | No | Allowed | None: "sign in to check" | n/a | n/a | Tier 3, unchanged |
| NAB | No | **Disallowed** for the calculator's own requests | Not exercised | n/a | Nothing found | Tier 3: robots |
| Kiwibank | No | Allowed | NZ: Fiji, Tonga, Western Samoa rates (TT sell) | None | Nothing found | No browser needed: `client_api` candidate |
| IMEX | No | Allowed | NZ: TOP, WST (rate and fee) | None | Nothing found | No browser needed: `client_api` candidate |
| Samoa Money Transfer | No | Allowed | NZ: one rate, "RATE:1.51", in the page's own HTML | None | No terms page (link goes nowhere) | No browser needed: `published_tariff` candidate, with caveats |
| Rocket Remit | No | Allowed | AU: TOP. NZ: TOP ("Get Rate" opens a public calculator; no sign-up) | None (one custom header, see row) | Nothing found | No browser needed: `client_api` candidate |

So far, then, **two providers need a browser and have no terms obstacle we found: Western
Union, and WorldRemit once its terms are read.** Two more need a browser and their terms
prohibit it: Remitly and Xe. Five more have their price in a public JSON file or the page's
own HTML. Those don't need a browser at all and belong in an ordinary Tier 1 round: Commonwealth
Bank, Kiwibank, IMEX, Samoa Money Transfer and Rocket Remit.

### One row per provider

#### Remitly

- **Visits:** AU corridor pages `/au/en/money-transfer/send-money-to-{tonga,fiji,samoa}` and NZ
  `/nz/en/…-to-tonga`. The URL sets the corridor and the page defaults to 1,000, so no clicks
  are needed. That is the least fragile of all the calculators.
- **Price response:** `POST api.remitly.com/graphql-public`, `remittanceEstimate`, about 1.3 KB.
  Robots allows it. The request carries `remitly-deviceenvironmentid`, which is why Round 8
  stopped. Under the 21 December rule it is allowed inside the browser and rules out
  `client_api`.
- **Seen at A$1,000:**

  | Corridor | Standard rate | Welcome rate | Welcome rate cap | Fee | Payout method |
  |---|---|---|---|---|---|
  | AUD→TOP | 1.4765 | 1.5208 | first A$700 | A$0.99 | push-to-card |
  | AUD→FJD | 1.4755 | 1.5626 | — | A$2.49, waived | push-to-card |
  | AUD→WST | 1.7872 | 1.8319 | — | A$0.99, waived | cash pickup |
  | NZD→TOP | 1.2042 | 1.2403 | first NZ$400 | NZ$3.50, waived | — |

- **Caveats for any build:**
  - The page shows a *new-customer* rate and fee waiver by default. The response carries both
    figures, so the standard rate can be recorded, with the promotion flagged.
  - The default payout method changes by corridor (push-to-card, cash pickup), and the
    response gives the fee for each payout method but **the rate only for the default one**.
- **Terms:** the User Agreement, effective 2 March 2026, §14.4 "Use", forbids using "any robot,
  spider, scraper or other automated device to access the Service". An earlier clause, before
  §9.6, says much the same.
  (`https://www.remitly.com/au/en/legal/agreement`, read 22 Dec 2026.)
- **Recommendation: your decision.** Technically it is the easiest to build. The terms
  prohibit it explicitly.

#### Western Union

- **Visit:** `/au/en/currency-converter.html`. Steps: type 1000, open the receive-currency
  picker, type "Tongan", choose TOP.
  - The picker failed in pass 2 (wrong element) and worked in pass 3. It is the most fragile
    of the four MTO calculators.
  - The URL does not set the corridor.
  - The page never goes quiet (analytics beacons), so each visit took 27–100 s.
- **Price response:** `POST www.westernunion.com/router/`, GraphQL `products`, about 5 KB.
  Robots allows it. The request carries a cookie, `device-id` and `x-wu-accesscode`, so it is
  browser only, not `client_api`.
- **Seen at A$1,000 to TOP:** the page displayed "FX: 1.00 AUD – 1.5771 TOP, Fee: 0.00 AUD". The
  response lists every pay-in and payout product. "Money In Minutes", paid by card, has rate
  1.5770082, fee 0 and payout TOP 1,577.01, which matches the display. The same product paid
  in cash has a A$12 fee. There are also strike-through figures: a A$9 fee and rate 1.4638.
- **Caveats for any build:**
  - **Pick one product** (pay-in × payout) and never average them (CLAUDE.md §6.2).
  - The strike-through figures look like a promotion against a standard price. Which one is
    "standard" needs settling before a build.
  - FJD and WST were not tried. NZD→TOP was a 404 in Round 8.
- **Terms:** the AU "digital" terms URL redirects to the global terms page. A keyword search of
  that page found no clause on robots, scraping or automated access. I read one page, not every
  WU document.
- **Recommendation: build candidate**, after one more visit to confirm FJD and WST and to choose
  the product.

#### WorldRemit

- **Visit:** the corridor page `/en-au/fiji`. The URL sets the corridor and the page defaults to
  1,000.
  - The cookie banner offered "Reject All", and the script clicked it.
  - A reCAPTCHA Enterprise **invisible** badge is on the page. Nothing was shown, and the quote
    appeared.
- **Price response:** `POST api.worldremit.com/graphql`, `createCalculation`, about 0.7 KB.
  Robots allows it. The request carries a cookie, `x-wr-platform` and `x-wr-requestid`.
- **Seen:** A$1,000 → FJD 1,545.90 at 1.5459 (crossed-out 1.4885), fee A$1.49.
  - `/en-au/samoa` fell back to the default (PHP) calculator, so **WST is not established**.
  - No Tonga page was found.
- **Terms:** the AU terms are a PDF (linked from the terms page). I did not download it, because
  downloading a file needs your OK.
- **Your call:** does a page carrying an *invisible* reCAPTCHA count as acceptable when nothing
  is shown? The rule says "if a challenge appears"; none appeared. reCAPTCHA Enterprise scores
  every visitor, though, and may start refusing from cloud IPs.
- **Recommendation: not yet established** (terms unread; WST unclear).

#### Xe

- **Visits:** `/en-au/send-money/` and `/en-nz/send-money/`. Steps: open the destination picker,
  type the country, choose it.
  - The exact text must match: "Samoa" first picked American Samoa.
  - The URL does not set the corridor.
- **Price response:** `POST launchpad-api.xe.com/v2/quotes`, about 3–10 KB. Robots allows it.
  The request carries `anonymousid` and `deviceid`, so it is browser only.
- **Seen at 1,000, bank transfer, fee 0.00:**

  | Corridor | Rate |
  |---|---|
  | AUD→TOP | 1.46412 |
  | AUD→FJD | 1.46265 |
  | AUD→WST | 1.80095 |
  | NZD→TOP | 1.20516 |

- **Caveats for any build:**
  - The page says "$0 send fee on transfers of $1,000 or more", and our amount sits exactly on
    that threshold.
  - The response also carries `additionalTransferFee: "15.00"`. Its meaning is not established.
  - Some responses carry a promotion code alongside `nonPromotionalRate`.
- **Terms:** the Terms of Use (`https://www.xe.com/en-au/legal/`) prohibit:
  - systematically extracting data "including without limitation any financial and/or currency
    data";
  - archiving, caching or scraping the content;
  - "the practice of 'screen scraping'".

  That is the most explicit prohibition in this set, and it names exactly what we would collect.
- **Recommendation: don't build**, unless you decide otherwise.

#### OFX

- **Visits:** `/en-au/` (which defaulted to the business site) and `/en-au/personal/`.
  - No transfer calculator was found on either page. Both lead to "Sign up for free".
  - A currency converter exists at `/en-au/currency-converter/`. It gives market rates, not a
    transfer quote, so it was not visited.
- **Terms:** not read.
- **Recommendation: don't build** for now. Tier 3 (account) is likely, but one more visit
  would settle it.

#### Commonwealth Bank

- **Visit:** the foreign-exchange calculator. "Send money overseas" was chosen, then FJD, then
  1000 typed.
  - The calculator's "Into" list has FJD, PGK, SBD and others, but **no TOP and no WST**.
  - The rates come from `GET www.commbank.com.au/content/data/forex-rates/AUD.json?ts=…`, a
    6.6 KB file. Robots allows it. The request sent no cookie or session header, and the only
    URL parameter is a cache-buster.
  - For FJD the file has several rates (`bbImt` 1.5645, `bsImt` 1.4613, cash and card rates),
    dated "21/12/2026 11:06:09 pm".
- **Caveat:** which field the calculator uses for a transfer is a Phase C question, to be
  settled from the calculator's own script.
- **Terms:** the "important info" page links to cookies and privacy. No website terms of use
  were located.
- **Recommendation: no browser.** It is a `client_api` candidate for AUD→FJD only, with fees
  from the dated fee PDF already noted in PROVIDERS.md. That belongs in a Tier 1 round.

#### St. George

- **Visit:** the calculator URL redirects to `/help/calculators/foreign-exchange-rates`, which
  says to log on, open an account or phone for a rate.
- **Recommendation: Tier 3**, account needed for a rate.

#### Suncorp

- **Visits:**
  - The pass-2 "block" was the detector's false positive (see above).
  - The calculator `/calculators/foreign-exchange-rate-calculator.html` lists FJD and PGK among
    18 currencies, with **no TOP and no WST**.
  - It is a "calculate in AUD" form. It was not exercised, and no rate request was seen on load.
- **Recommendation: not yet established, low value:** AUD→FJD at most.

#### Westpac (Australia)

- **Visit:** the converter URL now redirects to `/personal-banking/services/foreign-exchange-rates/`,
  which says "Sign in to check the rate available to you".
- **Recommendation: Tier 3**, unchanged. The reason is firmer: an account is needed.

#### NAB

- **Visit:** the page loads. The calculator is an app served from `x.nab.com.au`. Its own
  requests are all **disallowed by that host's robots.txt**:
  - `asset-manifest.json`;
  - `config.json`;
  - `static-shared/theme/…`.

  It then calls `customer.api.nab.com.au`. Under the rule ("a disallow on either is
  `blocked`"), that stops it. The calculator was not exercised.
- **Terms:** the website disclaimer has no clause on automated access.
- **Recommendation: Tier 3 (robots).** The previous reason ("rates behind login") is not what
  we saw: the calculator exists and is public, and robots is what rules it out.

#### Kiwibank

- **Visit:** the rates page fetches `GET rates.kiwibank.co.nz/api/v1/rates?id__in=…`, a 34 KB
  file. Robots allows it, the request sent no cookie or session header, and there is no key in
  the URL. It includes "Fiji Sell TT & Cheque", "Tonga Sell TT & Cheque" and "Western Samoa
  Sell TT & Cheque".
- **Terms:** website terms of use, with no automated-access clause found.
- **Recommendation: no browser.** It is a `client_api` candidate, as in Tier 1 for the ANZ
  build, with fees from Kiwibank's fee page.

#### IMEX

NZ only.

- **Visit:** the homepage widget reads two public JSON files:
  - `GET api.imexpacificmoney.com/api/currency_rates`, 293 B: NZD→TOP 1.29, NZD→WST 1.54, with
    maximum transfers;
  - `GET …/api/config`, giving `SENDING_FEE` 7.

  The widget showed "1 NZD = 1.29 TOP, our fee 7 NZD, total 107 NZD" for 100. Robots allows
  both, and no cookie or session header was sent.
- **Caveats:**
  - Round 1 recorded an NZ$8 fee from prose. The live config says 7.
  - The rate has two decimals and is the same at any amount.
- **Terms:** customer T&Cs, with no automated-access clause.
- **Recommendation: no browser.** It is a `client_api` candidate. This moves IMEX out of
  "Tier 3, JS widget".

#### Samoa Money Transfer

NZ only.

- **Visit:** "RATE:1.51" is plain markup in the page header, a link with no href. No request
  delivers it, so it comes with the HTML itself. The fee text says "$10 / 12 per transfer".
- **Caveats:**
  - The rate's currency pair is **not stated** (NZD→WST is implied, not written).
  - The rate is undated.
  - The fee wording does not say which service costs which.
- **Terms:** the footer's "Term & Conditions" link goes to `#`, so there is no terms page.
- **Recommendation: no browser**, and **not yet established** whether it is usable. A rate with
  no stated pair or date may not meet our evidence standard. Re-check on another date to see
  whether it moves.

#### Rocket Remit

- **Visits:** `/au/send_money/tonga/` and `/nz/send_money/tonga/`. "Get Rate" opens a public
  rate calculator. **No sign-up or login was asked for**, so it is in.
  - The page defaults to 100.
  - The price comes from `GET api.rocketremit.com/v3/remit/corridor/{AU|NZ}/TO`, about 200 B,
    with the fee in cents, `fxRate`, a `discount` block (`FIRST_TIME`) and send limits.
  - Robots allows it. The request had no cookie or session header; one custom header,
    `rr-user-agent`, was sent (its value was not recorded).
- **Seen:**

  | Corridor | Fee | Standard rate | First-transfer rate | Send limits |
  |---|---|---|---|---|
  | AUD→TOP | A$3.99 | 1.50255 | 1.58080 | A$25–1,000 |
  | NZD→TOP | NZ$0 | 1.24309 | 1.30783 | — |

  The fee and the rate are the same at any amount within the limits, and the AU limit makes
  A$1,000 the maximum.
- **Before any build:** check what `rr-user-agent` carries. If it is a key or a session, the
  provider is not `client_api`.
- **Terms:** customer T&Cs, with no automated-access clause found.
- **Recommendation: no browser.** It is a `client_api` candidate, which moves Rocket Remit out
  of Tier 3. AU Fiji and Samoa pages exist and were not visited.

## Sizes and timings

- **Price-bearing responses:**

  | Provider | Size |
  |---|---|
  | Rocket Remit | 0.2 KB |
  | IMEX | 0.3 KB |
  | WorldRemit | 0.7 KB |
  | Remitly | 1.3 KB |
  | Western Union | 5 KB |
  | Commonwealth Bank | 6.6 KB |
  | Xe | 3–10 KB |
  | Kiwibank | 34 KB |

  Archived gzipped as daily evidence, the four MTOs would add well under 50 KB a day, against
  about 800 KB a day now.
- **Failure-only snapshots:** rendered HTML is 15–135 KB gzipped, and a screenshot is
  0.1–0.8 MB.
- **This triage's own files:**
  - 20 MB in `scratch/round-14/triage/` (40 visits);
  - 10.4 MB of that is screenshots.

  That is about twice the size of the whole archive. They are committed as you approved
  (question 1). Say if you'd rather keep only the visits the report cites.
- **Time per visit:** 6–35 s for most, and Western Union 27–100 s (it never goes quiet). A
  per-provider budget of 120 s would cover everything seen.

## Decisions for you, row by row

1. **Remitly:** terms prohibit automated access. Build or not?
2. **Xe:** terms prohibit it, explicitly naming currency data and screen scraping. Recommend
   not.
3. **Western Union:** build candidate. OK to do one more visit for FJD and WST and to pick the
   product (card pay-in, cash pickup or bank payout)?
4. **WorldRemit:** OK to download and read the AU terms PDF (from WorldRemit's own CDN,
   `assets.ctfassets.net`; size not yet known)? And is an invisible reCAPTCHA acceptable when
   nothing is shown?
5. **Direct-request check:** allow one honest request per `client_api` candidate (Commonwealth
   Bank, Kiwibank, IMEX, Rocket Remit) to confirm no browser is needed? Those would then be a
   separate Tier 1 round, not Phase C.
6. **Promotions:** for every MTO that shows one, record the standard rate and flag the
   promotion, never the welcome rate as the price. Agree?

---

## Follow-up, 23 December 2026

### Your decisions (22 December)

- **Remitly and Xe:** not built. Their terms prohibit automated collection, and PROVIDERS.md
  now quotes the wording as the reason.
- **Promotions:** where a response carries both a promotional and a standard rate, store the
  standard rate as the main observation and the promotional one as its own row, with
  `rate_is_promotional = true`. Never store the promotion alone. The schema already has
  `rate_is_promotional`, `fee_is_promotional` and `promotion_detail`, so no schema change is
  needed.
- **Samoa Money Transfer:** not built unless its page states which currency pair and date the
  rate applies to.
- **Screenshots:** only for failed or blocked visits from now on, and the browser runs in UTC.
  Both are now in `triage.py`, which also drops third-party, location and telemetry bodies at
  write time instead of afterwards.

### Plain requests

You approved these. Each was one GET, honestly identified, saved to `scratch/round-14/direct/`.
IMEX got two, because its rate and its fee are separate endpoints.

| Provider | Endpoint | Result | Verdict |
|---|---|---|---|
| Kiwibank | `rates.kiwibank.co.nz/api/v1/rates` | 200 JSON, no key, cookie or session | **`client_api`, confirmed.** My request left out three of the page's IDs (including Western Samoa's, 265) by my error. The page's own request includes it. |
| IMEX | `api/currency_rates`, `api/config` | 200 JSON each, matching the page | **`client_api`, confirmed** |
| Rocket Remit | `v3/remit/corridor/AU/TO` | 200 JSON, sent without the page's `rr-user-agent` header | **`client_api`, confirmed** |
| Commonwealth Bank | `content/data/forex-rates/AUD.json` | 200 JSON, but a **stale cached copy dated 26 August 2026** (`cf-cache-status: HIT`) | **Probable only.** The page adds `?ts=<time>`, which got the current file in the browser. A plain request with it has not been tried. |

### Western Union, second visit

One visit; the converter was reloaded once between currencies. At A$1,000 it now has quotes
for **TOP, FJD and WST**. The quote request again carries a cookie, `device-id` and
`x-wu-accesscode`, so it stays browser only.

| To | Product | Paid by | Fee | Rate | Received | Struck-through fee | Struck-through rate |
|---|---|---|---|---|---|---|---|
| FJD | Money In Minutes | card | 0 | 1.5174 | 1,517.43 | A$9.00 | 1.4450 |
| FJD | Money In Minutes | cash | A$12 | 1.4788 | — | same | same |
| FJD | Direct to Bank | card | 0 | 1.5174 | — | A$1.99 | — |
| WST | Money In Minutes | card | 0 | 1.8353 | 1,835.32 | A$9.00 | 1.6880 |

Samoa has no Direct to Bank, only Money In Minutes and Mobile Money. Every online pay-in shows
a lower current price beside a struck-through one, and **neither the response nor the page
says which is the promotion.** The page links only to a general "Promotions" page. The visit
took 90 s.

### WorldRemit terms

I downloaded the PDF from WorldRemit's own CDN:

- source: `assets.ctfassets.net/…/230426_WRTermsAU.pdf`;
- 470 KB, SHA-256 `7d773ec665b568e9ebd692ee978a6caf569fc68cb82f8f9f8a0df084e6369a54`;
- marked "AU Version 01/2026".

It is kept outside the repository, because `.pdf` would be a new file type under `scratch/`.
General Terms §1.2 lists, among things a user must not do: to copy or monitor its channels "by
using any robot, spider, or other automatic device" without written permission. That is the
same kind of prohibition as Remitly's.

---

## Follow-up, 23 December 2026 (second)

### Your decisions

- **WorldRemit:** not built, because its terms prohibit it. PROVIDERS.md quotes §1.2.
- **Western Union:** the product, if it is ever built, is Money In Minutes paid by card. It
  isn't built until we know which price is standard.

### Western Union

- **Promotions page** (`/au/en/australia-promotions.html`, one visit): it lists dated campaigns
  and past winners, for example a Fiji mobile top-up offer for July 2026. It says nothing about
  the struck-through fee and rate the converter shows.

  **It does not settle which price is standard, so Western Union stays "not yet
  established".** The page lists winners' names and postcodes, so its rendered HTML and text
  are not committed; only the visit log is.
- **Terms of use, plainly:** I found no clause on automated access in Western Union's terms. I
  read:
  - the global Terms and Conditions, which the AU "Terms and Conditions Digital" link redirects
    to, by keyword search of the whole page;
  - the AU "Intellectual Property" page, which covers only its trademarks and logos.

  I found no separate website terms of use. I did not read the AU retail terms.
- **Card fee:** for Money In Minutes paid by card, the quote's fee was **0** for TOP, FJD and
  WST, against a struck-through A$9.00. The response has no separate card surcharge field, and
  none was shown.

### Commonwealth Bank, with `?ts=`

- **Request:** one plain request, `AUD.json?ts=<ms>`, returned 200 JSON (`cf-cache-status:
  MISS`). The file's own timestamp is "23/12/2026 10:06:09 am".
- **Date check:** that is 28 minutes before the request if read as Sydney time. The file
  states no timezone, and Sydney is implied by the bank, not written. **Confirmed `client_api`,
  current.**
- **Requirement:** the connector must send `ts`, as the page does. Without it the CDN serves a
  copy from 26 August 2026.
