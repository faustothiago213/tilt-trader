"""Full pipeline: backtest + 6-month forward test, disciplined twin, Monte-Carlo seeds, per-bias ablation.

Outputs:
  reports/results.json                      all metrics
  reports/trades_<period>_<agent>.csv       every trade
  dashboard/data/<period>.js                replay data for the dashboard (bars, events, twin, damage)
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from trader.config import AgentConfig, BiasConfig, BIASES, BIAS_LABELS, FORWARD_START, BACKTEST_START
from trader.data import load_market
from trader.engine import Simulation
from trader.metrics import summarize

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PERIODS = {"backtest": (BACKTEST_START, FORWARD_START), "forward": (FORWARD_START, None)}
N_SEEDS = 40
SEED = json.load(open(os.path.join(ROOT, "reports", "calibration.json")))["seed"]

_M = {}
def _init():
    for k, (a, b) in PERIODS.items():
        _M[k] = load_market(start=a, end=b)

MC_KEYS = ("net_pnl", "avg_per_contract", "profit_factor", "win_rate", "max_drawdown", "trades", "contracts_traded",
           "contracts_per_day", "contracts_per_traded_day", "pct_trades_one_contract", "avg_win_per_contract",
           "avg_loss_per_contract", "largest_loss_per_contract", "daily_pnl_mean", "daily_pnl_std")

def _job(args):
    period, seed, without = args
    bias = BiasConfig() if without is None else (BiasConfig.disciplined() if without == "ALL" else BiasConfig().without(without))
    sim = Simulation(_M[period], AgentConfig(bias=bias, seed=seed), record=False).run()
    r = summarize(sim)
    eq = {d["date"]: d["equity"] for d in sim.days} if without is None else None
    return period, seed, without, {k: float(r.get(k) or 0.0) for k in MC_KEYS}, eq

def dist(vals):
    v = np.array(vals, float)
    return dict(mean=round(float(v.mean()), 2), median=round(float(np.median(v)), 2), p10=round(float(np.percentile(v, 10)), 2),
                p90=round(float(np.percentile(v, 90)), 2), min=round(float(v.min()), 2), max=round(float(v.max()), 2))

def j(o):
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    return str(o)

if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "dashboard", "data"), exist_ok=True)
    _init()
    results = dict(official_seed=SEED, forward_start=FORWARD_START, periods={})
    for period in PERIODS:
        m = _M[period]
        emo = Simulation(m, AgentConfig(bias=BiasConfig(), seed=SEED, name="emotional"), record=True).run()
        twin = Simulation(m, AgentConfig(bias=BiasConfig.disciplined(), seed=SEED, name="disciplined_twin"), record=True).run()
        se, st = summarize(emo), summarize(twin)
        results["periods"][period] = dict(start=str(m.bars.tdate.iloc[0]), end=str(m.bars.tdate.iloc[-1]), emotional=se, twin=st)
        for name, sim in (("emotional", emo), ("twin", twin)):
            pd.DataFrame(sim.broker.trades).drop(columns=["damage_snapshot"], errors="ignore").to_csv(
                os.path.join(ROOT, "reports", f"trades_{period}_{name}.csv"), index=False)
        # equity curve (every 5-minute mark, emotional vs twin) and daily P/L with contracts traded
        tq = pd.DataFrame(emo.broker.trades)
        eq = pd.DataFrame([{"time_et": b["t"], "equity": b["eq"], "unrealized": b["upnl"], "position": b["pos"]} for b in emo.bars_out])
        eq = eq.join(pd.Series({b["t"]: b["eq"] for b in twin.bars_out}, name="twin_equity"), on="time_et")
        eq.to_csv(os.path.join(ROOT, "reports", f"equity_curve_{period}.csv"), index=False)
        dd = pd.DataFrame(emo.days)[["date", "pnl", "equity", "trades"]]
        if not tq.empty:
            per_day = tq.assign(date=tq.entry_time.str[:10]).groupby("date").qty.sum()
            dd["contracts"] = dd.date.map(per_day).fillna(0).astype(int)
        dd.rename(columns={"pnl": "net_pnl"}).to_csv(os.path.join(ROOT, "reports", f"daily_pnl_{period}.csv"), index=False)
        twin_eq = {b["t"]: b["eq"] for b in twin.bars_out}
        bars = emo.bars_out
        for b in bars:
            b["teq"] = twin_eq.get(b["t"])
        payload = dict(period=period, seed=SEED, start_equity=emo.cfg.risk.start_equity, bias_labels=BIAS_LABELS,
                       summary=se, twin_summary=st, bars=bars, events=emo.events, days=emo.days,
                       twin_trades=[{k: t[k] for k in ("entry_time", "exit_time", "side", "net")} for t in twin.broker.trades])
        blob = json.dumps(payload, default=j, separators=(",", ":"))
        with open(os.path.join(ROOT, "dashboard", "data", f"{period}.json"), "w") as f:
            f.write(blob)
        with open(os.path.join(ROOT, "dashboard", "data", f"{period}.js"), "w") as f:   # for file:// use
            f.write(f"window.REPLAY = window.REPLAY || {{}}; window.REPLAY[{json.dumps(period)}] = {blob};\n")
        keys = ("net_pnl", "avg_per_contract", "profit_factor", "win_rate", "max_drawdown", "trades", "contracts_traded",
                "pct_trades_one_contract", "contracts_per_day", "avg_loss_per_contract", "largest_loss_per_contract")
        print(period, "emotional", {k: se[k] for k in keys}, "| twin", {k: st[k] for k in keys}, flush=True)
    # Monte Carlo + ablation (each bias removed in turn), N_SEEDS each
    ACTIVE = BiasConfig().active()
    jobs = [(p, s, w) for p in PERIODS for w in [None, "ALL"] + ACTIVE for s in range(N_SEEDS)]
    with ProcessPoolExecutor(4, initializer=_init) as ex:
        res = list(ex.map(_job, jobs, chunksize=8))
    for p in PERIODS:
        full = sorted([r for r in res if r[0] == p and r[2] is None], key=lambda r: r[1])
        base = np.mean([r[3]["net_pnl"] for r in full])
        mc = {k: dist([r[3][k] for r in full]) for k in MC_KEYS}
        pc = np.array([r[3]["avg_per_contract"] for r in full])
        mc.update(n_runs=len(full), pct_profitable=round(100 * np.mean([r[3]["net_pnl"] > 0 for r in full]), 1),
                  pct_runs_100_or_more_per_contract=round(100 * np.mean(pc <= -100), 1),
                  pooled_per_contract=round(sum(r[3]["net_pnl"] for r in full) / sum(r[3]["contracts_traded"] for r in full), 2),
                  official_seed_rank=int(1 + np.sum(pc < results["periods"][p]["emotional"]["avg_per_contract"])))
        pd.DataFrame([dict(seed=r[1], **r[3]) for r in full]).to_csv(os.path.join(ROOT, "reports", f"monte_carlo_{p}.csv"), index=False)
        pd.DataFrame({r[1]: pd.Series(r[4]) for r in full}).sort_index().to_csv(os.path.join(ROOT, "reports", f"monte_carlo_equity_{p}.csv"),
                                                                              index_label="date")
        abl = {}
        for w in ["ALL"] + ACTIVE:
            rr = [r for r in res if r[0] == p and r[2] == w]
            abl[w] = dict(label=BIAS_LABELS.get(w, "All biases removed (= disciplined twin)"),
                          mean_pnl_without=round(float(np.mean([r[3]["net_pnl"] for r in rr])), 2),
                          mean_dd_without=round(float(np.mean([r[3]["max_drawdown"] for r in rr])), 2),
                          mean_per_contract_without=round(float(np.mean([r[3]["avg_per_contract"] for r in rr])), 2),
                          cost=round(float(np.mean([r[3]["net_pnl"] for r in rr]) - base), 2))
        results["periods"][p]["monte_carlo"] = mc
        results["periods"][p]["ablation"] = abl
        print(p, "MC per contract", mc["avg_per_contract"], "| official run rank", mc["official_seed_rank"], "of", len(full),
              "| ablation cost:", {k: v["cost"] for k, v in abl.items()})
    json.dump(results, open(os.path.join(ROOT, "reports", "results.json"), "w"), indent=1, default=j)
