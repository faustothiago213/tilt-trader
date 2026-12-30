"""Full pipeline: backtest + 6-month forward test, disciplined twin, 40 Monte-Carlo runs, per-habit ablation.

Each run is one beginner. It starts the backtest with no experience and learns its habits as it trades. The forward
test continues the same beginner: it keeps what it learned and keeps learning from its own trades, with every
setting frozen. A second forward run per seed also freezes the learning itself at the end of the backtest, as a check.

Outputs:
  reports/results.json                      all metrics
  reports/trades_<period>_<agent>.csv       every trade
  reports/learning_curves.csv               chance of each habit, day by day (40-run average, spread, official run)
  reports/learned_states.json               what each of the 40 beginners had learned at the end of each period
  dashboard/data/<period>.js                replay data for the dashboard (bars, events, twin, damage, learning)
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import numpy as np, pandas as pd
from trader.config import AgentConfig, BiasConfig, LearnConfig, BIASES, BIAS_LABELS, FORWARD_START, BACKTEST_START
from trader.data import load_market
from trader.engine import Simulation
from trader.learner import HABITS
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


def bias_for(without):
    return BiasConfig() if without is None else (BiasConfig.disciplined() if without == "ALL" else BiasConfig().without(without))


def frozen_cfg(bias, seed):
    return AgentConfig(bias=bias, seed=seed, learn=replace(LearnConfig(), frozen=True))


def _job(args):
    """One beginner (seed), with one habit switched off (or none): backtest from scratch, then the forward test."""
    seed, without = args
    bias = bias_for(without)
    bt = Simulation(_M["backtest"], AgentConfig(bias=bias, seed=seed), record=False).run()
    state = bt.learn.state()
    fw = Simulation(_M["forward"], AgentConfig(bias=bias, seed=seed), record=False, learner_state=state).run()
    out = {"backtest": summarize(bt), "forward": summarize(fw)}
    extra = None
    if without is None:
        fz = Simulation(_M["forward"], frozen_cfg(bias, seed), record=False, learner_state=state).run()
        out["forward_frozen"] = summarize(fz)
        extra = dict(eq={p: {d["date"]: d["equity"] for d in s.days} for p, s in (("backtest", bt), ("forward", fw))},
                     learn={p: {d["date"]: d["learn"] for d in s.days} for p, s in (("backtest", bt), ("forward", fw))},
                     states={"backtest_end": state, "forward_end": fw.learn.state()},
                     gave_in={p: s.learn.decisions() for p, s in (("backtest", bt), ("forward", fw))})
    return seed, without, {p: {k: float(r.get(k) or 0.0) for k in MC_KEYS} for p, r in out.items()}, extra


def dist(vals):
    v = np.array(vals, float)
    return dict(mean=round(float(v.mean()), 2), median=round(float(np.median(v)), 2), p10=round(float(np.percentile(v, 10)), 2),
                p90=round(float(np.percentile(v, 90)), 2), min=round(float(v.min()), 2), max=round(float(v.max()), 2))


def j(o):
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    return str(o)


def mc_block(full, period, official_pc):
    mc = {k: dist([r[2][period][k] for r in full]) for k in MC_KEYS}
    pc = np.array([r[2][period]["avg_per_contract"] for r in full])
    mc.update(n_runs=len(full), pct_profitable=round(100 * np.mean([r[2][period]["net_pnl"] > 0 for r in full]), 1),
              pct_runs_100_or_more_per_contract=round(100 * np.mean(pc <= -100), 1),
              pooled_per_contract=round(sum(r[2][period]["net_pnl"] for r in full) / sum(r[2][period]["contracts_traded"] for r in full), 2),
              official_seed_rank=int(1 + np.sum(pc < official_pc)) if official_pc is not None else None)
    return mc


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "dashboard", "data"), exist_ok=True)
    _init()
    results = dict(official_seed=SEED, forward_start=FORWARD_START, periods={},
                   protocol="Each run starts the backtest with no experience and learns as it trades; the forward test "
                            "continues the same run with everything it learned and keeps learning, with every setting frozen. "
                            "'forward_frozen' repeats the forward test with learning switched off at the end of the backtest.")
    official_state = None
    for period in PERIODS:
        m = _M[period]
        emo = Simulation(m, AgentConfig(bias=BiasConfig(), seed=SEED, name="emotional"), record=True,
                         learner_state=official_state)
        learn_start = emo.learn.snapshot()           # what it knew on the first day of this period
        emo.run()
        if period == "backtest":
            official_state = emo.learn.state()
        twin = Simulation(m, AgentConfig(bias=BiasConfig.disciplined(), seed=SEED, name="disciplined_twin"), record=True).run()
        se, st = summarize(emo), summarize(twin)
        se["learned_end"] = emo.learn.snapshot()
        se["learned_values_end"] = emo.learn.state()["H"]
        se["gave_in"] = emo.learn.decisions()       # {habit: [gave in, on offer, lessons, felt right]} in this run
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
                       habit_labels={k: v[0] for k, v in HABITS.items()}, learn_start=learn_start,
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
    # Monte Carlo + ablation (each habit switched off in turn), N_SEEDS each; every job runs backtest then forward
    ACTIVE = BiasConfig().active()
    jobs = [(s, w) for w in [None, "ALL"] + ACTIVE for s in range(N_SEEDS)]
    with ProcessPoolExecutor(4, initializer=_init) as ex:
        res = list(ex.map(_job, jobs, chunksize=4))
    full = sorted([r for r in res if r[1] is None], key=lambda r: r[0])
    for p in PERIODS:
        base = np.mean([r[2][p]["net_pnl"] for r in full])
        mc = mc_block(full, p, results["periods"][p]["emotional"]["avg_per_contract"])
        pd.DataFrame([dict(seed=r[0], **r[2][p]) for r in full]).to_csv(os.path.join(ROOT, "reports", f"monte_carlo_{p}.csv"), index=False)
        pd.DataFrame({r[0]: pd.Series(r[3]["eq"][p]) for r in full}).sort_index().to_csv(
            os.path.join(ROOT, "reports", f"monte_carlo_equity_{p}.csv"), index_label="date")
        abl = {}
        for w in ["ALL"] + ACTIVE:
            rr = [r for r in res if r[1] == w]
            abl[w] = dict(label=BIAS_LABELS.get(w, "All habits removed (= disciplined twin)"),
                          mean_pnl_without=round(float(np.mean([r[2][p]["net_pnl"] for r in rr])), 2),
                          mean_dd_without=round(float(np.mean([r[2][p]["max_drawdown"] for r in rr])), 2),
                          mean_per_contract_without=round(float(np.mean([r[2][p]["avg_per_contract"] for r in rr])), 2),
                          cost=round(float(np.mean([r[2][p]["net_pnl"] for r in rr]) - base), 2))
        results["periods"][p]["monte_carlo"] = mc
        results["periods"][p]["ablation"] = abl
        tot = {k: [sum(r[3]["gave_in"][p][k][i] for r in full) for i in range(4)] for k in HABITS}
        results["periods"][p]["gave_in_40_runs"] = {k: dict(gave_in=v[0], on_offer=v[1], lessons=v[2], felt_right=v[3])
                                                     for k, v in tot.items()}
        print(p, "MC per contract", mc["avg_per_contract"], "| official run rank", mc["official_seed_rank"], "of", len(full),
              "| ablation cost:", {k: v["cost"] for k, v in abl.items()}, flush=True)
    # forward test with learning frozen at the end of the backtest (check)
    results["periods"]["forward"]["monte_carlo_frozen"] = mc_block([(r[0], r[1], {"f": r[2]["forward_frozen"]}) for r in full], "f", None)
    pd.DataFrame([dict(seed=r[0], **r[2]["forward_frozen"]) for r in full]).to_csv(
        os.path.join(ROOT, "reports", "monte_carlo_forward_frozen.csv"), index=False)
    print("forward, learning frozen: MC per contract", results["periods"]["forward"]["monte_carlo_frozen"]["avg_per_contract"], flush=True)
    json.dump(results, open(os.path.join(ROOT, "reports", "results.json"), "w"), indent=1, default=j)
    json.dump({str(r[0]): r[3]["states"] for r in full}, open(os.path.join(ROOT, "reports", "learned_states.json"), "w"), indent=0)
    # learning curves: chance of each habit (calm mood), day by day
    rows = []
    for p in PERIODS:
        off = {d["date"]: d.get("learn", {}) for d in json.load(open(os.path.join(ROOT, "dashboard", "data", f"{p}.json")))["days"]}
        dates = sorted(full[0][3]["learn"][p])
        for k in HABITS:
            mat = np.array([[(r[3]["learn"][p].get(d) or {}).get(k, np.nan) for d in dates] for r in full])
            for di, d in enumerate(dates):
                col = mat[:, di]
                rows.append(dict(period=p, date=d, habit=k, mean=round(float(np.nanmean(col)), 4), p10=round(float(np.nanpercentile(col, 10)), 4),
                                 p90=round(float(np.nanpercentile(col, 90)), 4), official=(off.get(d) or {}).get(k)))
    pd.DataFrame(rows).to_csv(os.path.join(ROOT, "reports", "learning_curves.csv"), index=False)
