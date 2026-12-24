# Plan: Rocket Remit connector (Round 14, Phase C, second build)

**24 December 2026.** Plan only; nothing is built until you approve it.

## What it is

- **Provider:** Rocket Remit, a trading name of mHITs Limited (AUSTRAC IND100252593-001; NZ FSP
  FSP1006542, as its terms state). Origin: Australia and New Zealand.
- **Corridors proposed:** AUD→TOP and NZD→TOP. Both were seen in the browser on 22 December, and
  AUD→TOP was confirmed by one plain request on 23 December. **NZD→TOP has not had a plain
  request**; the first local run is that check. TOP has a benchmark (NRBT).
- **Not proposed:** Fiji, Samoa and the other Rocket Remit countries. Their AU pages exist but
  were not visited. CLAUDE.md §4 says small over broad. Each would need one plain request and
  your approval.
- **Tier and method:** Tier 1, `client_api`. No browser. Unlike IMEX, the API returns the
  provider's own fee and rate for the corridor, not a page widget's arithmetic inputs. The
  amount received is still calculated by us (amount × rate), so the rows are marked
  RECONSTRUCTED, as with ANZ and IMEX.

## Terms of use on automated access

- **Read:** the Australian Terms & Conditions, `https://www.rocketremit.com/au/terms-conditions/`,
  read in full from the browser render of 22 December 2026
  (`scratch/round-14/triage/rocket-remit/20261222T115257Z/`). They are about 2,500 words.
- **Finding:** they hold **no wording on automated access, robots, scraping, data extraction or
  use of the website**. There is nothing to quote. Every section is about a registered customer's
  account: registration, SIM and mobile security, passwords, cancellation, funding, transaction
  limits, AML reporting, bonus funds, unused accounts, fees, identity verification, data
  retention, and variation of terms. The nearest clauses are "Misuse and Fraud" and "Rocket
  Remit right to suspend or cancel service". Both are about account holders, not site visitors.
- **Not read:** the New Zealand terms page (`/nz/terms-conditions/`, if it exists) and any
  privacy policy. One visit would read the NZ terms before NZD→TOP is collected, if you want
  that.

## Source

`GET https://api.rocketremit.com/v3/remit/corridor/{AU|NZ}/TO`. The public "Get Rate"
calculator on `/au/send_money/tonga/` and `/nz/send_money/tonga/` calls it. No sign-up or login
is asked for.

Responses seen:

| Corridor | Seen | `fee` (cents) | `fxRate` | `discount` | `sendLimit` (cents) |
|---|---|---|---|---|---|
| AU/TO | browser 22 Dec | 399 | 1.50254688 | fee 0, fxRate 1.58080453, `FIRST_TIME` | 2,500–100,000 |
| AU/TO | plain request 23 Dec | 399 | 1.50238464 | fee 0, fxRate 1.58063384, `FIRST_TIME` | 2,500–100,000 |
| NZ/TO | browser 22 Dec | 0 | 1.24308576 | fee 0, fxRate 1.30782981, `FIRST_TIME` | 2,500–100,000 |

- **Rate direction:** the AU calculator showed 100 AUD → 158.08 TOP at "1 AUD = 1.581 TOP" (the
  first-transfer rate). So `fxRate` is destination units per unit sent, the project's convention.
- **Fee unit:** cents. 399 means A$3.99, as the triage page showed.
- **No timestamp** is in the response, so `source_last_updated` is null.

### The two §1.5 conditions

1. **robots.txt:** the triage recorded "allowed" for `api.rocketremit.com`, but its contents were
   not saved. As with IMEX, I will fetch it once and save it to `scratch/round-14/direct/`
   before building. If it disallows `/v3/`, I stop and Rocket Remit is `blocked`.
2. **No key, token or session is needed.** Two points need your attention:
   - **`rr-user-agent`.** The page sends a custom request header of that name; its value was
     not recorded. The plain request on 23 December sent **only** our honest User-Agent and got
     the same JSON. So the header is not needed, and the connector will not send it.
   - **`x-auth-token`, issued by the server.** Each response carries an `x-auth-token` header.
     It is a signed token for an anonymous user (role `ROLE_ANONYMOUS`), valid for 30 minutes,
     and it is given to every caller unasked. The connector never reads it and never sends it
     back, so this is not credential use. **But the archive stores response headers verbatim**
     (`collect/archive.py`, as it does for every provider's cookies today). So each daily
     archive file would hold one expired anonymous token. One is already committed, in
     `scratch/round-14/direct/rocket-remit-au-to.json`; it expired on 22 December at
     about 23:38 UTC.

     **Decision for you:**
     - (a) accept it as part of the response. This is my recommendation: the archive records
       what was received, and the token grants nothing beyond what any visitor gets;
     - (b) drop that one header from Rocket Remit's envelopes. This would be a change to
       `collect/archive.py` that every connector shares, so it would be a separate pull
       request.

## Reconstruction

For each corridor and amount *A*:

- **Amounts:** A$/NZ$ 200, 500 and 1,000. The AU limit is A$25–1,000, so 1,000 is at the
  maximum and allowed. An amount outside `sendLimit` gives `no_service`, never a quote.
- **Standard row (the main observation):**
  - `provider_fx_rate` = `fxRate`;
  - `amount_received` = *A* × `fxRate`;
  - `fee` = `fee` / 100, in the sending currency;
  - `fee_is_promotional` and `rate_is_promotional` = false.
- **First-transfer row (its own row, by the standing promotions rule):**
  - `provider_fx_rate` = `discount.fxRate`, `fee` = `discount.fee` / 100;
  - `rate_is_promotional` = true;
  - `fee_is_promotional` = true where the discount fee differs from the standard fee
    (AU: 3.99 → 0). On NZ, where both fees are 0, it is false;
  - `promotion_detail` = "FIRST_TIME discount in Rocket Remit's corridor data: a new customer's
    first transfer".

  It is never stored without the standard row beside it. If `discount` is absent, only the
  standard row is written.
- **Option:** `option_name_raw` "Rocket Remit app/web transfer to mobile wallet";
  `delivery_method` "Mobile wallet" (Digicel MyCash in Tonga, as the page states).
  `funding_method` stays null: the calculator does not say which payment method its price
  applies to. The terms allow loading funds from your own bank account, credit card or debit
  card.
- **Precision:** `fxRate` has about eight decimals, so the margin is not coarse, unlike IMEX.

### Fee on top or deducted — decision for you

- **What the source shows.** The calculator lays the transfer out as follows:
  - "Send amount 100.00 AUD"
  - "First transfer FREE 0.00 AUD"
  - "**Total to Pay** 100.00 AUD"
  - "Receive amount 158.08 TOP", which is 100 × the rate, with nothing deducted.

  That layout says the fee is added to what the sender pays, the same pattern as IMEX's "TOTAL
  YOU PAY".
- **The caveat.** An anonymous visitor only ever sees the first-transfer price, where the fee
  is 0. So the page never showed a non-zero fee being added. The standard A$3.99 appears only
  in the JSON.
- **Recommendation:** `amount_sent_includes_fee = false` on the AU rows, citing the "Total to
  Pay" line, with that caveat in `status_detail` and CLAIMS. Under METHODOLOGY v0.16 the A$3.99
  then counts in cost (about 2.0 points at A$200).
- **The alternative** is null, which leaves the fee shown but uncounted: the cost understates
  by the same amount. On NZ the fee is 0, so the choice changes nothing there.

### The standard price is not displayed

- This is the Western Union question in a milder form. The page shows anonymous visitors only
  the promotional price.
- Unlike Western Union, the provider's own data labels both prices: top-level `fee`/`fxRate`,
  and a `discount` block typed `FIRST_TIME`. So which price is standard is stated by the
  source, not inferred.
- I recommend building on that basis. I will record in PROVIDERS.md and CLAIMS that the
  standard price is taken from the JSON and is not shown on the page.

## Errors, evidence, tests

- **Evidence:** each corridor's JSON is archived under `archive/rocket-remit/` and is the
  `raw_payload_sha256` of both rows from it.
- **Error rows:** connection failure → `error`; challenge → `blocked`; non-200 → `error`; a
  missing `fxRate` → `error`, with a non-positive rate counted as missing. A missing `fee` keeps
  the rate and writes `fee` null (`fee_unknown`), never 0.
- **Tests:** `tests/test_rocket_remit.py` with fixtures from the 22 and 23 December responses:
  - exact parse;
  - cents → units;
  - promotional row beside the standard row, never alone;
  - limits → `no_service`;
  - a missing fee → null;
  - the cost of an AU row with the fee on top (if you choose false);
  - the four fetch failures;
  - schema validity;
  - the registry test.
- **Records:**
  - CLAIMS I17: endpoint, units, the "Total to Pay" evidence, the anonymous token, and that
    the terms have no automated-access wording;
  - PROVIDERS.md row marked built;
  - `collect/run.py` entry.
- **Run:** once locally, into the scratchpad, not the real store. I show you the rows, then push
  under the standing rule.

## Decisions needed

1. **Corridors:** AUD→TOP and NZD→TOP only (recommended), or Fiji and Samoa too, each after one
   plain request.
2. **`x-auth-token` in the archive:** (a) accept (recommended) or (b) a separate archive change.
3. **Fee on top for AU:** `false`, citing "Total to Pay" with the caveat (recommended), or null.
4. **NZ terms:** one visit to read them before NZD→TOP is collected, or the AU terms are enough.

## Outcome, 24 December 2026 (maintainer decisions of 24 December)

- **Corridors:** one plain request each, AU and NZ to TO, FJ and WS. All six answered, and all
  six have a benchmark, so all six are built (`scratch/round-14/direct/rocket-remit-*-20261224.json`).
- **Fee: deducted, not on top.** The plan above got this wrong. The calculator's own code
  (`scratch/round-14/direct/rocket-remit-main-js-excerpts.txt`) computes the receive amount as
  `(n-this.effectiveFee)*this.effectiveRate`, and "Total to Pay" is the send amount itself.
  So `amount_sent_includes_fee = true` and amount received = (amount − fee) × rate. The fee
  is counted in cost through the amount received, the Round 4 path, and not by the v0.16
  fee-on-top rule.
- **Token:** `collect/archive.py` no longer stores the values of cookie, authorization or
  token-bearing headers for any connector, only their names. The committed response is redacted.
- **`rr-user-agent`:** `main.js` sends `RR-User-Agent` only on `POST /remit/advice`, the
  send step, which the collector never calls. The corridor request does not need it.
- **NZ terms:** read on 24 December. They are the same text as the AU terms, with no wording on
  automated access.
