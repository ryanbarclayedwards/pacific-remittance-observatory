## Sources read

| Bank | Publication date | Archived files (sha256 prefix) |
|---|---|---|
| nrbt | 2026-09-09 | 72d84e5201f3, ae44686cff21, d1db87b7a40a, e5c590789948 |
| nrbt | 2026-09-10 | 3ac1fa4f999a, 735c0ffd3447 |
| nrbt | 2026-09-11 | c63df5e0b16b, 701a39c91a6f, c012a0157112 |
| nrbt | 2026-09-14 | a8ce416d737a |
| nrbt | 2026-09-15 | 2e96c76e5a5d |
| nrbt | 2026-09-16 | 6fc5836d26e4, cd6f9b539d52 |
| nrbt | 2026-09-18 | 7d9452a1f779, 861e8ad357e0, e2b7d7dad011 |
| nrbt | 2026-09-21 | 73f0d2b33468 |
| nrbt | 2026-09-22 | b73ec2852611 |
| nrbt | 2026-09-23 | 7562c368a108 |
| nrbt | 2026-09-24 | e73fe7049e28 |
| nrbt | 2026-09-25 | 8958c551eaf3, ccf1dcb3fca4, 048ca53f93f2 |
| nrbt | 2026-09-28 | 292b31b0c7c4 |
| nrbt | 2026-09-30 | bfb87eac398e |
| nrbt | 2026-10-02 | 1445c4063ee0 |
| nrbt | 2026-12-10 | 25f7ff5e7848, 7f22911e1fd5, e1c3740c1c31 |
| nrbt | 2026-12-11 | 3d2d42df9b44, f7af688fbbc2, 24ff6807281e, c0db9e2254bd |
| nrbt | 2026-12-14 | 3d8d4c74dc35 |
| nrbt | 2026-12-15 | 24ec7b3b5b89 |
| nrbt | 2026-12-16 | 20198b3320a9 |
| rbf | 2026-12-10 | c0228283da95 |
| rbf | 2026-12-11 | c726f234a1af, 1d82b5321da0, dcbbe7dac324, c69fc2e79738 |
| rbf | 2026-12-14 | 1b6437a3161c |
| rbf | 2026-12-15 | c3144f47ad70 |
| rbf | 2026-12-16 | 7798b4b3bec9 |
| cbs | 2026-12-14 | triage 00-da5e5e502 |
| cbs | 2026-12-15 | d36549da1bdf, triage 03-d36549da1 |
| cbs | 2026-12-16 | fa61f94f2e37 |
| anz-australia (rates feed) | run 2026-12-13, feed effective 2026/12/10 19:30:15 UTC | aa5a8fcc06f0 |
| anz-australia (rates feed) | run 2026-12-14, feed effective 2026/12/13 19:30:14 UTC | e4560a87acaa |
| anz-australia (rates feed) | run 2026-12-15, feed effective 2026/12/14 19:30:15 UTC | 3fef1c733838 |
| anz-australia (rates feed) | run 2026-12-16, feed effective 2026/12/15 19:30:15 UTC | e505594b3c55 |

Conflicting rates for the same bank and publication date: none

## Implied AUD/USD (USD per 1 AUD)

Each bank's USD rate divided by its AUD rate. The bank's own currency cancels, so this tests whether the banks' foreign-currency rows come from the same market, not the level of the bank's own currency.

| Date | NRBT | RBF | CBS | ANZ midpoint* | NRBT vs median of 3 | RBF vs median | CBS vs median | ANZ* vs median |
|---|---|---|---|---|---|---|---|---|
| 2026-12-14 | 0.65278 | 0.65277 | 0.65271 | 0.65090 | +0.00% | +0.00% | -0.01% | -0.29% |
| 2026-12-15 | 0.64671 | 0.64595 | 0.64575 | 0.64460 | +0.12% | +0.00% | -0.03% | -0.21% |
| 2026-12-16 | 0.64563 | 0.64410 | 0.64436 | 0.64325 | +0.20% | -0.04% | +0.00% | -0.17% |
| 2026-12-10 (two banks) | 0.65902 | 0.65730 | – | – | +0.13% | -0.13% | – | – |
| 2026-12-11 (two banks) | 0.65204 | 0.65076 | – | – | +0.10% | -0.10% | – | – |

## Implied NZD/USD (USD per 1 NZD)

Each bank's USD rate divided by its NZD rate. The bank's own currency cancels, so this tests whether the banks' foreign-currency rows come from the same market, not the level of the bank's own currency.

| Date | NRBT | RBF | CBS | ANZ midpoint* | NRBT vs median of 3 | RBF vs median | CBS vs median | ANZ* vs median |
|---|---|---|---|---|---|---|---|---|
| 2026-12-14 | 0.54516 | 0.53827 | 0.53821 | 0.53773 | +1.28% | +0.00% | -0.01% | -0.10% |
| 2026-12-15 | 0.54225 | 0.53501 | 0.53505 | 0.53560 | +1.35% | -0.01% | +0.00% | +0.10% |
| 2026-12-16 | 0.54328 | 0.53683 | 0.53646 | 0.53698 | +1.20% | +0.00% | -0.07% | +0.03% |
| 2026-12-10 (two banks) | 0.54839 | 0.54191 | – | – | +0.59% | -0.59% | – | – |
| 2026-12-11 (two banks) | 0.54351 | 0.53579 | – | – | +0.72% | -0.72% | – | – |

\* ANZ midpoint = (ttbuy + ttsel) / 2 from the rates feed the same run archived, computed here for this analysis only. ANZ does not publish a mid. For NZD/USD it is ANZ's AUD/USD midpoint divided by its AUD/NZD midpoint. The feed is stamped about 19:30 UTC the day before the run.

## Pacific currencies per USD: issuing bank, other banks' cross rates, ANZ

Units of the Pacific currency per 1 USD. The issuing bank's figure is 1 / its USD rate. NRBT publishes FJD and WST against TOP, and CBS publishes FJD against WST, so each can be turned into a per-USD figure through that bank's own USD rate. Differences are against the issuer.

| Date | Currency | Issuer | Issuer's rate | Other bank's cross | vs issuer | ANZ midpoint* | ANZ* vs issuer |
|---|---|---|---|---|---|---|---|
| 2026-12-14 | TOP | NRBT | 2.4546 | none published | – | 2.4374 | -0.70% |
| 2026-12-14 | FJD | RBF | 2.3310 | NRBT 2.2892 | -1.80% | 2.2990 | -1.37% |
| 2026-12-14 | FJD | RBF | 2.3310 | CBS 2.3250 | -0.26% | 2.2990 | -1.37% |
| 2026-12-14 | WST | CBS | 2.8522 | NRBT 2.8014 | -1.78% | 2.7918 | -2.12% |
| 2026-12-15 | TOP | NRBT | 2.4618 | none published | – | 2.4757 | +0.56% |
| 2026-12-15 | FJD | RBF | 2.3414 | NRBT 2.2959 | -1.94% | 2.3048 | -1.56% |
| 2026-12-15 | FJD | RBF | 2.3414 | CBS 2.3242 | -0.73% | 2.3048 | -1.56% |
| 2026-12-15 | WST | CBS | 2.8643 | NRBT 2.7720 | -3.22% | 2.7872 | -2.69% |
| 2026-12-16 | TOP | NRBT | 2.4624 | none published | – | 2.4853 | +0.93% |
| 2026-12-16 | FJD | RBF | 2.3414 | NRBT 2.2920 | -2.11% | 2.3120 | -1.25% |
| 2026-12-16 | FJD | RBF | 2.3414 | CBS 2.3348 | -0.28% | 2.3120 | -1.25% |
| 2026-12-16 | WST | CBS | 2.8629 | NRBT 2.7767 | -3.01% | 2.7988 | -2.24% |

## Pacific cross rates

| Date | Cross | Published directly | Via the two issuers' USD rates | ANZ midpoints* |
|---|---|---|---|---|
| 2026-12-14 | FJD per TOP | NRBT 0.9326 | 0.9497 | 0.9432 |
| 2026-12-14 | WST per TOP | NRBT 1.1413 | 1.1620 | 1.1454 |
| 2026-12-14 | FJD per WST | CBS 0.81517 | 0.8173 | 0.8235 |
| 2026-12-15 | FJD per TOP | NRBT 0.9326 | 0.9511 | 0.9310 |
| 2026-12-15 | WST per TOP | NRBT 1.1260 | 1.1635 | 1.1258 |
| 2026-12-15 | FJD per WST | CBS 0.81146 | 0.8174 | 0.8270 |
| 2026-12-16 | FJD per TOP | NRBT 0.9308 | 0.9508 | 0.9303 |
| 2026-12-16 | WST per TOP | NRBT 1.1276 | 1.1626 | 1.1261 |
| 2026-12-16 | FJD per WST | CBS 0.81554 | 0.8178 | 0.8261 |

## ANZ (Australia): cost against each benchmark, split in two

ttsel / benchmark = (ANZ midpoint / benchmark) × (ttsel / ANZ midpoint). The first factor is where ANZ's own centre sits against the central bank; the second is ANZ's selling margin off its own centre. Fee is zero on all three corridors, so cost = 1 − ttsel / benchmark.

| Run date | Corridor | Benchmark (per AUD) | ANZ ttsel | Cost | ANZ midpoint vs benchmark | ttsel vs ANZ midpoint | ANZ ttbuy–ttsel spread |
|---|---|---|---|---|---|---|---|
| 2026-12-14 | AUD→TOP | NRBT 1.6023 | 1.5471 | 3.45% | -0.99% | -2.48% | 5.09% |
| 2026-12-14 | AUD→FJD | RBF 1.5216 | 1.4694 | 3.43% | -1.66% | -1.80% | 3.67% |
| 2026-12-14 | AUD→WST | CBS 1.8616 | 1.7253 | 7.32% | -2.39% | -5.06% | 10.65% |
| 2026-12-15 | AUD→TOP | NRBT 1.5921 | 1.5695 | 1.42% | +0.24% | -1.65% | 3.36% |
| 2026-12-15 | AUD→FJD | RBF 1.5124 | 1.4589 | 3.54% | -1.77% | -1.80% | 3.67% |
| 2026-12-15 | AUD→WST | CBS 1.8496 | 1.7058 | 7.77% | -2.87% | -5.05% | 10.65% |
| 2026-12-16 | AUD→TOP | NRBT 1.5898 | 1.5663 | 1.48% | +0.56% | -2.03% | 4.14% |
| 2026-12-16 | AUD→FJD | RBF 1.5081 | 1.4604 | 3.16% | -1.38% | -1.80% | 3.67% |
| 2026-12-16 | AUD→WST | CBS 1.8447 | 1.7093 | 7.34% | -2.40% | -5.06% | 10.65% |

