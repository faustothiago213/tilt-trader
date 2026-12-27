"""Monte-Carlo calibration: run the emotional agent over many seeds / intensity levels (in-sample only)."""
import os, sys, json, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from trader.config import AgentConfig, BiasConfig
from trader.data import load_market
from trader.engine import Simulation
from trader.metrics import summarize

M = None
def init(start, end):
    global M
    M = load_market(start=start, end=end)

def job(args):
    k, seed, without = args
    b = BiasConfig().scaled(k)
    if without: b = b.without(without)
    s = Simulation(M, AgentConfig(bias=b, seed=seed), record=False).run()
    r = summarize(s)
    return k, seed, without, r["net_pnl"], r["max_drawdown"], r["avg_per_contract"], r["trades"], r.get("bias_damage", {}), r["profit_factor"], r["pct_trades_one_contract"]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--start"); ap.add_argument("--end", default="2026-04-27")
    ap.add_argument("--ks", default="0.4,0.6,0.8,1.0"); ap.add_argument("--seeds", type=int, default=12)
    a = ap.parse_args()
    ks = [float(x) for x in a.ks.split(",")]
    jobs = [(k, s, None) for k in ks for s in range(a.seeds)]
    with ProcessPoolExecutor(4, initializer=init, initargs=(a.start, a.end)) as ex:
        res = list(ex.map(job, jobs))
    for k in ks:
        r = [x for x in res if x[0] == k]
        pnl = np.array([x[3] for x in r]); dd = np.array([x[4] for x in r]); at = np.array([x[5] for x in r])
        print(f"k={k:.2f} pnl mean={pnl.mean():8.0f} med={np.median(pnl):8.0f} [{pnl.min():8.0f},{pnl.max():8.0f}]  DD mean={dd.mean():7.0f} max={dd.max():7.0f}  per_contract med={np.median(at):6.1f} p10={np.percentile(at,10):6.1f} p90={np.percentile(at,90):6.1f} PF={np.median([x[8] for x in r]):.2f} 1lot%={np.median([x[9] for x in r]):.0f} trades={np.mean([x[6] for x in r]):.0f}")
        dmg = {}
        for x in r:
            for b, v in x[7].items(): dmg[b] = dmg.get(b, 0) + v / len(r)
        print("      dmg:", {b: round(v) for b, v in sorted(dmg.items(), key=lambda kv: kv[1])})
