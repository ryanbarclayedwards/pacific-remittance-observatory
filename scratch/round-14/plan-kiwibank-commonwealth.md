# Plans: Kiwibank and Commonwealth Bank connectors (Round 14, Phase C)

**27 December 2026.** Plans only; nothing is built until you approve them. Both would be Tier 1
`client_api`: a **reconstructed** quote, never a live one (amount × the bank's published rate,
with the bank's published fee), as with ANZ.

**Read first:** both banks' terms limit how information from their websites may be used. Neither
has an automated-access clause, but Kiwibank's in particular is closer to WorldRemit's case than
to "no wording found". Under CLAUDE.md §1.4 we cannot ask for written permission (an agreement
is a dependency we do not take). So the first decision for each bank is whether to build at all.

---

## A. Kiwibank: NZD → TOP, FJD, WST

### Terms of use on automated access

Source: Kiwibank's "Website terms of use",
`https://www.kiwibank.co.nz/about-us/governance/legal-documents-and-information/website-terms-of-use/`,
read in full from the browser render of 22 December 2026
(`scratch/round-14/triage/kiwibank/20261222T115333Z/`).

- **Automated access:** there is no wording on automated access, robots, scraping or data
  extraction.
- **Scope:** "website" is defined to include "kiwibank.co.nz and related sub domains". So it
  covers `rates.kiwibank.co.nz`.
- **Two clauses restrict use of the site's information:**
  > "You must not use or distribute any information, images, screens, web pages, logos or brands
  > from our website in any public way (including reproduction on the Internet or digital copies)
  > without Kiwibank's written permission."

  > "You may not use or permit use of any part of our website for any purpose other than that
  > intended (which is the provision to you of general product and service information, and
  > information about Kiwibank)."
- **Effect:** publishing Kiwibank's rates in an open database and on a public site is a use of
  information from its website "in any public way". The terms require written permission for
  that.
- **Recommendation: do not build.** Record it in PROVIDERS.md as "Not collected: terms restrict
  public use", quoting the first clause, as was done for WorldRemit. Exchange rates are facts,
  and the clause may not be enforceable against them, but that is a legal judgement this
  project should not make for the maintainer.

### If you decide to build: source

- **Endpoint:** `GET https://rates.kiwibank.co.nz/api/v1/rates?id__in=130,240,265`.
  - The page's own request lists 32 IDs. The connector would ask for only our three.
  - The 23 December plain request (29 IDs, omitting 265 by my error) answered 200 JSON with no
    key, cookie or session.
- **Robots:** `rates.kiwibank.co.nz/robots.txt` returns 403
  `{"message":"Missing Authentication Token"}`. That is AWS API Gateway's reply for an undefined
  path, not a block. Under RFC 9309, an unavailable robots.txt (4xx) means no restrictions. The
  main site's robots.txt allows the rates page. Saved: `scratch/round-14/direct/kiwibank-rates-robots-20261227.json`.
- **Rates, all `Sell TT & Cheque`:**

  | Currency | ID | Rate on 22 Dec |
  |---|---|---|
  | FJD | 130 | 1.1997 |
  | TOP | 240 | 1.2530 |
  | WST | 265 | 1.4556 |

  On 21 December the page showed exactly these figures in its "Sending an international money
  transfer" column. Its "as at 1:26AM (NZST), 22 December 2026" matches the rates' `updated_at`.
  The page calls the rates **"Indicative"**, and the rows will say so.
- **Label conflict, for CLAIMS:** each rate's internal `name` says "Buy TT" (for example "FX
  Rate FJD Buy TT(active)"), while its `display_description` says "Sell TT & Cheque". The
  connector follows the page, which displays these as the rates for sending.
- **Freshness:** `source_last_updated` = the rate's `updated_at`.

### How the fee is charged

- **Source:** Kiwibank's "Foreign exchange rates & fees" page,
  `https://www.kiwibank.co.nz/personal-banking/accounts/international/foreign-exchange-rates-and-fees/`
  (browser render 21 December, `scratch/round-14/triage/kiwibank/20261221T122604Z/`).
- **The fee:** under "Outward international payment fee — international money transfers":
  - **NZ$10** by internet banking with charges SHA, where "overseas bank fees will be deducted
    from the payment";
  - NZ$20 with charges OUR, plus an unstated "additional fee … to cover overseas bank fees".
- **Proposed option:** internet banking, SHA, NZ$10. The OUR option's total is not published.
  Overseas banks' deductions under SHA are not published either, so the rows will say so (as
  ANZ's do).
- **On top or deducted? The page does not say.** There is no Kiwibank calculator whose code
  would show it. By your rule, the rows must not have a fee above zero with
  `amount_sent_includes_fee` null and received = amount × rate, because that drops the fee
  from the cost. Two options:
  1. **One visit** to Kiwibank's "Sending & receiving international payments" page, looking
     for a statement that the fee is debited separately or deducted. If it is stated, set the
     flag from it, quoting the line.
  2. **If it is not stated:** the cost cannot be computed. That needs a change to the
     reference cost: a connector-declared list (like `DATE_ONLY_CONNECTORS`) whose rows with a
     fee above zero and the flag null get a new status, `fee_treatment_unknown`. That is a
     methodology change (version bump, CHANGELOG), so it needs your approval. It could not be a
     blanket rule: Wise's rows have a fee above zero with the flag null, and their cost is
     correct, because Wise's quote is already net of its fee.

### Benchmarks

| Corridor | Benchmark | NZD rate published? |
|---|---|---|
| NZD → TOP | National Reserve Bank of Tonga | yes |
| NZD → FJD | Reserve Bank of Fiji | yes |
| NZD → WST | Central Bank of Samoa | yes |

All three are already collected daily.

### Rows

- **Amounts:** NZ$200, 500 and 1,000.
- **Reconstruction:** received = amount × rate; fee NZ$10, `fee_currency` NZD.
- **Option:** "Kiwibank internet banking, international money transfer, charges SHA";
  `delivery_method` Account; `funding_method` Online.
- **status_detail:** RECONSTRUCTED; "Indicative"; overseas bank deductions not included.
- **Archive:** the rates JSON is the `raw_payload_sha256`. The fee page HTML is archived daily
  as the fee artefact, with the fee parsed from its own text. If the text is not found, the fee
  is null.

---

## B. Commonwealth Bank: AUD → FJD only

### Terms of use on automated access

- **Where the terms are:** the site's footer links no website terms of use. A web search found
  `https://www.commbank.com.au/digital-banking/netbank/terms.html`, titled "Terms of use" and
  shown under "Digital Banking / NetBank / Electronic banking terms & conditions". I read it in
  full on 27 December 2026 (one plain request, saved to
  `scratch/round-14/direct/commonwealth-bank-terms-20261227.json`).
- **Automated access:** there is no wording on automated access, robots, scraping or extraction.
- **The nearest clause:** its clause 5 limits the use of site material.
  > "All information and material that appears on this site is owned by the Bank or one of its
  > group companies unless otherwise indicated. You may only use such information and material in
  > connection with the products and services being accessed via this site."
- **Scope:** it is not clear whether this page governs the public website or only NetBank. It
  sits under NetBank, but speaks of "this site".
- **Recommendation: your decision.**
  - It is weaker than Kiwibank's: there is no "written permission" requirement and no explicit
    ban on public use, and its scope is unclear.
  - But read literally, publishing the bank's rates is a use "in connection with" something
    other than accessing its products.
  - If you treat Kiwibank as "do not build", consistency points the same way here.

### If you decide to build: source

- **Endpoint:** `GET https://www.commbank.com.au/content/data/forex-rates/AUD.json?ts=<now in ms>`.
- **Robots:** checked again on 27 December. `/content/data/forex-rates/`,
  `/content/caas/…/forex/v1-0.cnt.json` and the fee PDF's path are all allowed
  (`scratch/round-14/direct/commonwealth-bank-robots-20261227.json`).
- **Which rate:** the calculator's own config (`content/caas/commbank/calculators/forex/v1-0.cnt.json`)
  says `"send-money-overseas":{"code":"bsImt",…}`. So a transfer uses **`bsImt`** (FJD 1.4572 on
  23 December), not `bbImt`. The connector archives the config daily and reads the code from it.
  If the code is not `bsImt`, or FJD is not in `allowedConversions`, the row is an error and no
  rate is taken.
- **TOP and WST:** neither is in `allowedConversions` for sending, nor in the rate file at all.
  Recorded as not offered by this calculator; no rows.
- **`ts` and freshness (your rule):**
  - The connector always sends `ts`. Without it the CDN served a copy from 26 August.
  - It reads the file's own `timeStamp` (for example "23/12/2026 10:06:09 am"). The file states
    no time zone, so the age check reads it as Sydney time; that is good to within hours, and
    the rule is 3 days.
  - If the timestamp is **more than 3 days** before the collection, or missing or unparseable,
    the row is `error` with the reason. Its rate is never used.
  - The raw `timeStamp` text goes into `status_detail`. `source_last_updated` stays null rather
    than carry an assumed time zone, unless you prefer the Sydney reading stored there with
    a flag.
- **Blocking risk:** the site sets Cloudflare's bot-management cookie (`__cf_bm`; its value is
  now not stored), and the calculator page loads a Cloudflare challenge script. The plain
  request was served, but GitHub's servers may be challenged. If they are, the row is
  `blocked` and the connector stops, with no retry.

### How the fee is charged

- **Source:** "Standard fees and charges for international payments and travel funds",
  `https://www.commbank.com.au/content/dam/commbank/personal/apply-online/download-printed-forms/ADB1784.pdf`,
  dated 23 July 2026 (read in full on 2026-09-09, `scratch/round-01/commonwealth-bank.md`).
- **The fee:** an international money transfer via digital channels (NetBank, the CommBank
  app), AUD to a foreign currency: **fee waived**. By branch it is $30. The bank says it covers
  correspondent fees for cross-currency transfers "in most cases".
- **Treatment:** `fee` = 0 AUD, `fee_schedule_date` = 2026-07-23. With a zero fee the
  on-top-or-deducted question changes nothing in the cost, so `amount_sent_includes_fee` stays
  null. Receiving-bank fees are not published, and the rows will say so.
- **Before building:** fetch the PDF once and re-read it. It may have been replaced since
  September.
- **Daily handling:** the PDF is 150 KB, too large to archive every day. Proposed: a daily
  `HEAD` request, with its headers archived. The full PDF is fetched and archived only when its
  ETag, Last-Modified or length changes. The rows cite the latest archived copy.
- **Reading the PDF** needs a text extractor (`pypdf`: free, no account, a new line in
  `requirements.txt`). If the "fee waived" wording is not found, the fee is null
  (`fee_unknown`), never 0.

### Benchmark

| Corridor | Benchmark | AUD rate published? |
|---|---|---|
| AUD → FJD | Reserve Bank of Fiji | yes, already collected daily |

### Rows

- **Amounts:** A$200, 500 and 1,000.
- **Reconstruction:** received = amount × `bsImt`; fee 0.
- **Option:** "CommBank NetBank / app international money transfer"; `delivery_method`
  Account; `funding_method` Online.
- **status_detail:** RECONSTRUCTED, with the file's own timestamp.

---

## Decisions needed

1. **Kiwibank:** build, or record "Not collected: terms restrict public use" (recommended).
2. **Commonwealth Bank:** build, or record the same. This is your call; the clause is weaker.
3. **Kiwibank, if built:** the one-page visit on fee treatment, then, if it is still unstated,
   the `fee_treatment_unknown` cost change.
4. **Commonwealth Bank, if built:** `pypdf`, the HEAD-then-fetch handling of the PDF, and
   `source_last_updated` null.
5. **Already built:** the same "public use" question may apply to ANZ, OrbitRemit and Wise. I
   have not re-read their terms for a clause like Kiwibank's; one read each would settle it.
   IMEX's T&Cs and Rocket Remit's terms were read in full and are customer agreements with no
   such clause.
