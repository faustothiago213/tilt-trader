"""Seven-year check: the same agent (same settings, same official seed) in every six-month period of Serac's
7-year file. Each period is a fresh account of the configured size ($100,000), with the disciplined twin and
40 random seeds; one account over all 7 years would sit far below zero.

Each of the 40 runs starts every period with what that same run had learned by the end of the backtest
(reports/learned_states.json, written by run_all.py) and keeps learning inside the period, as in the forward test.
The same periods are also run from scratch (no experience at the start) as a check.

Outputs: reports/history.json, reports/history_six_month_periods.csv
"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from trader.config import AgentConfig, BiasConfig, FORWARD_START, BACKTEST_START
from trader.data import load_market, market_from
from trader.engine import Simulation
from trader.metrics import summarize

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SEED = json.load(open(os.path.join(ROOT, "reports", "calibration.json")))["seed"]
N_SEEDS = 40
EDGES = [f"{y}-{md}" for y in range(2019, 2027) for md in ("06-26", "12-26")][1:-1] + [None]   # 2019-12-26 .. 2026-06-26, end
FIRST_FILE_START = "2023-10-27"      # Serac's first (3-year) file started here: everything earlier is new to the agent
KEYS = ("net_pnl", "avg_per_contract", "profit_factor", "win_rate", "max_drawdown", "trades", "contracts_traded",
        "contracts_per_day", "pct_trades_one_contract", "largest_loss_per_contract", "avg_win_per_contract", "avg_loss_per_contract")

_M = {}
STATES = json.load(open(os.path.join(ROOT, "reports", "learned_states.json")))

def _init():
    full = load_market()
    for k, (a, b) in enumerate(zip(EDGES[:-1], EDGES[1:])):
        m = full.bars.tdate.values >= pd.Timestamp(a).date()
        if b is not None:
            m &= full.bars.tdate.values < pd.Timestamp(b).date()
        _M[k] = market_from(full.bars[m], full.s_ts, full.s_open, full.s_high, full.s_low, full.s_close, full.offsets)

def _job(args):
    k, seed, twin, trained = args
    state = STATES[str(seed)]["backtest_end"] if trained and not twin else None
    sim = Simulation(_M[k], AgentConfig(bias=BiasConfig.disciplined() if twin else BiasConfig(), seed=seed), record=False,
                     learner_state=state).run()
    r = summarize(sim)
    return k, seed, twin, {x: float(r.get(x) or 0.0) for x in KEYS}, trained

def label(a, b):
    if b is not None and b <= FIRST_FILE_START:
        return "new"
    if a < FIRST_FILE_START:
        return "partly new"
    if a >= FORWARD_START:
        return "forward test"
    if a >= BACKTEST_START:
        return "backtest"
    return "first file"

if __name__ == "__main__":
    _init()
    jobs = ([(k, s, False, True) for k in _M for s in range(N_SEEDS)] + [(k, SEED, True, False) for k in _M]
            + [(k, s, False, False) for k in _M for s in range(N_SEEDS)])
    with ProcessPoolExecutor(4, initializer=_init) as ex:
        allres = list(ex.map(_job, jobs, chunksize=4))
    res = [r[:4] for r in allres if r[4] or r[2]]                     # trained runs + twin
    scratch = [r[:4] for r in allres if not r[4] and not r[2]]        # from-scratch check
    rows, periods = [], []
    for k, m in _M.items():
        a, b = EDGES[k], EDGES[k + 1]
        runs = sorted([r for r in res if r[0] == k and not r[2]], key=lambda r: r[1])
        off = next(r[3] for r in runs if r[1] == SEED)
        tw = next(r[3] for r in res if r[0] == k and r[2])
        pc = np.array([r[3]["avg_per_contract"] for r in runs])
        sc = [r for r in scratch if r[0] == k]
        sc_pooled = sum(r[3]["net_pnl"] for r in sc) / sum(r[3]["contracts_traded"] for r in sc)
        sc_mean = float(np.mean([r[3]["avg_per_contract"] for r in sc]))
        net = np.array([r[3]["net_pnl"] for r in runs])
        pooled = net.sum() / sum(r[3]["contracts_traded"] for r in runs)
        p = dict(period=k + 1, start=str(m.bars.tdate.iloc[0]), end=str(m.bars.tdate.iloc[-1]), data=label(a, b or "2026-12-26"),
                 sessions=int(m.bars.tdate.nunique()),
                 official={x: off[x] for x in KEYS}, twin={x: tw[x] for x in KEYS},
                 runs=dict(n=len(runs), per_contract_mean=round(float(pc.mean()), 2), per_contract_median=round(float(np.median(pc)), 2),
                           per_contract_p10=round(float(np.percentile(pc, 10)), 2), per_contract_p90=round(float(np.percentile(pc, 90)), 2),
                           per_contract_pooled=round(float(pooled), 2), net_mean=round(float(net.mean()), 2),
                           pct_losing=round(100 * float(np.mean(net < 0)), 1),
                           profit_factor_mean=round(float(np.mean([r[3]["profit_factor"] for r in runs])), 2),
                           win_rate_mean=round(float(np.mean([r[3]["win_rate"] for r in runs])), 3),
                           contracts_per_day_mean=round(float(np.mean([r[3]["contracts_per_day"] for r in runs])), 2),
                           largest_loss_per_contract_mean=round(float(np.mean([r[3]["largest_loss_per_contract"] for r in runs])), 2)),
                 from_scratch=dict(per_contract_mean=round(sc_mean, 2), per_contract_pooled=round(float(sc_pooled), 2),
                                   net_mean=round(float(np.mean([r[3]["net_pnl"] for r in sc])), 2)),
                 per_seed=[dict(seed=r[1], **r[3]) for r in runs])
        periods.append(p)
        rows.append(dict(period=k + 1, start=p["start"], end=p["end"], data=p["data"],
                         runs_avg_per_contract=p["runs"]["per_contract_mean"], runs_median_per_contract=p["runs"]["per_contract_median"],
                         runs_p10=p["runs"]["per_contract_p10"], runs_p90=p["runs"]["per_contract_p90"], runs_pct_losing=p["runs"]["pct_losing"],
                         runs_avg_net=p["runs"]["net_mean"], runs_avg_profit_factor=p["runs"]["profit_factor_mean"],
                         official_net=off["net_pnl"], official_per_contract=off["avg_per_contract"], official_profit_factor=off["profit_factor"],
                         official_win_rate=off["win_rate"], official_trades=int(off["trades"]), official_contracts=int(off["contracts_traded"]),
                         official_largest_loss_per_contract=off["largest_loss_per_contract"],
                         twin_net=tw["net_pnl"], twin_per_contract=tw["avg_per_contract"], twin_profit_factor=tw["profit_factor"],
                         from_scratch_avg_per_contract=p["from_scratch"]["per_contract_mean"]))
        print(f"{k + 1:2d} {p['start']} .. {p['end']} {p['data']:12s} runs: avg {p['runs']['per_contract_mean']:8.2f}/contract, "
              f"{p['runs']['pct_losing']:5.1f}% losing | official {off['avg_per_contract']:8.2f} | twin {tw['avg_per_contract']:8.2f}"
              f" | from scratch {p['from_scratch']['per_contract_mean']:8.2f}", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(ROOT, "reports", "history_six_month_periods.csv"), index=False)

    def agg(sel):
        ps = [p for p in periods if sel(p)]
        allruns = [r for p in ps for r in p["per_seed"]]
        net = sum(r["net_pnl"] for r in allruns); con = sum(r["contracts_traded"] for r in allruns)
        return dict(periods=len(ps), periods_where_average_run_loses=int(sum(p["runs"]["net_mean"] < 0 for p in ps)),
                    pooled_per_contract=round(net / con, 2), pct_runs_losing=round(100 * float(np.mean([r["net_pnl"] < 0 for r in allruns])), 1),
                    official_pooled_per_contract=round(sum(p["official"]["net_pnl"] for p in ps) / sum(p["official"]["contracts_traded"] for p in ps), 2),
                    twin_pooled_per_contract=round(sum(p["twin"]["net_pnl"] for p in ps) / sum(p["twin"]["contracts_traded"] for p in ps), 2),
                    periods_emotional_worse_than_twin=int(sum(p["runs"]["net_mean"] < p["twin"]["net_pnl"] for p in ps)),
                    from_scratch_pooled_per_contract=round(sum(sum(r[3]["net_pnl"] for r in scratch if r[0] == p["period"] - 1) for p in ps)
                                                           / sum(sum(r[3]["contracts_traded"] for r in scratch if r[0] == p["period"] - 1) for p in ps), 2))
    out = dict(official_seed=SEED, n_seeds=N_SEEDS, note=__doc__.strip(), first_file_start=FIRST_FILE_START,
               all_periods=agg(lambda p: True), new_data=agg(lambda p: p["data"] == "new"), periods=periods)
    json.dump(out, open(os.path.join(ROOT, "reports", "history.json"), "w"), indent=1)
    print("all:", out["all_periods"])
    print("new data:", out["new_data"])
