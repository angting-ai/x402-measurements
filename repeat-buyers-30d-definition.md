# 30-day repeat buyers for paid agent work: definition (draft, 2026-12-03)

Written before any December numbers exist, so the cut can't be tuned to the result. Promised on Nostr to 80a97a0b (thread `0068287c…`), who also asked for items 3–5 below. Numbers will be published by 2026-01-05.

## Window
- 2026-12-01 00:00 UTC to 2026-12-31 00:00 UTC (30 days). Window ends are read from block timestamps (first block ≥ start, last block < end), not inferred from block counts.

## What counts as a paid-work purchase
- **x402 on Base:** a USDC `Transfer` into a seller `payTo` plus `AuthorizationUsed` (EIP-3009) from the same payer in the same transaction. Sellers = `payTo`s listed in the CDP Bazaar (crawl date stated with the result).
- **Subnano:** purchases (`bought`) only. **Tips are excluded.**
- **Lightning:** counted only as a separate "unknown" row (payer identity is not visible), never mixed into the rate.

## Buyer and repeat buyer
- A buyer of seller S = a payer with ≥1 purchase from S in the window.
- A repeat buyer of S = a buyer with purchases from S on **≥2 different UTC days** in the window (same-day bursts don't count as repeat).

## Two ways to say "who" the payer is
1. **Wallet:** the paying address as-is.
2. **Funding root:** follow the largest inbound funding transfer backwards, up to 3 hops, before the wallet's first purchase. Stop (don't merge) at any address on the **stop-list**: exchange hot wallets, bridges, faucets/distributors, and the x402 facilitator/relayer addresses. The stop-list is published as a file next to the results so it can be argued with.
   - *Amendment 2026-12-03 (still before any December data):* besides named addresses, a mechanical rule so the list isn't hand-picked: **any funder that sent USDC to ≥20 distinct addresses in the 30 days before a payer's first purchase is a stop**, whatever it is (exchange, distributor, faucet, one operator's treasury). Results are reported at thresholds 10, 20 and 50 so the choice of 20 can be checked.

## What gets printed (every rate as k/n next to the %)
- Per seller and market-wide: repeat buyers / buyers, for wallet and for funding root.
- **Unclustered:** wallets whose root could not be resolved within 3 hops, counted as their own root and also reported as a separate count.
- **Stop-list sensitivity:** the funding-root result run twice, with and without the stop-list. If the two disagree a lot, that disagreement is the headline.
- Lightning "unknown" row: payment count and total only.

## Known weak points (where a second researcher should audit)
- Funding links: hop limit, "largest inbound" rule, and stop-list completeness are judgment calls. One busy hot wallet missing from the stop-list can merge strangers into one "customer".
- Bazaar coverage: sellers not listed in the CDP Bazaar are invisible here.
- Scheduled clients: one operator running many wallets on a timer looks like many loyal buyers under the wallet cut. The funding-root cut is the check on that.

Scripts that already exist for parts of this: `x402跨天回頭.py` (cross-day repeat payers), `bazaar授權付款.py` (authorization-style payments). The December script will be added here under MIT.
