"""Quick in-sample research of candidate 'plan' strategies (no psychology). Forward window excluded."""
import sys; sys.path.insert(0, "src")
import numpy as np, pandas as pd
from trader.data import load_market, POINT_VALUE
from trader.execution import walk, market_fill, COMMISSION_RT

FWD = "2026-04-27"
m = load_market(end=FWD)
b = m.bars.reset_index()
rth = b.rth.values

def run(signal_fn, stop_atr, rr, name, max_per_day=2, exit_bar=76):
    trades, i, last_day, n_day = [], 0, None, 0
    N = len(b)
    while i < N - 1:
        r = b.iloc[i]
        if not rth[i] or r.bar_of_day >= exit_bar - 6 or np.isnan(r.vwap) or np.isnan(r.sma20):
            i += 1; continue
        if r.tdate != last_day: last_day, n_day = r.tdate, 0
        side = signal_fn(r) if n_day < max_per_day else 0
        if side == 0: i += 1; continue
        entry = market_fill(m, m.bar_i0[i], side)
        risk = max(stop_atr * r.atr, 2.0)
        stop, tgt = entry - side * risk, entry + side * rr * risk
        # walk bar by bar until exit or EOD
        j = i
        while True:
            hit = walk(m, m.bar_i0[j], m.bar_i1[j], side, stop, tgt)
            if hit: px = hit[1]; break
            j += 1
            if j >= N or b.tdate[j] != r.tdate or b.bar_of_day[j] >= exit_bar:
                px = market_fill(m, m.bar_i0[j - 1], -side); break
        pnl = side * (px - entry) * POINT_VALUE - COMMISSION_RT
        trades.append((r.tdate, side, pnl)); n_day += 1
        i = j + 1
    t = pd.DataFrame(trades, columns=["d", "side", "pnl"])
    eq = t.pnl.cumsum(); dd = (eq - eq.cummax()).min()
    print(f"{name:34s} n={len(t):4d} pnl={t.pnl.sum():9.0f} avg={t.pnl.mean():7.1f} win={(t.pnl>0).mean():.2f} maxDD={dd:8.0f} long={t[t.side>0].pnl.sum():8.0f} short={t[t.side<0].pnl.sum():8.0f}")
    return t

def pullback(r):   # trend pullback to VWAP / fast EMA, with trend
    if r.daily_trend > 0 and r.close > r.vwap and r.ema_fast > r.ema_slow and r.low <= r.ema_fast and r.close > r.open: return 1
    if r.daily_trend < 0 and r.close < r.vwap and r.ema_fast < r.ema_slow and r.high >= r.ema_fast and r.close < r.open: return -1
    return 0
def pullback_long(r):
    return 1 if pullback(r) == 1 else 0
def orb(r):
    if 6 <= r.bar_of_day <= 24:
        if r.close > r.or_high and r.daily_trend >= 0: return 1
        if r.close < r.or_low and r.daily_trend <= 0: return -1
    return 0
def vwap_reclaim_long(r):  # dip-buy: in uptrend, price dipped below VWAP and reclaims it
    return 1 if r.daily_trend > 0 and r.open < r.vwap < r.close and r.bar_of_day >= 3 else 0

for fn, nm in [(pullback, "pullback both"), (pullback_long, "pullback long"), (orb, "ORB trend"), (vwap_reclaim_long, "VWAP reclaim long")]:
    for sa, rr in [(1.5, 1.5), (2.0, 2.0), (3.0, 1.5)]:
        run(fn, sa, rr, f"{nm} s{sa} rr{rr}")
