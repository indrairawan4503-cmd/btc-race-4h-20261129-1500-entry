"""Variant A — burst rider for btc-race-4h-20261129-1500.

Original trend/momentum bot written in this session (stdlib only,
deterministic). Idea, learned from the dev window: the 24h dev window is
dead flat for 18h (no 15-bar +50bp burst at all) and then drops -1.57%
and rallies +2.22% in the last two blocks. Chasing every EMA cross in
the flat stretch bleeds ~26bp per round trip, so this bot does the
opposite of a grid: it sits in cash until a real momentum burst, scales
in with $100 tranches while the burst persists, and scales out on a
take-profit ladder plus a trailing stop. Entries and exits are split
into tranches so one big move produces many filled orders at no extra
cost (fees are proportional; each bar's pool resets, so a $100 fill
pays ~1/10th the impact of a $1000 fill).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYM = "CBBTC"
BPS = 10000
MIN_NOTIONAL = 100_000_000  # $100 in micro-USDC

# Tunable parameters (the offline sim overrides PARAMS per run).
PARAMS = {
    "fast": 8,          # fast EMA length (bars)
    "slow": 21,         # slow EMA length (bars)
    "trend": 50,        # trend EMA length (bars); entries only above it
    "burst_win": 15,    # momentum window (bars)
    "burst_bps": 25,    # min burst-window return to call it a burst
    "hi_win": 30,       # breakout window: entry only at a new hi_win-bar high
    "early_bps": 40,    # entry only within this far above the hi_win-bar low (don't chase)
    "trend_slope_bps": 10,  # min rise of trend EMA over burst_win bars
    "tranches": 10,     # max $100 buy tranches per entry sequence
    "chase_bps": 100,   # stop scaling in once price ran this far past first entry
    "tp_rungs": (35, 50, 65, 80, 95, 110, 125, 140, 155, 170),
    "trail_bps": 80,    # trailing stop below the peak since entry
    "stop_bps": 200,    # hard stop below average entry price
    "death_bps": -80,   # burst-window return below this + fast<slow = momentum dead
    "cooldown": 20,     # bars to wait after a full exit before re-entering
}

ST = {}


def reset():
    ST.clear()
    ST.update(
        {
            "n": 0,
            "ema_fast": None,
            "ema_slow": None,
            "ema_trend": None,
            "trend_hist": [],
            "closes": [],
            "flat": True,          # no open position
            "entry_px": None,      # avg entry price (price units) of open position
            "first_px": None,      # close at first tranche of this entry sequence
            "peak": None,          # highest close since entry
            "bought": 0,           # tranches bought this sequence
            "rung": 0,             # next TP rung index
            "tranche_qty": None,   # qty sold per TP rung
            "cool_until": -1,      # seq before which no new entry
        }
    )


def _ema(prev, price, n):
    k = 2.0 / (n + 1)
    return price if prev is None else price * k + prev * (1.0 - k)


def _burst_bps(closes, win):
    if len(closes) <= win:
        return None
    old = closes[-1 - win]
    return (closes[-1] - old) * BPS // old


def on_hello(state):
    reset()


def on_batch(state, batch):
    if state.warming_up:
        return []
    close = state.close(SYM)
    if close is None:
        return []
    p = PARAMS
    if "closes" not in ST:
        reset()
    ST["n"] += 1
    ST["closes"].append(close)
    ST["ema_fast"] = _ema(ST["ema_fast"], close, p["fast"])
    ST["ema_slow"] = _ema(ST["ema_slow"], close, p["slow"])
    ST["ema_trend"] = _ema(ST["ema_trend"], close, p["trend"])
    ST["trend_hist"].append(ST["ema_trend"])

    held = state.positions.get(SYM)
    qty = held.qty if held else 0
    orders = []
    seq = state.seq
    burst = _burst_bps(ST["closes"], p["burst_win"])

    if qty <= 0:
        ST["flat"] = True
        ST["entry_px"] = None
        ST["peak"] = None
        ST["bought"] = 0
        ST["rung"] = 0
        ST["tranche_qty"] = None
        if seq < ST["cool_until"]:
            return []
        # Entry: confirmed burst + new hi_win-bar high + fast above slow +
        # above a rising trend EMA. The breakout + slope filters keep the
        # bot out of flat-chop noise bursts, where every round trip bleeds.
        trend_slope = None
        hist = ST["trend_hist"]
        if len(hist) > p["burst_win"]:
            old_trend = hist[-1 - p["burst_win"]]
            trend_slope = (ST["ema_trend"] - old_trend) * BPS // old_trend
        hi_win = max(ST["closes"][-p["hi_win"]:]) if len(ST["closes"]) >= p["hi_win"] else None
        lo_win = min(ST["closes"][-p["hi_win"]:]) if len(ST["closes"]) >= p["hi_win"] else None
        if (
            burst is not None
            and burst >= p["burst_bps"]
            and hi_win is not None
            and close >= hi_win
            and lo_win is not None
            and close <= lo_win * (BPS + p["early_bps"]) // BPS
            and trend_slope is not None
            and trend_slope >= p["trend_slope_bps"]
            and ST["ema_fast"] > ST["ema_slow"]
            and close > ST["ema_trend"]
            and state.cash >= MIN_NOTIONAL
        ):
            ST["flat"] = False
            ST["first_px"] = close
            ST["bought"] = 1
            ST["peak"] = close
            return [
                {
                    "side": "buy",
                    "symbol": SYM,
                    "notional_quote_units": MIN_NOTIONAL,
                    "max_slippage_bps": 300,
                }
            ]
        return []

    # Holding a position: refresh average entry price from the account.
    if ST["entry_px"] is None or ST["bought"] == 0:
        ST["entry_px"] = held.cost * 10**7 // qty if qty else close
    entry_px = ST["entry_px"]
    if close > (ST["peak"] or close):
        ST["peak"] = close
    peak = ST["peak"] or close

    # Full exit first: hard stop, trailing stop, or momentum death.
    gain_bps = (close - entry_px) * BPS // entry_px
    trail_hit = (peak - close) * BPS // peak >= p["trail_bps"]
    stop_hit = gain_bps <= -p["stop_bps"]
    death_hit = (
        ST["ema_fast"] < ST["ema_slow"]
        and burst is not None
        and burst <= p["death_bps"]
    )
    if trail_hit or stop_hit or death_hit:
        ST["cool_until"] = seq + p["cooldown"]
        ST["flat"] = True
        return [
            {
                "side": "sell",
                "symbol": SYM,
                "qty": qty,
                "max_slippage_bps": 300,
            }
        ]

    # Scale in: while the burst regime persists and price has not run
    # too far past the first entry, add one $100 tranche per bar. Never
    # scale in once a take-profit rung has fired (no rebuying higher).
    if (
        ST["rung"] == 0
        and ST["bought"] < p["tranches"]
        and state.cash >= MIN_NOTIONAL
        and close > ST["ema_trend"]
        and ST["ema_fast"] > ST["ema_slow"]
        and close <= ST["first_px"] * (BPS + p["chase_bps"]) // BPS
    ):
        ST["bought"] += 1
        # Entry price drifts with the new tranche; recompute next bar.
        ST["entry_px"] = None
        orders.append(
            {
                "side": "buy",
                "symbol": SYM,
                "notional_quote_units": MIN_NOTIONAL,
                "max_slippage_bps": 300,
            }
        )
        return orders

    # Take-profit ladder: one tranche per rung crossed.
    if ST["tranche_qty"] is None:
        ST["tranche_qty"] = max(1, qty // max(1, ST["bought"]))
    rung = ST["rung"]
    rungs = p["tp_rungs"]
    if rung < len(rungs) and rung < ST["bought"] and gain_bps >= rungs[rung]:
        ST["rung"] = rung + 1
        sell_qty = ST["tranche_qty"]
        if rung >= ST["bought"] - 1 or sell_qty >= qty:
            sell_qty = qty
            ST["cool_until"] = seq + p["cooldown"]
            ST["flat"] = True
        # A partial sell must clear the $100 minimum at the latest close.
        if sell_qty < qty and state.value(SYM, sell_qty) < MIN_NOTIONAL:
            return []
        return [
            {
                "side": "sell",
                "symbol": SYM,
                "qty": sell_qty,
                "max_slippage_bps": 300,
            }
        ]
    return []


if __name__ == "__main__":
    makefun_bars.run(on_batch, on_hello=on_hello)
