"""Re-tune the agent on the backtest window only (2024-12-26 .. 2026-06-25).

The forward window (2026-06-26 onwards) is never loaded here. The backtest is split into two halves, and a change
is kept only when it moves both halves the same way. Tuning uses seeds 1000+, separate from the 40 evaluation
seeds (0-39) that calibrate.py and run_all.py use.

    python scripts/retune.py '{"name": "base"}' '{"name": "stop .20", "plan": {"stop_datr": 0.20}}'
    python scripts/retune.py --file candidates.json --seeds 16
    python scripts/retune.py --file candidates.json --seeds 40 --seed0 1300 --full

--full also runs each seed over the whole backtest as one continuous account (the way calibrate.py and run_all.py
score it), so the level of the loss can be read off directly. The keep-or-drop rule still uses the two halves.

A candidate is {"name": ..., "plan": {PlanConfig overrides}, "bias": {BiasConfig overrides}}.
"""
import os, sys, json, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import numpy as np, pandas as pd
from trader.config import AgentConfig, PlanConfig, BiasConfig, BACKTEST_START, FORWARD_START
from trader.data import load_market
from trader.engine import Simulation
from trader.metrics import summarize

MID = "2025-09-26"                      # splits the 18-month backtest into two 9-month halves
HALVES = {"H1": (BACKTEST_START, MID), "H2": (MID, FORWARD_START)}
FULL = {"FULL": (BACKTEST_START, FORWARD_START)}  # the whole backtest as one account (still never the forward window)
SEED0 = 1000
_M = {}


def _init(full=False):
    for h, (a, b) in {**HALVES, **(FULL if full else {})}.items():
        assert a >= BACKTEST_START and b <= FORWARD_START, "the forward window stays sealed"
        _M[h] = load_market(start=a, end=b)


def make_cfg(c, seed=7):
    plan = PlanConfig(**{**asdict(PlanConfig()), **c.get("plan", {})})
    bias = BiasConfig(**{**asdict(BiasConfig()), **c.get("bias", {})})
    return AgentConfig(plan=plan, bias=bias, seed=seed)


def _job(args):
    ci, c, h, seed = args
    sim = Simulation(_M[h], make_cfg(c, seed), record=False).run()
    r = summarize(sim)
    t = pd.DataFrame(sim.broker.trades)
    pain = -t.loc[t.reason == "panic", "r"] if len(t) else pd.Series(dtype=float)
    keep = ("net_pnl", "avg_per_contract", "profit_factor", "win_rate", "trades", "contracts_traded", "pct_trades_one_contract",
            "max_contracts_held", "contracts_per_day", "avg_win_per_contract", "avg_loss_per_contract", "sessions")
    out = {k: float(r.get(k) or 0.0) for k in keep}
    out["pain_med"] = float(pain.median()) if len(pain) else np.nan
    out["pain_lo"] = float(pain.min()) if len(pain) else np.nan
    out["pain_hi"] = float(pain.max()) if len(pain) else np.nan
    out["exits"] = r.get("exit_reasons", {})
    return ci, h, seed, out


def evaluate(cands, seeds=16, workers=4, seed0=SEED0, full=False):
    assert seed0 >= 1000, "seeds 0-39 are kept for evaluation"
    wins = list(HALVES) + (list(FULL) if full else [])
    jobs = [(ci, c, h, seed0 + s) for ci, c in enumerate(cands) for h in wins for s in range(seeds)]
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(full,)) as ex:
        res = list(ex.map(_job, jobs, chunksize=2))
    rows = []
    for ci, c in enumerate(cands):
        row = {"name": c.get("name", str(ci))}
        tot_net = tot_q = 0.0
        for h in HALVES:
            rr = [o for (i, hh, s, o) in res if i == ci and hh == h]
            pc = np.array([o["avg_per_contract"] for o in rr])
            row[f"{h}_pc"] = pc.mean()
            row[f"{h}_pc_se"] = pc.std(ddof=1) / np.sqrt(len(pc))
            row[f"{h}_pf"] = np.mean([o["profit_factor"] for o in rr])
            tot_net += sum(o["net_pnl"] for o in rr); tot_q += sum(o["contracts_traded"] for o in rr)
        if full:
            rr = [o for (i, hh, s, o) in res if i == ci and hh == "FULL"]
            pc = np.array([o["avg_per_contract"] for o in rr])
            row["FULL_pc"] = pc.mean()
            row["FULL_pc_se"] = pc.std(ddof=1) / np.sqrt(len(pc))
            row["FULL_1lot%"] = np.mean([o["pct_trades_one_contract"] for o in rr])
        allr = [o for (i, hh, s, o) in res if i == ci and hh in HALVES]
        row["pooled_pc"] = tot_net / tot_q
        row["mean_pc"] = np.mean([o["avg_per_contract"] for o in allr])
        row["pf"] = np.mean([o["profit_factor"] for o in allr])
        row["win%"] = 100 * np.mean([o["win_rate"] for o in allr])
        row["1lot%"] = np.mean([o["pct_trades_one_contract"] for o in allr])
        row["maxq"] = max(o["max_contracts_held"] for o in allr)
        row["c/day"] = np.mean([o["contracts_per_day"] for o in allr])
        row["win$"] = np.mean([o["avg_win_per_contract"] for o in allr])
        row["loss$"] = np.mean([o["avg_loss_per_contract"] for o in allr])
        row["pain"] = f"{np.nanmin([o['pain_lo'] for o in allr]):.1f}-{np.nanmax([o['pain_hi'] for o in allr]):.1f} ({np.nanmedian([o['pain_med'] for o in allr]):.1f})"
        ex_tot = {}
        for o in allr:
            for k, v in o["exits"].items():
                ex_tot[k] = ex_tot.get(k, 0) + v
        n = sum(ex_tot.values())
        row["exits%"] = " ".join(f"{k[:5]}{100 * v / n:.0f}" for k, v in sorted(ex_tot.items(), key=lambda kv: -kv[1]))
        rows.append(row)
    return pd.DataFrame(rows)


def show(df):
    cols = ["name", "H1_pc", "H1_pc_se", "H2_pc", "H2_pc_se", "mean_pc", "pooled_pc"] + [c for c in ("FULL_pc", "FULL_pc_se") if c in df] \
        + ["pf", "win%", "1lot%", "maxq", "c/day", "win$", "loss$", "pain", "exits%"]
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 60):
        print(df[cols].round(1).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cands", nargs="*")
    ap.add_argument("--file")
    ap.add_argument("--seeds", type=int, default=16)
    ap.add_argument("--seed0", type=int, default=SEED0)
    ap.add_argument("--out")
    ap.add_argument("--full", action="store_true", help="also score the whole backtest as one account")
    a = ap.parse_args()
    cands = [json.loads(x) for x in a.cands]
    if a.file:
        cands += json.load(open(a.file))
    df = evaluate(cands, a.seeds, seed0=a.seed0, full=a.full)
    show(df)
    if a.out:
        df.to_csv(a.out, index=False)
