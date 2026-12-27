import sys; sys.path.insert(0, "src")
import numpy as np, pandas as pd
from trader.data import load_market, POINT_VALUE
from trader.execution import walk, market_fill, COMMISSION_RT
FWD = "2026-04-27"
m = load_market(end=FWD)
b = m.bars.reset_index()
A = {c: b[c].values for c in ["open","high","low","close","atr","vwap","ema_fast","ema_slow","or_high","or_low","bar_of_day","daily_trend","rth_open","datr","prev_close","day_high","day_low","ret_12"]}
td = b.tdate.values; rth = b.rth.values; N = len(b)

def run(sig, name, max_per_day=1, exit_bar=77, start_bar=0, end_bar=70):
    trades = []; i = 0; last=None; nd=0
    while i < N-1:
        bod = A["bar_of_day"][i]
        if not rth[i] or np.isnan(A["vwap"][i]) or np.isnan(A["datr"][i]) or bod < start_bar or bod > end_bar: i += 1; continue
        if td[i] != last: last, nd = td[i], 0
        s = sig(i) if nd < max_per_day else None
        if not s: i += 1; continue
        side, stop_d, tgt_d = s
        e = market_fill(m, m.bar_i0[i], side)
        stop = e - side*stop_d if stop_d else None; tgt = e + side*tgt_d if tgt_d else None
        j = i
        while True:
            hit = walk(m, m.bar_i0[j], m.bar_i1[j], side, stop, tgt)
            if hit: px = hit[1]; break
            j += 1
            if j >= N or td[j] != td[i] or A["bar_of_day"][j] >= exit_bar:
                px = market_fill(m, m.bar_i0[j-1], -side); break
        trades.append((td[i], side, side*(px-e)*POINT_VALUE - COMMISSION_RT)); nd += 1; i = j+1
    t = pd.DataFrame(trades, columns=["d","side","pnl"]); eq=t.pnl.cumsum(); dd=(eq-eq.cummax()).min()
    t["y"] = pd.to_datetime(t.d).dt.to_period("Q")
    q = t.groupby("y").pnl.sum()
    print(f"{name:40s} n={len(t):4d} pnl={t.pnl.sum():8.0f} avg={t.pnl.mean():6.1f} win={(t.pnl>0).mean():.2f} DD={dd:7.0f} +Q={int((q>0).sum())}/{len(q)} L={t[t.side>0].pnl.sum():7.0f} S={t[t.side<0].pnl.sum():7.0f}")
    return t

g = lambda k, i: A[k][i]
# 1. ORB variants: stop at opposite side of range (capped), target k * range
def orb_f(tf=True, k=1.0, cap=0.5):
    def f(i):
        if not (6 <= g("bar_of_day",i) <= 30): return None
        rng = g("or_high",i)-g("or_low",i); stop = min(rng, cap*g("datr",i))
        if g("close",i) > g("or_high",i) and g("open",i) <= g("or_high",i) and (not tf or g("daily_trend",i) >= 0): return (1, stop, k*stop)
        if g("close",i) < g("or_low",i) and g("open",i) >= g("or_low",i) and (not tf or g("daily_trend",i) <= 0): return (-1, stop, k*stop)
    return f
for tf in [True, False]:
    for k in [1.0, 2.0, None]:
        for cap in [0.3, 0.5]:
            f0 = orb_f(tf, k or 0, cap)
            f = (lambda f0: (lambda i: (lambda s: (s[0], s[1], None) if s else None)(f0(i))))(f0) if k is None else f0
            run(f, f"ORB tf={tf} k={k} cap={cap}")
# 2. Mean reversion to VWAP after stretch
def mr(z, tf, stop_k):
    def f(i):
        d = (g("close",i)-g("vwap",i))/g("datr",i)
        if d < -z and (not tf or g("daily_trend",i) > 0): return (1, stop_k*g("datr",i), g("vwap",i)-g("close",i))
        if d > z and (not tf or g("daily_trend",i) < 0): return (-1, stop_k*g("datr",i), g("close",i)-g("vwap",i))
    return f
for z in [0.3, 0.5]:
    for tf in [True, False]:
        for sk in [0.3, 0.6]:
            run(mr(z, tf, sk), f"MR z={z} tf={tf} stop={sk}", start_bar=3)
# 3. Intraday momentum: at bar 66 (15:00) trade direction of day if |move| large; exit at close
def mom(th):
    def f(i):
        if g("bar_of_day",i) != 65: return None
        mv = (g("close",i)-g("rth_open",i))/g("datr",i)
        if mv > th: return (1, 0.4*g("datr",i), None)
        if mv < -th: return (-1, 0.4*g("datr",i), None)
    return f
for th in [0.0, 0.25, 0.5]:
    run(mom(th), f"MOM 15:00 th={th}", start_bar=60)
