# btc-ledger-keeper

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/liu08015991235-maker/btc-ledger-keeper/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/liu08015991235-maker/btc-ledger-keeper/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A capital-preservation trend bot for the BTC Ledger bounty: it holds BTC by
default and only risks capital on a confirmed, market-wide momentum breakout
in ETH, SOL or RAY against BTC, scaling in 50% → +25% → +20% while the move
works and leaving on a 1.5% trailing stop. If no signal fires, one minimum
20% trade late in the window keeps the entry prize-eligible. See
[STRATEGY.md](STRATEGY.md) for the full rules and backtest numbers.

## Run it

```sh
python3 main.py
```

It reads one JSON candle per line on stdin
(`{"asset":"ETH","t":...,"open":"...","high":"...","low":"...","close":"...","volume":"0"}`,
prices in pBTC per whole unit) and answers each line with one JSON decision
(`{"action":"hold"}`, `{"action":"buy","pct":50}` or
`{"action":"sell","pct":100}`). Python 3 standard library only, deterministic,
no network.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
