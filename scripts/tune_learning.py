"""Tune the learning agent on the backtest window only (2024-12-26 .. 2026-06-25). The forward window is never loaded.

Each seed is one beginner who starts with no experience on 2024-12-26 and learns as it trades through the whole
backtest (one continuous account). Results are also split into the backtest's two halves at 2025-09-26: a setting is
kept only if it moves both halves the same way. Tuning seeds start at 1000, apart from the 40 evaluation seeds (0-39).

    python scripts/tune_learning.py '{"name": "base"}' '{"name": "D1.5", "learn": {"discipline": 1.5}}'
    python scripts/tune_learning.py --file candidates.json --seeds 16 --out reports/tune_learning_log.csv

A candidate is {"name": ..., "learn": {LearnConfig overrides}, "plan": {PlanConfig overrides}}.
"""
import os, sys, json, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import numpy as np, pandas as pd
from trader.config import AgentConfig, PlanConfig, LearnConfig, BACKTEST_START, FORWARD_START
from trader.data import load_market
from trader.engine import Simulation
from trader.metrics import summarize

MID = "2025-09-26"
SEED0 = 1000
_M = None


def _init():
    global _M
    assert BACKTEST_START < FORWARD_START
    _M = load_market(start=BACKTEST_START, end=FORWARD_START)    # the forward window stays sealed


def make_cfg(c, seed):
    plan = PlanConfig(**{**asdict(PlanConfig()), **c.get("plan", {})})
    learn = LearnConfig(**{**asdict(LearnConfig()), **c.get("learn", {})})
    return AgentConfig(plan=plan, learn=learn, seed=seed)


def _job(args):
    ci, c, seed = args
    sim = Simulation(_M, make_cfg(c, seed), record=False).run()
    r = summarize(sim)
    t = pd.DataFrame(sim.broker.trades)
    t["d"] = t.entry_time.str[:10]
    out = {k: float(r.get(k) or 0.0) for k in ("net_pnl", "avg_per_contract", "profit_factor", "win_rate", "trades",
                                                "contracts_traded", "pct_trades_one_contract", "largest_loss_per_contract",
                                                "max_drawdown", "contracts_per_day")}
    for h, sel in (("H1", t.d < MID), ("H2", t.d >= MID)):
        out[f"{h}_pc"] = float(t.net[sel].sum() / t.qty[sel].sum())
    for o in ("plan", "revenge"):
        sel = t.origin == o
        out[f"{o}_pc"] = float(t.net[sel].sum() / max(1, t.qty[sel].sum()))
    out["revenge%"] = 100 * float((t.origin == "revenge").mean())
    out["entry2%"] = 100 * float(t.size_tags.map(lambda d: sum(v for k, v in d.items() if k != "loss_aversion") > 0).mean())
    for why in ("cut_winner", "panic", "stop", "target"):
        out[f"{why}%"] = 100 * float((t.reason == why).mean())
    pain = -t.loc[t.reason == "panic", "r"]
    out["pain_med"] = float(pain.median()) if len(pain) else np.nan
    L = sim.learn
    for key in ("drag0", "drag1", "cut", "add", "size", "rev_same0", "rev_flip0", "rev_same1", "rev_flip1", "push", "extra", "overnight"):
        out[f"g_{key}"] = L.nh[key] / max(1, L.n[key])
    return ci, seed, out


def evaluate(cands, seeds=16, workers=4, seed0=SEED0):
    assert seed0 >= 1000, "seeds 0-39 are kept for evaluation"
    jobs = [(ci, c, seed0 + s) for ci, c in enumerate(cands) for s in range(seeds)]
    with ProcessPoolExecutor(workers, initializer=_init) as ex:
        res = list(ex.map(_job, jobs, chunksize=2))
    rows = []
    for ci, c in enumerate(cands):
        rr = pd.DataFrame([o for i, s, o in res if i == ci])
        row = {"name": c.get("name", str(ci))}
        row["pc"] = rr.avg_per_contract.mean()
        row["pc_se"] = rr.avg_per_contract.std(ddof=1) / np.sqrt(len(rr))
        row["H1"] = rr.H1_pc.mean()
        row["H2"] = rr.H2_pc.mean()
        for k in ("plan_pc", "revenge_pc", "profit_factor", "win_rate", "pct_trades_one_contract", "largest_loss_per_contract", "revenge%", "entry2%",
                  "cut_winner%", "panic%", "stop%", "target%", "pain_med", "contracts_per_day", "trades"):
            row[k] = rr[k].mean()
        for k in [c for c in rr.columns if c.startswith("g_")]:
            row[k] = 100 * rr[k].mean()
        rows.append(row)
    return pd.DataFrame(rows)


SHOW = ["name", "pc", "pc_se", "H1", "H2", "plan_pc", "revenge_pc", "profit_factor", "win_rate", "pct_trades_one_contract", "entry2%", "revenge%",
        "cut_winner%", "panic%", "stop%", "pain_med", "largest_loss_per_contract", "g_drag0", "g_drag1", "g_cut", "g_add",
        "g_size", "g_rev_same0", "g_rev_flip0", "g_rev_same1", "g_rev_flip1", "g_push", "g_extra", "g_overnight"]


def show(df):
    d = df[SHOW].copy()
    d.columns = [c.replace("profit_factor", "pf").replace("win_rate", "win").replace("pct_trades_one_contract", "1lot%")
                 .replace("largest_loss_per_contract", "worst").replace("cut_winner%", "cut%") for c in d.columns]
    with pd.option_context("display.width", 300, "display.max_columns", 40):
        print(d.round(2).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cands", nargs="*")
    ap.add_argument("--file")
    ap.add_argument("--seeds", type=int, default=16)
    ap.add_argument("--seed0", type=int, default=SEED0)
    ap.add_argument("--out")
    a = ap.parse_args()
    cands = [json.loads(x) for x in a.cands] + (json.load(open(a.file)) if a.file else [])
    df = evaluate(cands, a.seeds, seed0=a.seed0)
    show(df)
    if a.out:
        df.to_csv(a.out, index=False, mode="a", header=not os.path.exists(a.out))
