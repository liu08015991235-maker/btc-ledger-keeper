"""BTC Ledger Keeper: a capital-preservation trend bot for btc-ledger/v1.

The bot starts with 1 BTC of paper money and trades ETH, SOL and RAY against
BTC on 15-minute candles. The score is the final BTC times one minus the worst
drawdown, so the default position is BTC itself: most of the time this bot does
nothing. It only risks capital on a confirmed, market-wide momentum breakout,
scales in as the move proves itself, and leaves on a trailing stop.

Entry (all must hold, evaluated on the asset's own line):
  - 8-candle momentum >= +2.5% (a strong 2-hour move against BTC)
  - fast EMA(4) above slow EMA(16) for all three assets (regime confirmation)
  - this asset is the strongest of the three by 8-candle momentum
  - price no more than 6% above the slow EMA (do not chase vertical moves)
  - at most 2 entries per window, 32 candles of cooldown after an exit

Position: buy 50% of total holdings, then add 25% twice, each add only after
the price climbs another 1% above the previous add level (so a full position
is reached only by a move that keeps working).

Exit (sell everything): 1.5% trailing stop from the peak close, 1% hard stop
below the entry fill, +10% take-profit, or near the end of the window.

Fallback: if no signal ever fires, one minimum 20% ETH buy late in the window,
sold on the next line, so the entry has its required filled trade with about
one candle of 20% exposure.

Protocol: one JSON candle per line on stdin, exactly one JSON decision per
line on stdout, flushed at once. Prices are integer strings in pBTC per whole
unit; they are converted to float ratios only for comparisons, never for
accounting (the harness keeps the ledger). Deterministic, standard library
only, no network, no files.
"""

import json
import sys

ASSETS = ("ETH", "SOL", "RAY")
STEP_MS = 15 * 60_000

FAST_SPAN = 4
SLOW_SPAN = 16
MOM_LOOKBACK = 8
MOM_MIN = 0.025
STRETCH_MAX = 0.06
MIN_BARS = 20

ENTRY_PCT = 50
# Add sizes shrink because each pct is of total holdings, not of cash: after
# 50 + 25 the cash left is under 25% of holdings once the position has grown,
# so a second 25% add would be rejected for insufficient BTC.
ADD_PCTS = (25, 20)
MAX_ADDS = len(ADD_PCTS)
ADD_STEP = 0.01

TRAIL_STOP = 0.015
HARD_STOP = 0.01
TAKE_PROFIT = 0.10

MAX_ENTRIES = 2
COOLDOWN = 32
NO_ENTRY_AFTER_STEP = 280
EXIT_AT_STEP = 284
FALLBACK_STEP = 268
FALLBACK_ASSET = "ETH"
FALLBACK_PCT = 20

HOLD = {"action": "hold"}


class Keeper:
    def __init__(self):
        self.closes = {a: [] for a in ASSETS}
        self.ema_fast = {a: None for a in ASSETS}
        self.ema_slow = {a: None for a in ASSETS}
        self.step = -1            # index of the current 15-minute step
        self.last_t = None
        self.open_asset = None    # asset currently held (one at a time)
        self.entry_px = None      # fill price of the opening buy
        self.peak_px = None       # highest close since entry
        self.entry_step = None
        self.adds = 0
        self.add_level = None     # price level of the last add decision
        self.pending = None       # (asset, side, decided_step); side buy/add/sell
        self.entries = 0
        self.cooldown_until = -1
        self.fallback_done = False

    def _momentum(self, asset):
        h = self.closes[asset]
        if len(h) <= MOM_LOOKBACK:
            return None
        return h[-1] / h[-1 - MOM_LOOKBACK] - 1.0

    def decide(self, line):
        try:
            c = json.loads(line)
            asset = c["asset"]
            t = c["t"]
            open_px = int(c["open"])
            close_px = int(c["close"])
        except (ValueError, KeyError, TypeError):
            return HOLD
        if asset not in ASSETS or type(t) is not int or open_px <= 0 or close_px <= 0:
            return HOLD

        if self.last_t is None:
            self.step = 0
            self.last_t = t
        elif t != self.last_t:
            self.step += max(1, round((t - self.last_t) / STEP_MS))
            self.last_t = t
        i = self.step

        self.closes[asset].append(close_px)
        kf = 2.0 / (FAST_SPAN + 1)
        ks = 2.0 / (SLOW_SPAN + 1)
        ef, es = self.ema_fast[asset], self.ema_slow[asset]
        self.ema_fast[asset] = close_px if ef is None else close_px * kf + ef * (1 - kf)
        self.ema_slow[asset] = close_px if es is None else close_px * ks + es * (1 - ks)

        # An order decided on this asset's previous line filled at this
        # candle's open only if this is the very next step; otherwise the
        # harness rejected it (no candle at the next step) and nothing moved.
        pend = self.pending
        if pend is not None and pend[0] == asset:
            if i == pend[2] + 1:
                if pend[1] == "buy":
                    self.open_asset = asset
                    self.entry_px = open_px
                    self.peak_px = max(open_px, close_px)
                    self.entry_step = i
                    self.adds = 0
                    self.add_level = open_px
                    self.entries += 1
                elif pend[1] == "sell":
                    self.open_asset = None
                    self.entry_px = None
                    self.peak_px = None
                    self.cooldown_until = i + COOLDOWN
                # "add": the position simply grows; entry and peak stand.
            elif pend[1] == "buy" and self.entries == 0:
                # The fallback buy never filled; allow one more attempt.
                self.fallback_done = False
            self.pending = None

        if self.open_asset == asset:
            return self._manage(asset, close_px, i)
        if self.open_asset is not None or self.pending is not None:
            return HOLD
        return self._maybe_enter(asset, close_px, i)

    def _manage(self, asset, px, i):
        self.peak_px = max(self.peak_px, px)
        held = i - self.entry_step
        fallback_exit = (
            self.fallback_done
            and self.entries == 1
            and self.entry_step >= FALLBACK_STEP
            and held >= 1
        )
        if (
            fallback_exit
            or px <= self.entry_px * (1 - HARD_STOP)
            or px <= self.peak_px * (1 - TRAIL_STOP)
            or px >= self.entry_px * (1 + TAKE_PROFIT)
            or i >= EXIT_AT_STEP
        ):
            self.pending = (asset, "sell", i)
            return {"action": "sell", "pct": 100}
        if (
            self.adds < MAX_ADDS
            and self.pending is None
            and px >= self.add_level * (1 + ADD_STEP)
            and i < EXIT_AT_STEP - 8
        ):
            pct = ADD_PCTS[self.adds]
            self.adds += 1
            self.add_level = px
            self.pending = (asset, "add", i)
            return {"action": "buy", "pct": pct}
        return HOLD

    def _maybe_enter(self, asset, px, i):
        # Prize-eligibility fallback: never traded and the window is nearly
        # over, so take one minimum-size trade and leave on the next line.
        if (
            self.entries == 0
            and not self.fallback_done
            and i >= FALLBACK_STEP
            and asset == FALLBACK_ASSET
        ):
            self.fallback_done = True
            self.pending = (asset, "buy", i)
            return {"action": "buy", "pct": FALLBACK_PCT}

        if i < MIN_BARS or i <= self.cooldown_until or i >= NO_ENTRY_AFTER_STEP:
            return HOLD
        if self.entries >= MAX_ENTRIES:
            return HOLD
        if len(self.closes[asset]) <= MOM_LOOKBACK:
            return HOLD

        mom = self._momentum(asset)
        if mom is None or mom < MOM_MIN:
            return HOLD
        # Regime: every asset's fast EMA above its slow EMA.
        for a in ASSETS:
            ef, es = self.ema_fast[a], self.ema_slow[a]
            if ef is None or es is None or ef <= es:
                return HOLD
        # Relative strength: only the strongest asset of the three.
        for a in ASSETS:
            other = self._momentum(a)
            if other is not None and other > mom:
                return HOLD
        # Do not chase a vertical move far above the slow EMA.
        if px / self.ema_slow[asset] - 1.0 > STRETCH_MAX:
            return HOLD

        self.pending = (asset, "buy", i)
        return {"action": "buy", "pct": ENTRY_PCT}


def main():
    keeper = Keeper()
    out = sys.stdout
    for raw in sys.stdin.buffer:
        line = raw.decode("utf-8", errors="replace").strip()
        decision = keeper.decide(line) if line else HOLD
        out.write(json.dumps(decision, separators=(",", ":")) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
