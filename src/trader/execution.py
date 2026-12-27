"""Tick-level (1-second) order execution against back-adjusted ES data.

Conventions:
* Market orders fill at the open of the first 1s bar after the decision (plus SLIPPAGE_TICKS, now 0).
* Stop orders trigger when the 1s low (long) / high (short) touches the stop; fill at the worse of
  stop and that second's open (gaps fill at the gap price).
* Limit (target) orders fill when touched (TRADE_THROUGH_TICKS = 0).
* If a stop and a target are both touched in the same second, the stop wins.
Slippage and commission are zero: Serac applies costs on their side (Tyson, Dec 20).
"""
from __future__ import annotations
import numpy as np
from .data import TICK, Market

SLIPPAGE_TICKS = 0          # Serac (Tyson, Dec 20): no slippage, they apply costs on their side
COMMISSION_RT = 0.00        # Serac (Tyson, Dec 20): no commission, they apply costs on their side
TRADE_THROUGH_TICKS = 0     # targets fill on touch


def market_fill(m: Market, i: int, side: int) -> float:
    i = min(i, len(m.s_open) - 1)
    return m.s_open[i] + side * SLIPPAGE_TICKS * TICK


def walk(m: Market, i0: int, i1: int, side: int, stop: float | None, target: float | None):
    """Scan 1s bars [i0, i1) for the first stop/target hit. Returns (index, fill_price, reason) or None."""
    if i1 <= i0 or (stop is None and target is None):
        return None
    lo, hi, op = m.s_low[i0:i1], m.s_high[i0:i1], m.s_open[i0:i1]
    n = i1 - i0
    if side > 0:
        ks = np.argmax(lo <= stop) if stop is not None and (lo <= stop).any() else n
        kt = np.argmax(hi >= target + TRADE_THROUGH_TICKS * TICK) if target is not None and (hi >= target + TRADE_THROUGH_TICKS * TICK).any() else n
    else:
        ks = np.argmax(hi >= stop) if stop is not None and (hi >= stop).any() else n
        kt = np.argmax(lo <= target - TRADE_THROUGH_TICKS * TICK) if target is not None and (lo <= target - TRADE_THROUGH_TICKS * TICK).any() else n
    if ks == n and kt == n:
        return None
    if ks <= kt:
        px = min(stop, op[ks]) if side > 0 else max(stop, op[ks])
        return i0 + ks, px - side * SLIPPAGE_TICKS * TICK, "stop"
    return i0 + kt, target, "target"
