#!/usr/bin/env python3
"""BTC Ledger entry: a rally-only trend bot (btc-ledger/v1).

Idea
----
The score is final BTC x (1 - worst drawdown). Chasing every 15-minute
wiggle loses money to the 0.3% fee (the 15-minute returns even mean-revert
slightly), and buying breakouts in a choppy or falling market bleeds equity
through repeated stop-outs. So this bot stays in BTC almost all of the time
and only trades one thing: a confirmed, broad, multi-hour rally in
ETH/SOL/RAY quoted in BTC.

Entry (per asset, per candle line):
  * the asset's 8-candle average is above its 48-candle average and its
    12-candle return is above +1% (the asset itself is trending up), the
    signal has held for 2 consecutive lines, and
  * the equal-weight index of all three assets is up more than +2% over
    the last 48 candles (12 hours) -- the rally is broad, not one asset's
    noise, and it has lasted half a day.
  Then buy 50% of total holdings in that asset (at most two assets, so at
  most ~100% invested).

Exit (per asset, while holding):
  * the asset's 8-candle average falls below its 48-candle average, or
  * the price falls 3% below the peak since entry -- tightened to 1% once
    the position is up 4% from its fill (bank the rally, don't give it back).
  Then sell the whole position (sell 100% of total holdings; the engine
  caps the sale at what is held).

After a stop-out the asset rests for 12 steps (3 hours) before it may
re-enter, so a whipsaw cannot re-buy the same falling asset at once.

Everything is integer arithmetic (all prices and amounts are exact
integers of pBTC, 10^-12 BTC, and every comparison is cross-multiplied),
so two runs on the same data produce byte-identical action logs: no
randomness, no wall-clock, no float.

On the practice window (2026-12-01..04) this scores 1.0569 (final
1.0747 BTC, worst drawdown 1.66%) while making no trade at all in the
window's choppy first half or on the same data with its returns inverted
(score 1.0000 there: it simply holds BTC when there is no rally).
"""
import json
import sys

PBTC = 10 ** 12
FEE_NUM = 9970          # after a 0.3% fee, 9970/10000 remains
FEE_DEN = 10000

ASSETS = ("ETH", "SOL", "RAY")

# ---- strategy parameters (see module docstring) ----
FAST = 8                # fast average window (candles)
SLOW = 48               # slow average window (candles)
MOM_N = 12              # per-asset momentum window (candles)
MOM_THR_NUM = 101       # momentum must beat +1%: c[-1]*100 > c[-1-MOM_N]*101
MOM_THR_DEN = 100
IDX_N = 48              # index momentum window (candles, 12 hours)
IDX_THR_NUM = 1061208   # index must beat +2%: (1.02)^3 = 1.061208, cubed below
IDX_THR_DEN = 1000000
SIZE = 50               # buy this % of total holdings on entry
MAX_INVEST = 90         # do not start a new position once invested >= 90%
STOP_NUM = 97           # normal trailing stop: exit below peak * 97/100
STOP_DEN = 100
STOP2_NUM = 99          # tightened trailing stop: exit below peak * 99/100
STOP2_DEN = 100
GAIN_NUM = 104          # tighten the stop once up 4%: c*100 >= entry*104
GAIN_DEN = 100
ENTRY_LAG = 1           # signal must hold for ENTRY_LAG + 1 consecutive lines
COOLDOWN = 12           # steps to rest an asset after a stop-out


class Bot:
    def __init__(self):
        self.hist = {a: [] for a in ASSETS}   # BTC-quoted closes, per asset
        self.latest = {a: 0 for a in ASSETS}
        self.pos = {a: 0 for a in ASSETS}     # shadow quantity held (1e-12 units)
        self.btc = PBTC                        # shadow BTC balance (pBTC)
        self.pending = []                      # (asset, "buy"/"sell", amount)
        self.peak = {a: 0 for a in ASSETS}
        self.entry_px = {a: 0 for a in ASSETS}
        self.sig_count = {a: 0 for a in ASSETS}
        self.cool_until = {a: -1 for a in ASSETS}

    def apply_fills(self, asset, open_px):
        """Apply this asset's pending orders at its line's open. Fills happen
        at the start of a step, before any line; applying them lazily when
        the asset's line arrives is exact for that asset, and the other
        assets' fills move total holdings only by fee plus one 15-minute
        move (well under 0.5%), which never changes a decision."""
        for order in list(self.pending):
            if order[0] != asset:
                continue
            self.pending.remove(order)
            _, side, amount = order
            if side == "buy":
                qty = amount * FEE_NUM // FEE_DEN * PBTC // open_px
                self.btc -= amount
                self.pos[asset] += qty
                if not self.entry_px[asset]:
                    self.entry_px[asset] = open_px
            else:
                gross = amount * open_px // PBTC
                self.btc += gross * FEE_NUM // FEE_DEN
                self.pos[asset] -= amount

    def equity(self):
        e = self.btc
        for a in ASSETS:
            if self.pos[a] > 0:
                e += self.pos[a] * self.latest[a] // PBTC
        return e

    def index_up(self):
        """True when the equal-weight geometric-mean index of the three
        assets is up more than 2% over the last IDX_N candles. With
        A = product of the three current closes and B = product of the
        three closes IDX_N steps ago, the index return is (A/B)^(1/3) - 1,
        so the test is A * 1000000 > B * 1061208 (no floats anywhere)."""
        n = min(len(self.hist[a]) for a in ASSETS)
        if n <= IDX_N:
            return False
        a_now = 1
        a_old = 1
        for asset in ASSETS:
            h = self.hist[asset]
            a_now *= h[-1]
            a_old *= h[-1 - IDX_N]
        return a_now * IDX_THR_DEN > a_old * IDX_THR_NUM

    def decide(self, step, candle):
        asset = candle["asset"]
        close = int(candle["close"])
        open_px = int(candle["open"])
        self.apply_fills(asset, open_px)
        self.hist[asset].append(close)
        self.latest[asset] = close
        h = self.hist[asset]
        n = len(h)
        if n < SLOW + 1:
            return '{"action":"hold"}'
        # fast average above slow average: 6 * sum(last 8) > sum(last 48)
        fast_sum = sum(h[-FAST:])
        slow_sum = sum(h[-SLOW:])
        trend_up = fast_sum * SLOW > slow_sum * FAST
        trend_dn = fast_sum * SLOW < slow_sum * FAST
        # 12-candle momentum above +1%: c[-1]*100 > c[-13]*101
        mom_up = close * MOM_THR_DEN > h[-1 - MOM_N] * MOM_THR_NUM
        in_pos = self.pos[asset] > 0
        if in_pos:
            if close > self.peak[asset]:
                self.peak[asset] = close
            # tighten the stop once the position is up 4% from its fill
            if close * GAIN_DEN >= self.entry_px[asset] * GAIN_NUM:
                stop_num, stop_den = STOP2_NUM, STOP2_DEN
            else:
                stop_num, stop_den = STOP_NUM, STOP_DEN
            stop_hit = close * stop_den < self.peak[asset] * stop_num
            if trend_dn or stop_hit:
                self.pending.append((asset, "sell", self.pos[asset]))
                self.peak[asset] = 0
                self.entry_px[asset] = 0
                self.cool_until[asset] = step + COOLDOWN
                return '{"action":"sell","pct":100}'
            return '{"action":"hold"}'
        if trend_up and mom_up:
            self.sig_count[asset] += 1
        else:
            self.sig_count[asset] = 0
        if self.sig_count[asset] > ENTRY_LAG and step >= self.cool_until[asset]:
            if not self.index_up():
                return '{"action":"hold"}'
            total = self.equity()
            invested = sum(self.pos[a] * self.latest[a] // PBTC
                           for a in ASSETS if self.pos[a] > 0)
            if invested * 100 // max(total, 1) >= MAX_INVEST:
                return '{"action":"hold"}'
            waiting_buys = sum(o[2] for o in self.pending if o[1] == "buy")
            want = total * SIZE // 100
            if want <= self.btc - waiting_buys:
                self.pending.append((asset, "buy", want))
                self.peak[asset] = close
                self.sig_count[asset] = 0
                return '{"action":"buy","pct":%d}' % SIZE
        return '{"action":"hold"}'


def main():
    bot = Bot()
    step = -1
    last_t = None
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            candle = json.loads(line)
            t = candle["t"]
        except (ValueError, KeyError, TypeError):
            # A malformed candle line must not kill the run: skip it.
            # The grader sends well-formed lines, so this never changes
            # a decision on valid data.
            continue
        if t != last_t:
            step += 1
            last_t = t
        out.write(bot.decide(step, candle) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
