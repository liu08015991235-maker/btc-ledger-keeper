# Strategy: BTC Ledger Keeper

Score is final BTC × (1 − worst drawdown), starting from 1 BTC of paper money,
trading ETH, SOL and RAY against BTC on 15-minute candles, 0.3% fee per fill,
orders of 20–100% of total holdings filling at the next candle's open.

## The idea

Holding BTC scores 1.0 but takes no prize without a filled trade, and in the
~62 days of public 15-minute history checked while building this, alt/BTC
pairs trended down: only about 8% of rolling 3-day windows had ETH/BTC up at
all. Frequent trading is punished twice — the 0.3% fee on every fill and the
drawdown multiplier — so the default position is BTC itself and the bot trades
rarely, only on a confirmed breakout, and scales in only while the move works.

## Entry (all must hold)

- 8-candle (2-hour) momentum at least **+2.5%** against BTC.
- Fast EMA(4) above slow EMA(16) for **all three** assets (market-wide regime,
  not one asset spiking alone).
- The asset is the **strongest** of the three by 8-candle momentum.
- Price at most 6% above the slow EMA (no chasing vertical moves).
- At most **2 entries** per window, with 32 candles (8 hours) of cooldown
  after an exit; no new entry after step 280 of 288.

## Position and exit

- Buy **50%** of total holdings; add **25%**, then **20%**, each add only
  after the price climbs another 1% above the previous add level. Add sizes
  shrink because each percent is of total holdings, not of cash — after
  50 + 25, a second 25% add would exceed the cash left once the position has
  grown and be rejected.
- Sell everything on whichever comes first: **1.5% trailing stop** from the
  peak close, **1% hard stop** below the entry fill, **+10% take-profit**, or
  step 284 (near the window's end, rather than paying the forced-sale fee on
  an unmanaged position).

## Fallback trade

If no signal fires, one minimum **20% ETH buy at step 268**, sold on the next
line. That guarantees the required filled trade with roughly one candle of
20% exposure, costing about 0.12% in fees instead of risking a drawdown.

## Validation while building

- Practice window (the kit's dev dataset, replayed through an independent
  simulator and through the bot itself, identical decisions): final
  **1.0846 BTC**, worst drawdown **1.13%**, score **1.0723**, 4 trades
  (one RAY breakout entry, two adds, take-profit exit).
- 60 rolling 3-day windows over ~62 days of public 15-minute ETH/BTC, SOL/BTC
  and RAY/BTC history: median score **0.9955**, 75th percentile 0.9977,
  90th percentile 1.0114, mean of the best three windows 1.0633, worst window
  0.9407. Most windows end with only the fallback trade; the upside comes from
  the minority of windows with a real alt/BTC trend, which the pyramiding is
  there to capture.
- Parameters were chosen on the rolling windows (median and tail together),
  not fitted to the practice window; the practice window's gain was
  concentrated in its final ~48 steps and a schedule fitted to it would not
  transfer to the final window.
