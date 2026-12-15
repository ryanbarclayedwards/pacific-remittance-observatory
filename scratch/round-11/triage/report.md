# Round 11 triage: Samoa (WST)

**Fetched 2026-12-14, about 03:45–03:55 UTC** (Monday afternoon in Samoa, UTC+13). Used
`scratch/round-11/fetch.py`: robots.txt checked first, the collector's honest User-Agent, one GET
per URL, at least 3 seconds between requests to a host, no retries. Every response is saved with its
headers and sha256 under `scratch/round-11/triage/<source>/`, with a log in `log.tsv`. Nothing was
written to `archive/` or `store/`, and nothing was built.

**The second CBS page fetch** (plan §1a.4) was made on 2026-12-15 at 00:30 UTC. See §1.7: the
filename re-dates with each publication and must be discovered from the link.

---

## Summary

| Source | Corridor | Result |
|---|---|---|
| **Central Bank of Samoa** | benchmark, AUD and NZD | **Collectable, Tier 1 (`published_tariff`-like).** The daily table is in the page's own server-rendered HTML. Robots.txt is 404. **No METHODOLOGY bump needed:** CBS publishes one figure per currency, so we compute no midpoint (§1.3) |
| CBS history file | backfill | Daily, **2008-01-03 to 2026-12-14**, AUD and NZD, 4,731 dates. Three defects (§1.6). Its last row matches today's page exactly |
| ANZ (Australia) | AUD→WST | Already in every archived feed and fee file: `ttsel` 1.7194, transfer fee A$0, correspondent fee 0. No fetch needed |
| **OrbitRemit** | **NZD→WST** | **Serves it.** Same table as the existing corridors, so the existing parser works unchanged |
| OrbitRemit | AUD→WST | Serves it; the same |
| OrbitRemit | Samoa fee page | `https://www.orbitremit.com/samoa` exists, and the existing fee-statement parser reads it. It states "$2 per transaction", the same shape as Tonga's and Fiji's statements (§3.3) |
| **Wise** | **NZD→WST** | **Serves it.** I11's conditions hold. **The NZ page redirects to Wise's US-locale page**, as the existing `wise.nzd_top` connector's page already does: an unrecorded finding (§4.2) |
| Wise | AUD→WST | Serves it; I11's conditions hold |

**NZD→WST (the larger corridor, B13: 13%):** two observable built providers serve it,
OrbitRemit and Wise. There is no observable bank: BNZ is Tier 3, ANZ (New Zealand) is
BLOCKED, and ANZ (Australia) has no NZD origin.

---

## 1. Central Bank of Samoa

### 1.1 Robots
`https://www.cbs.gov.ws/robots.txt` returns HTTP 404, as in September. No restriction by
omission, under the same rule the fetcher applies to every host.

### 1.2 The page
`https://www.cbs.gov.ws/daily-exchange-rates` returned HTTP 200, 61,580 bytes, with no challenge.
The page is SvelteKit, and **the table is server-rendered in the raw HTML** (`<th>Currency</th><th>SAT</th>`
followed by one `<tr>` per currency). No script needs to run, and there is no separate data endpoint to call.

The page's own words, in order:

- "Please note that these are indicative rates only but not for market use. Kindly refer to the
  commercial banks for market exchange rates."
- "Units of Foreign Currency per ST1.00:"
- "SAT/USD: **Sell** - 0.34211 **Buy** - 0.35911"
- a table with columns Currency and SAT: USD 0.35061, **NZD 0.65144, AUD 0.53716**, EUR 0.325,
  FJD 0.81517, JPY 56.58068, GBP 0.2712, CNY onshore 2.34283, CNY offshore 2.3442
- "Last updated 14 Dec 2026"
- a link "Historical Daily Rates." to `/media/Historical-Daily-Rates141226.xlsx`.

The page's embedded data also carries the CMS's own `lastUpdated:"2026-12-13T22:53:29.274Z"`.
That is 11:53 on 14 December in Samoa, so the page appears to be updated late each morning,
Samoa time. One observation, so treat this as indicative.

### 1.3 What kind of rate: the question for the METHODOLOGY bump

**CBS publishes a single figure per currency. It does not publish only a buy and a sell.** So
the case that would need a bump, where we compute a midpoint ourselves, does not arise. The
connector would store CBS's own figure and invert it to WST per AUD or NZD, exactly as RBF's is
handled (RBF: one "indicative" figure per currency, foreign currency per FJD, inverted).

**For the record:** CBS's single USD figure, 0.35061, is exactly the midpoint of its own published
USD sell (0.34211) and buy (0.35911). So CBS's figure appears to be a mid rate that CBS itself
computes. **But the page does not call it "mid".** The column is headed "SAT". It should be
described as "CBS's published indicative rate", never as "mid", unless CBS says so. AUD and NZD
have no published buy or sell, so the midpoint relationship can't be checked for them. For comparison, NRBT publishes
BUY, MID and SELL columns and the project uses its labelled MID; RBF publishes one unlabelled figure, like CBS.

**Conclusion: no METHODOLOGY bump.** CBS is the same kind of source as RBF.

### 1.4 Collection design implied
- Read the table from the HTML, and take the date from "Last updated DD Mon YYYY". The
  `provider_quote_timestamp` uses the project's date-only, midnight-UTC convention, as RBF does.
- The xlsx isn't needed for daily collection.
- Weekends: no new figure is expected. The benchmark carry-forward rule (CLAUDE.md §1.1)
  applies, flagged.

### 1.5 The history file
`https://www.cbs.gov.ws/media/Historical-Daily-Rates141226.xlsx` was reached through the link on
the page, not guessed. HTTP 200, 482,891 bytes, a genuine Excel 2007+ file.

- **One sheet per year, 2008–2026**, with columns Date, USD, NZD, AUD, EUR, FJD, JPY, GBP. Every
  AUD and NZD cell on a dated row is numeric.
- **4,731 distinct dates, 2008-01-03 to 2026-12-14**, business days only.
- **The last row (14 Dec 2026: AUD 0.53716, NZD 0.65144) equals today's page exactly.**
- Orientation: the headers alternate between "TALA/AUD" (2008, 2013 onwards) and "AUS/TALA"
  (2009–2012), but the values are continuous across both changes. For example, 31 Dec 2008
  is 0.4876 and 5 Jan 2009 is 0.48317. So every sheet is foreign currency per tālā, as on the
  page, whatever its header says.
- Day-to-day moves over 5%: 3 of 4,730, all in October 2008 (the financial crisis).
- Full per-sheet summary: `scratch/round-11/triage/cbs/xlsx-summary.txt`.

### 1.6 History defects (CBS's own file)
1. **Sheets "2010" and "2011" are swapped.** Sheet "2010" holds 2011's dates and sheet "2011"
   holds 2010's. The dates themselves are consistent, so this is a sheet-naming error.
2. **2015-06-30 appears in three sheets** ("2013", "2014" and "2015"), each time with the same
   AUD and NZD values.
3. **2026-01-12 appears twice in sheet "2026" with different values** (AUD 0.5378 / NZD 0.6271,
   and AUD 0.52087 / NZD 0.6132). Probably one is a mis-dated row, but which one can't be told from
   the file. Any import would have to exclude both and log them, as the NRBT backfill does with its
   out-of-range rows. It must not pick one.

There are no WST rows in the store, and the 2023 audit didn't cover Samoa. So the history would
price no existing observation. It would give Over time a benchmark line before collection
began. **Recommendation:** leave the import to a later round, as a manually run one-off like
`collect/backfill_nrbt_historical.py`. The current file is archived here as evidence.

---

### 1.7 Second-day fetch (added 2026-12-15)
`https://www.cbs.gov.ws/daily-exchange-rates` was fetched again at about 00:30 UTC on 15 December
(`cbs/03-d36549da1bdf.body`, HTTP 200, robots still 404). Results:

- "Last updated 15 Dec 2026", with the CMS `lastUpdated:"2026-12-14T19:53:32.729Z"` (08:53 on
  15 December in Samoa). AUD 0.54066, NZD 0.65252.
- **The history file's link changed** from `/media/Historical-Daily-Rates141226.xlsx` to
  **`/media/Historical-Daily-Rates151226-1.xlsx`**. So the filename re-dates with each
  publication (DDMMYY), and it can also carry a suffix no pattern predicts ("-1"). **The
  filename must be discovered from the page's link every time, never built from the date.** This
  confirms the September inference and METHODOLOGY §2.3's caveat. The daily connector reads the
  HTML table, so it doesn't depend on the file. Only the later history import does.
- The page was updated at 11:53 and 08:53 Samoa time on two consecutive days. So the morning
  update holds on two observations, and the time varies.

---

## 2. ANZ (Australia), AUD→WST

From the 13 December run's own archive (`archive/anz-australia/2026/12/13/`):

- the feed's `"WST": {"unit": "TALA", "country": "SAMOA", "ttbuy": 1.9021, … "ttsel": 1.7194 …}`,
  effective `2026/12/10 19:30:15 UTC`;
- `fx.js` lists `samoa` with `wst` allowed. `parse_fees(…, "samoa", "WST")` gives a transfer fee
  of 0 and a correspondent fee of 0.

Adding `"WST": ("WSM", "samoa")` to `anz_au.CORRIDORS` is all the build needs.

## 3. OrbitRemit

### 3.1 NZD→WST (priority)
`https://www.orbitremit.com/currency-converter/nzd-to-wst`: HTTP 200, robots `Allow: /`, sha256
`37e2fb47f43d…`. The existing `collect.orbitremit.corridor.parse_comparison_table(html, "NZD", "WST")`
returns, in WST:

| NZ$ | 5 | 10 | 25 | 50 | 100 | 500 | 1,000 | 5,000 |
|---|---|---|---|---|---|---|---|---|
| WST | 7.68 | 15.35 | 38.38 | 76.76 | 153.53 | 767.63 | 1,510.74 | 7,455.66 |

The new-customer promotion statement is present, with a cap of $500. As on every OrbitRemit
corridor, there is no 200 row: the existing connectors collect what the table lists.

### 3.2 AUD→WST
`…/currency-converter/aud-to-wst`: HTTP 200, sha256 `a2f7eee37d6a…`. A$500 → 930.47 and
A$1,000 → 1,831.22, plus the rest of the table. The promotion statement is present, with a cap
of $500.

### 3.3 Samoa fee page
`https://www.orbitremit.com/samoa`: HTTP 200. So the URL I'd guessed by analogy exists. The
existing `parse_fee_statement(html, "Samoa")` returns this, verbatim:

> "Sending WST from Australia or New Zealand with OrbitRemit costs just $2 per transaction, and
> transfers over $10,000 are fee-free. … First transfer is fee-free: The fee-free promotion is
> valid on your first transfer only and applies when you pay via bank transfer or PayID."

**This is the same shape as Tonga's and Fiji's statements** (CLAIMS I5: "$4 per transaction"
for Tonga, "$1" for Fiji), with the same first-transfer footnote. *Corrected 2026-12-14, on the
maintainer's review: the first version of this report called it a different shape. It isn't.*

**Why it isn't applied (Round 9, CLAIMS I5 and I6):** the converter's rates are new-customer
rates (blended above the $500 cap), and a per-transaction fee is what a returning customer pays.
Pairing them gives a price nobody pays. The unstated currency of "$" (A$ or NZ$) is a second,
lesser reason. So the statement is recorded verbatim and never applied, `fee` stays null, and the
standard cost is `fee_unknown`. The existing labelled scenario ("New customer, first transfer,
paid by bank transfer or PayID", fee 0) applies to OrbitRemit's WST corridors exactly as to Tonga
and Fiji, once `COUNTRY_PAGES` has Samoa and the reference cost has a WST benchmark.

## 4. Wise

### 4.1 AUD→WST
`https://wise.com/au/currency-converter/aud-to-wst-rate`: HTTP 200, robots allowed.
`comparisonTable` has source AUD, target WST, `sendAmount` 1000, and exactly one `alias: "wise"`
among 5 quotes. The existing `select_own_quote` returns rate 1.85223, fee 56.13, received
1,748.26, `dateCollected` 2026-12-14T03:50:07Z. Its arithmetic guard passes.

### 4.2 NZD→WST (priority), and a finding about the existing `wise.nzd_top`
`https://wise.com/nz/currency-converter/nzd-to-wst-rate` was **redirected to
`https://wise.com/us/currency-converter/nzd-to-wst-rate`** (the canonical link and `lang="en-US"`
say the same). `comparisonTable` has source NZD, target WST, `sendAmount` 1000, and exactly one
`alias: "wise"` among 6 quotes, the others being NZ banks and OFX. The quote: rate 1.52837, fee
58.35, received 1,439.19. The guard passes.

**The same redirect already happens to the built connector.** Round 10's triage of
`…/nz/currency-converter/nzd-to-top-rate` also recorded `final_url` `https://wise.com/us/…`
(`scratch/round-10/triage/wise/*.meta.json`). So `wise.nzd_top` has been reading Wise's
US-locale page since it was built. **This wasn't recorded** in CLAIMS I11, PROVIDERS.md or
report 10. The comparison table is still NZD-source with New Zealand competitors, so it is
plausibly the same NZD quote. But whether the US page's fee or rate would differ from an NZ
page's isn't established, and the locale is a property of the source that the row should
disclose. It's not red: the connector works and its guard holds. It's a §1.7 recording gap
(§5.3).

## 5. Triage arithmetic, not observations

The purpose is only to catch an orientation or unit error before building. These figures are
from triage files, not the store, and are not to be published.

| Provider, at 1,000 | Received (WST) | Shortfall vs CBS 14 Dec |
|---|---|---|
| OrbitRemit AUD→WST (promotional/blended) | 1,831.22 | 1.63% (no fee applied) |
| OrbitRemit NZD→WST (promotional/blended) | 1,510.74 | 1.58% (no fee applied) |
| Wise AUD→WST | 1,748.26 | 6.09% |
| Wise NZD→WST | 1,439.19 | 6.25% |
| ANZ AUD→WST, `ttsel` 1.7194 (feed of 10 Dec) | — | 7.86% vs CBS 10 Dec |

CBS 14 Dec: 1.86164 WST per AUD and 1.53506 per NZD (inverted from 0.53716 and 0.65144). All are
positive and of plausible size, so there's no sign of an inverted rate.

---

## 6. Decisions for the maintainer before the build

**Answered 2026-12-14:**
1. **The CBS history import:** a later round.
2. **OrbitRemit's "$2":** recorded verbatim and unapplied, with `fee` null, for the reason in
   §3.3 (corrected). **Apply the existing labelled scenario** (new customer, first transfer,
   fee 0, bank transfer or PayID) to OrbitRemit's WST corridors, exactly as for Tonga and Fiji.
3. **Wise's redirect:** (a). Record it in CLAIMS I11 and PROVIDERS.md, and add the final URL to
   each NZD Wise row's `status_detail`, as its own push changing `wise.nzd_top`.

**Build order:** CBS first, then a cloud run showing it observed, then the WST providers. It
starts once (i) the first scheduled run shows `wise.*` and `anz_au` green, and (ii) the second
CBS fetch confirms the filename behaviour.

*The questions as put:*

1. **The CBS history import:** a later round (recommended), or this one.
2. **OrbitRemit Samoa's "$2" fee with an unstated currency:** keep it verbatim and unapplied,
   with `fee` null and cost `fee_unknown`, as for Tonga and Fiji (recommended). Or record it as
   a labelled scenario, the way Round 9's first-transfer scenario was.
3. **Wise's US-locale redirect for NZD pages:**
   - (a) record it now in CLAIMS I11 and PROVIDERS.md, and note it in each NZD Wise row's
     `status_detail` with the final URL, which is a connector change to `wise.nzd_top` in its
     own push (recommended);
   - (b) record it only.
   - Either way, NZD→WST would be built the same way, disclosing it.
