# Plan: IMEX connector (Round 14, Phase C, first build)

**23 December 2026.** Plan only; nothing is built until you approve it.

**Why IMEX first:** it was the first provider confirmed by a plain request
(`scratch/round-14/direct/imex-rates.json`, `imex-config.json`).

## What it is

- **Provider:** IMEX Money Transfer (IMEX Ltd, Auckland). NZ origin only.
- **Corridors:** NZD→TOP and NZD→WST. Both already have a benchmark: NRBT for TOP and the
  Central Bank of Samoa for WST.
- **Tier and method:** Tier 1, `client_api`. This is a **reconstructed** quote, never a live
  one (CLAUDE.md §3 and §6 item 10). It is built exactly as the homepage widget builds its own
  figure, the same way as the ANZ connector. No browser is used.

## Terms of use on automated access

IMEX's site links three documents: Terms & Conditions, Privacy Policy and AML/CFT Policy.

- **Terms & Conditions** (`https://imexpacificmoney.com/terms-conditions/`): I read it in full
  on 22 December 2026. It is a customer agreement for sending money, and **it contains no
  wording on automated access, robots, scraping or use of the website**. There is nothing to
  quote.
- **Privacy Policy and AML/CFT Policy:** not read.
- **Decision on the record:** I found no prohibition. If you want the other two policies read
  before collection starts, that is one visit each.

## Sources

The homepage widget's script calls two unauthenticated endpoints. Each answered a plain
request on 23 December 2026 with no key, cookie or session.

| What | URL | Response on 23 December |
|---|---|---|
| Rates | `https://api.imexpacificmoney.com/api/currency_rates` | `{"data":[{"code":"NZD","exchange_rate":1,…},{"code":"TOP","exchange_rate":1.29,"max_transfer":"9100…"},{"code":"WST","exchange_rate":1.54,"max_transfer":"11500…"}]}` (293 B) |
| Fee | `https://api.imexpacificmoney.com/api/config` | `{"SENDING_FEE":7}` (17 B) |

- **Rate direction:** the widget showed 100 NZD → 129 TOP. So `exchange_rate` is destination
  units per NZ$1, which is the project's convention.
- **Fee:** the widget showed "our fee 7 NZD, total you pay 107 NZD". So the fee is added on top
  of the amount sent.

## Robots

- **Main site:** robots.txt is an empty Disallow (PROVIDERS.md).
- **API host:** the triage recorded "allowed" for `api.imexpacificmoney.com`, but its own
  robots.txt contents were not saved. Before building I will fetch it once and save it. If it
  disallows `/api/`, I stop and IMEX is `blocked`.

## Reconstruction

For each corridor and amount *A* (NZD):

- `amount_sent` = *A*;
- `fee` = `SENDING_FEE`, in NZD, added on top. `amount_sent_includes_fee` stays null, as
  elsewhere (METHODOLOGY §2.2);
- `provider_fx_rate` = `exchange_rate`;
- `amount_received` = *A* × `exchange_rate`.

These fields are fixed for every row:

| Field | Value |
|---|---|
| `collection_method` | `client_api` |
| `funding_method` | debit card (the T&Cs say online transfers are "restricted to debit cards only") |
| `delivery_method` | cash pickup (the T&Cs say funds are collected in cash at an agent) |
| `fee_schedule_date` | null: neither endpoint states a date |
| `rate_is_promotional` | null: nothing says the rate is promotional |
| `fee_is_promotional` | null, for the same reason |

The homepage also mentions bank deposits, but no separate price is published for them, so
they are not collected.

**Caveat in `status_detail`:** the rate is published to two decimals only (1.29), so the
implied margin is coarse. A rounding of ±0.005 is about ±0.4% of the amount sent.

**Archive:** both responses go under `archive/imex/YYYY/MM/DD/`, and every row carries the
SHA-256 of the rates response. The fee file's hash goes in `status_detail`, as ANZ does with
`fx.js`.

## A conflict for you to settle: amounts and limits

| Source | Fee | Limit per transfer |
|---|---|---|
| The live config (and the widget) | **NZ$7** | NZD 2,900, TOP 9,100, WST 11,500 (`max_transfer` in the rates file) |
| The T&Cs page (footer "© copyright 2021") | NZ$8 | "a maximum amount of WST 1500 or TOP 1200 per transfer (amounts below NZD 1000)" |

At today's rates, NZ$1,000 is TOP 1,290 and WST 1,540, over the T&Cs' cap.

**Recommendation:**

- Use the live endpoints for the rate, the fee and the limits, because they are the source the
  widget uses. The T&Cs' fee is already out of date, which suggests the cap is too.
- Collect NZ$200, NZ$500 and NZ$1,000, the same amounts as the other connectors.
- Put the T&Cs' cap in `status_detail` on the NZ$1,000 rows, so the conflict travels with the
  data.

**The alternative** is to record NZ$1,000 as `no_service`, citing the T&Cs. Your call.

## Files touched

All of these are existing folders and file types, so no new top-level folder.

- **`collect/imex/connector.py`** (new), modelled on `collect/anz_au/connector.py`, with:
  - `fetch` → archive → `parse_rates` and `parse_fee` → `build_observations`;
  - error rows for a missing currency, a missing or negative fee, or a non-JSON body.

  A field that disappears upstream gives `null` plus a status code, never a substitute.
- **`collect/run.py`:** an `imex` entry in `CONNECTORS`, with the static `error_row`.
- **`tests/test_imex.py`** and `tests/fixtures/imex/`: golden tests on the two responses from
  23 December, plus a test that `run.py`'s metadata matches the module.
- **`CLAIMS.md`:** a new I15 entry covering:
  - the two endpoints and the widget's arithmetic;
  - the fee of 7 against the T&Cs' 8;
  - the limit conflict;
  - "no automated-access wording in the T&Cs".
- **`PROVIDERS.md`:** IMEX's row becomes "built", with the date.
- **The site:** nothing beyond what `prep.sh` picks up.

**No workflow change:** `collect.yml` already runs `collect.run --all`. No schema or
methodology change.

## Checks and push

- **Before pushing:**
  - pytest passes on Python 3.12, judged by its exit status;
  - `normalise.validate --strict` passes;
  - one local run of the connector, whose rows are **not** committed;
  - the arithmetic is hand-checked against the widget's own display.
- **Push:** under the standing rule, as one commit.
- **First live run:** the first scheduled run from GitHub Actions is the real test, because a
  provider that answers here may not answer the cloud (BNZ). I'll check that run and report.

## Questions

1. **NZ$1,000:** collect it, with the cap noted (recommended), or record it as `no_service`?
2. **Terms:** is the T&Cs page enough, or should I read the Privacy and AML/CFT policies first?
