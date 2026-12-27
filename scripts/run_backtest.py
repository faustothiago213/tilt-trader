"""Run the emotional trader and its disciplined twin over a date range.

    python scripts/run_backtest.py --start 2023-10-27 --end 2026-04-27 --tag backtest
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from trader.config import AgentConfig, BiasConfig
from trader.data import load_market
from trader.engine import Simulation
from trader.metrics import summarize

def run(m, bias, name, seed=7, record=False):
    cfg = AgentConfig(bias=bias, seed=seed, name=name)
    return Simulation(m, cfg, record=record).run()

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start"); ap.add_argument("--end"); ap.add_argument("--tag", default="run")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    m = load_market(start=a.start, end=a.end)
    t = time.time()
    for name, bias in [("disciplined_twin", BiasConfig.disciplined()), ("emotional", BiasConfig())]:
        s = summarize(run(m, bias, name, a.seed, record=True))
        print(json.dumps({k: v for k, v in s.items()}, default=str, indent=None)[:1500], "\n")
    print("elapsed", round(time.time() - t, 1))
