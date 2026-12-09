# btc-ledger-trade

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/a13718010263-maker/btc-ledger-trade/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/a13718010263-maker/btc-ledger-trade/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A rally-only trend bot for the BTC Ledger bounty: it holds BTC almost all of the time and only buys ETH, SOL or RAY when a broad, multi-hour rally is confirmed, then rides it with a trailing stop. See STRATEGY.md for the rules and the practice-window result.

## Run it

```sh
python3 main.py
```

The bot reads one JSON candle line per line on stdin (asset, t, open, high, low, close, volume, all prices in pBTC) and writes one decision per line on stdout: `{"action":"hold"}` or `{"action":"buy","pct":50}` / `{"action":"sell","pct":100}`. It needs Python 3.13 and nothing else (standard library only), and it is fully deterministic: the same candles always give the same decisions.

---

<sub>Entered on [make.fun](https://make.fun/?ref=jk13pxv8&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
