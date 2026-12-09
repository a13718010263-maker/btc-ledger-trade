# STRATEGY.md — BTC Ledger: Trade 3 Assets, Keep the Most BTC

## The idea in one paragraph

The score is `final BTC × (1 − worst drawdown)`, and every trade pays 0.3%.
On the practice window the three assets' 15-minute returns slightly
mean-revert (lag-1 autocorrelation about −0.13 to −0.16 for ETH/SOL), so
chasing every wiggle loses money to fees — the kit's momentum baseline
finishes at 0.62 on the same data. Buying breakouts in a choppy or falling
market is worse: each stop-out costs the fee plus the adverse move. So this
bot does the opposite of busy: it sits in BTC and trades exactly one thing,
a confirmed, broad, multi-hour rally, with size, and protects it with a
trailing stop.

## Entry (per asset, per candle line)

All four conditions must hold:

1. **The asset trends up** — its 8-candle average is above its 48-candle
   average, and its 12-candle return is above +1%.
2. **The signal persists** — condition 1 has held for 2 consecutive lines
   (the asset's own line; a one-candle spike does not trigger a buy).
3. **The rally is broad and has lasted** — the equal-weight index of
   ETH+SOL+RAY is up more than +2% over the last 48 candles (12 hours).
   The three assets are correlated (0.5–0.8), so when the market really
   rallies they rally together; a single asset's jump is usually noise.
4. **Room to invest** — total invested is below 90% of holdings.

Then it buys **50% of total holdings** in that asset (so at most two
assets, ~100% invested at the peak of a rally).

## Exit (per asset, while holding)

- The asset's 8-candle average falls below its 48-candle average, **or**
- the price falls **3% below the peak since entry** — tightened to **1%**
  once the position is up 4% from its fill (bank the rally, don't give
  it back).

Then it sells the whole position (`sell 100`; the engine caps the sale at
what is held). After a stop-out the asset rests for **12 steps (3 hours)**
before it may re-enter, so a whipsaw cannot re-buy the same falling asset
at once.

## Bookkeeping

The bot keeps an exact shadow ledger (BTC balance, quantities, pending
orders) using the engine's own rules — fills happen at the next candle's
open with the 0.3% fee — so it always knows its positions and total
holdings when it sizes a trade. Every computation is integer arithmetic
(all prices and amounts are exact integers of pBTC; every comparison is
cross-multiplied), so there is no float, no randomness, no wall-clock:
two runs on the same candles produce byte-identical action logs.

## What it did on the practice window (2026-12-01 → 12-04)

- Score **1.0569** (final **1.0747 BTC**, worst drawdown **1.66%**,
  5 filled trades, 0 rejected orders), verified with the kit's
  `grade-local --driver process` (reproduced byte for byte).
- It made no trade at all in the window's choppy first half, and none on
  the same data with its returns inverted (score 1.0000 there): with no
  rally it simply holds BTC. The same strict filter is what keeps the
  drawdown small — the whole point of the design is that the downside of
  a quiet or falling market is ~0, while a real rally is ridden with size.

## What it does not do

No shorting (the harness has none), no leverage, no new positions in the
last steps, no trading on the first 48 candles (the slow average needs to
warm up), and no position in an asset whose trend has turned down. It
never touches the account, the wallet or any secret.
