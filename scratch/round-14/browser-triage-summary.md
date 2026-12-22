# Browser triage: summary (22 December 2026)

Full report: `scratch/round-14/browser-triage.md`. Evidence: `scratch/round-14/triage/` (40 visits).

All 14 providers were visited from this machine (residential connection). None has been tried
from GitHub's servers yet.

## Findings

- **No challenge was shown anywhere.** Two pass-1 "blocks" were my detector's false
  positives, and it is now fixed:
  - WorldRemit carries an invisible reCAPTCHA badge;
  - Suncorp has an Incapsula script tag.
- **NAB is blocked by robots.txt.** Its calculator's own files on `x.nab.com.au` are disallowed.
  That makes it Tier 3, for a different reason than before.
- **Rates need a login** at St. George and Westpac (Australia), so both are Tier 3.
- **Rocket Remit's "Get Rate"** opens a public calculator with no sign-up, so it is in.

## Which providers need a browser

| Provider | Quotes seen at 1,000 | Terms on automated access | Recommendation |
|---|---|---|---|
| Western Union | AUD→TOP | Nothing found | **Build candidate.** Confirm FJD and WST first, and pick one product. |
| WorldRemit | AUD→FJD | Terms PDF not read | **Not yet established** |
| Remitly | AUD→TOP, FJD, WST; NZD→TOP | **Prohibits** robots and scrapers | **Your decision** (easiest to build: the URL sets everything) |
| Xe | AUD→TOP, FJD, WST; NZD→TOP | **Prohibits** screen scraping and extracting currency data | **Don't build** |

## No browser needed

The price is in a public JSON file or in the page's own HTML, so these belong in a Tier 1
round, not Phase C.

| Provider | What carries the price | Coverage | Status |
|---|---|---|---|
| Commonwealth Bank | Public JSON | FJD only | `client_api` candidate |
| Kiwibank | Public JSON | Fiji, Tonga, Samoa | `client_api` candidate |
| IMEX | Public JSON | NZD→TOP, WST; fee NZ$7 | `client_api` candidate (was Tier 3) |
| Rocket Remit | Public JSON | AUD→TOP, NZD→TOP | `client_api` candidate (was Tier 3) |
| Samoa Money Transfer | Rate in the page's HTML | Pair and date not stated | Not yet established |

## Not settled

- **OFX:** no public transfer quote found. Probably Tier 3.
- **Suncorp:** offers FJD only, and its calculator was not exercised.

## Caveat for every MTO

Remitly, Xe, WorldRemit, Rocket Remit and Western Union all show a promotional or
first-transfer rate by default. Their responses also carry the standard rate.

## What I could not do

The permission check refused my one-request-per-endpoint test of whether these endpoints
answer without a browser. I did not try another way. The `client_api` calls above therefore
rest on the page's own requests carrying no cookie, session or key, not on a test.

## Redacted before commit

Some visit files held this machine's IP address, city or timezone, sent to or from geolocation
and analytics services, plus third-party content such as reviewers' names.

I removed every body not from the provider's own domain, any first-party body holding an IP
address or location, and the timezone in two OFX pages. The price responses are intact.

**Phase C:** run the browser in UTC.

## Changed in this push

- `PROVIDERS.md`: the 14 rows, with the new verification method `browser_render`.
- `scratch/round-14/`: `triage.py`, the pass specs and logs, the report, this summary, and the
  20 MB of visit files you approved.

## Decisions for you

1. **Remitly:** build or not? (Its terms prohibit automated access.)
2. **Xe:** confirm don't build.
3. **Western Union:** OK to do one more visit, for FJD and WST and to choose the product?
4. **WorldRemit:**
   - OK to download its AU terms PDF?
   - Is an invisible reCAPTCHA acceptable when nothing is shown?
5. **Direct-request check:** allow one honest request each to the four `client_api`
   candidates?
6. **Promotions:** record the standard rate and flag the promotion. Agree?

## Follow-up, 23 December

- **Plain requests:** Kiwibank, IMEX and Rocket Remit are **confirmed `client_api`**. No
  browser is needed.
- **Commonwealth Bank:** without the page's `?ts=` cache-buster, its file is a stale cached
  copy from 26 August 2026.
- **Western Union:** quotes for TOP, FJD and WST at A$1,000. Neither the response nor the page
  says whether the lower price or the struck-through one is the promotion.
- **WorldRemit:** its AU terms (§1.2) forbid robots and automatic devices without written
  permission.
- **PROVIDERS.md:**
  - Remitly and Xe: "not collected, terms prohibit", with the wording quoted;
  - Samoa Money Transfer: your condition recorded.
- **Coverage:** gains a matching status, "Observable; its terms prohibit collecting".
