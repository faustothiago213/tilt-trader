exec(open("scripts/research_base2.py").read().split("g = lambda")[0])
g = lambda k, i: A[k][i]
def orb(cap, last_bar=30, tf=True, be=False):
    def f(i):
        if not (6 <= g("bar_of_day",i) <= last_bar): return None
        rng = g("or_high",i)-g("or_low",i); stop = min(rng, cap*g("datr",i))
        if g("close",i) > g("or_high",i) and g("open",i) <= g("or_high",i) and (not tf or g("daily_trend",i) >= 0): return (1, stop, None)
        if g("close",i) < g("or_low",i) and g("open",i) >= g("or_low",i) and (not tf or g("daily_trend",i) <= 0): return (-1, stop, None)
    return f
for cap in [0.15, 0.2, 0.25, 0.3, 0.4, 0.6, 1.0]:
    run(orb(cap), f"ORB cap={cap}")
for lb in [12, 18, 42, 60]:
    run(orb(0.3, lb), f"ORB cap=0.3 last_bar={lb}")
t = run(orb(0.3), "ORB base")
t["yr"] = pd.to_datetime(t.d).dt.year
print(t.groupby("yr").pnl.agg(["count","sum","mean"]))
