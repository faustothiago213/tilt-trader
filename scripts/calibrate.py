"""Pick the official seed for the character using ONLY in-sample data.

Rule (fixed before looking at the forward window): run 40 seeds on the backtest period, each one a beginner who
starts with no experience and learns as it trades, and choose the seed whose (net P&L, max drawdown) is closest to
the median of both, measured in standard deviations. This picks the most *typical* path, not the luckiest one.
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from trader.config import AgentConfig, BiasConfig, FORWARD_START, BACKTEST_START
from trader.data import load_market
from trader.engine import Simulation
from trader.metrics import summarize

M = None
def init():
    global M
    M = load_market(start=BACKTEST_START, end=FORWARD_START)

def job(seed):
    r = summarize(Simulation(M, AgentConfig(bias=BiasConfig(), seed=seed), record=False).run())
    return seed, r["net_pnl"], r["max_drawdown"], r["avg_per_contract"]

if __name__ == "__main__":
    with ProcessPoolExecutor(4, initializer=init) as ex:
        res = list(ex.map(job, range(40)))
    pnl = np.array([r[1] for r in res]); dd = np.array([r[2] for r in res])
    z = ((pnl - np.median(pnl)) / pnl.std()) ** 2 + ((dd - np.median(dd)) / dd.std()) ** 2
    best = res[int(np.argmin(z))]
    out = dict(rule=__doc__.strip(), seed=best[0], in_sample_pnl=best[1], in_sample_max_dd=best[2], in_sample_per_contract=best[3],
               median_pnl=float(np.median(pnl)), median_dd=float(np.median(dd)),
               mean_per_contract=round(float(np.mean([r[3] for r in res])), 2),
               all=[dict(seed=s, pnl=p, max_dd=d, per_contract=c) for s, p, d, c in res])
    os.makedirs("reports", exist_ok=True)
    json.dump(out, open("reports/calibration.json", "w"), indent=1)
    print("official seed:", best, "median pnl/dd:", np.median(pnl), np.median(dd), "| mean per contract", out["mean_per_contract"])
