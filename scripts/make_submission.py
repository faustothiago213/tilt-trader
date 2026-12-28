"""Collect what Serac asked for into reports/serac_submission/ (+ a zip): stats, equity curves, trade logs, daily P/L,
the 40-run results, the seven-year check and the report.

    python scripts/make_submission.py      (after run_all.py, run_history.py and make_report.py)
"""
import os, sys, json, shutil
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import pandas as pd
from trader.config import FORWARD_START, BACKTEST_START, AgentConfig
from trader.data import load_market

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
R = json.load(open(os.path.join(ROOT, "reports", "results.json")))
OUT = os.path.join(ROOT, "reports", "serac_submission")
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
WINDOWS = {"backtest": (BACKTEST_START, FORWARD_START), "forward": (FORWARD_START, None)}

KEYS = ["net_pnl", "avg_per_contract", "avg_trade", "profit_factor", "win_rate", "loss_rate", "max_drawdown", "trades",
        "contracts_traded", "pct_trades_one_contract", "max_contracts_held", "contracts_per_day", "contracts_per_traded_day",
        "avg_win_per_contract", "avg_loss_per_contract", "largest_loss_per_contract", "daily_pnl_mean", "daily_pnl_std",
        "best_day", "worst_day", "green_days", "red_days"]
rows = []
for p in ("backtest", "forward"):
    per = R["periods"][p]
    mc = per["monte_carlo"]
    # 40-run averages at full precision from the per-run file (results.json rounds every mean to 2 decimals)
    mc_csv = pd.read_csv(os.path.join(ROOT, "reports", f"monte_carlo_{p}.csv"))
    mc_avg = {k: v["mean"] for k, v in mc.items() if isinstance(v, dict)}
    mc_avg.update({k: float(mc_csv[k].mean()) for k in mc_avg if k in mc_csv})
    mc_avg["loss_rate"] = 1 - mc_avg["win_rate"]   # metrics.py counts a breakeven trade as a loss, so loss = 1 - win
    for agent, label, s in (("emotional", f"emotional trader, official run (seed {R['official_seed']})", per["emotional"]),
                            ("mc", "emotional trader, average of 40 runs", mc_avg),
                            ("twin", "disciplined twin (same entries, no emotions)", per["twin"])):
        rows.append({"period": p, "agent": label, "start": per["start"], "end": per["end"], **{k: s.get(k) for k in KEYS}})
stats = pd.DataFrame(rows)
stats["win_rate"] = (stats.win_rate * 100).round(1); stats["loss_rate"] = (stats.loss_rate * 100).round(1)
stats = stats.round(2).rename(columns={"avg_per_contract": "avg_net_pnl_per_contract", "avg_trade": "avg_net_pnl_per_trade", "win_rate": "win_pct",
                                       "loss_rate": "loss_pct", "max_drawdown": "peak_to_valley_drawdown", "contracts_per_day": "contracts_per_session"})
stats.to_csv(os.path.join(OUT, "stats_summary.csv"), index=False)

for p, (a, b) in WINDOWS.items():
    for f in (f"equity_curve_{p}.csv", f"daily_pnl_{p}.csv"):
        shutil.copy(os.path.join(ROOT, "reports", f), os.path.join(OUT, f))
    shutil.copy(os.path.join(ROOT, "reports", f"monte_carlo_{p}.csv"), os.path.join(OUT, f"forty_runs_{p}.csv"))
    m = load_market(start=a, end=b)
    t = pd.read_csv(os.path.join(ROOT, "reports", f"trades_{p}_emotional.csv"))
    # trade logs: P/L is computed on back-adjusted prices (no fake P/L at rolls); also show the real traded prices
    c_in, c_out = m.bars.contract.values[t.entry_bar.values], m.bars.contract.values[t.exit_bar.values]
    off_in, off_out = pd.Series(c_in).map(m.offsets).values, pd.Series(c_out).map(m.offsets).values
    t["contract"] = c_in
    t["entry_price_real"], t["avg_entry_real"], t["initial_stop_real"] = t.entry - off_in, t.avg - off_in, t.plan_stop - off_in
    t["exit_price_real"] = t.exit - off_out
    keep = ["entry_time", "exit_time", "contract", "side", "qty", "entry_price_real", "avg_entry_real", "exit_price_real", "initial_stop_real",
            "net", "reason", "origin", "tags", "adds", "stop_moves", "overnight", "r", "entry", "avg", "exit"]
    t = t[keep].rename(columns={"r": "r_multiple", "tags": "habits", "net": "net_pnl", "entry": "entry_backadjusted",
                                "avg": "avg_entry_backadjusted", "exit": "exit_backadjusted"})
    t.insert(t.columns.get_loc("net_pnl") + 1, "net_pnl_per_contract", (t.net_pnl / t.qty).round(2))
    t.to_csv(os.path.join(OUT, f"trades_{p}.csv"), index=False)
    shutil.copy(os.path.join(ROOT, "reports", "figures", f"equity_{p}.png"), os.path.join(OUT, f"equity_curve_{p}.png"))
shutil.copy(os.path.join(ROOT, "reports", "history_six_month_periods.csv"), os.path.join(OUT, "seven_years_by_six_months.csv"))
shutil.copy(os.path.join(ROOT, "reports", "figures", "history.png"), os.path.join(OUT, "seven_years_by_six_months.png"))
shutil.copy(os.path.join(ROOT, "reports", "REPORT.pdf"), os.path.join(OUT, "TILT_report.pdf"))
shutil.copy(os.path.join(ROOT, "reports", "retune_log.csv"), os.path.join(OUT, "retune_log.csv"))
E0 = AgentConfig().risk.start_equity
for src, dst in (("TILT_writeup.pdf", "TILT_writeup.pdf"), ("figures/dashboard_forward_end.png", "dashboard_screenshot.png")):
    if os.path.exists(os.path.join(ROOT, "reports", src)):
        shutil.copy(os.path.join(ROOT, "reports", src), os.path.join(OUT, dst))
F, B = R["periods"]["forward"], R["periods"]["backtest"]
open(os.path.join(OUT, "README.txt"), "w").write(f"""TILT - AI trading agent results (Serac challenge)

Data: Serac's 7-year Databento ES file (1-second bars, Dec 26, 2019 - Dec 24, 2026). Simulated ${E0:,.0f} account.
No commission or slippage.
Backtest {B['start']} to {B['end']}; forward test {F['start']} to {F['end']} (the last 6 months).
The agent was re-tuned on the backtest only (Dec 27, 2026). On Dec 28 its pain point was fixed to match
Serac's rule (a pain exit never loses less than double the planned loss), and it was then re-tuned a second
time on the backtest only. The forward window had been run before each change, so it is not fully blind
(see the write-up).

TILT_writeup.pdf                  the write-up (start here)
TILT_report.pdf                   full report with every chart and the decision log of the worst week
stats_summary.csv                 all metrics: official run, average of 40 runs, disciplined twin, for both periods
trades_<period>.csv               every trade of the official run (real traded prices, plus the back-adjusted prices the P/L uses)
equity_curve_<period>.csv/.png    equity every 5 minutes (official run and twin); the chart also shows the 40 runs
daily_pnl_<period>.csv            P/L, equity, trades and contracts per day
forty_runs_<period>.csv           every metric for each of the 40 runs of the same agent
seven_years_by_six_months.csv/.png  the same agent in every six-month period of the 7 years (fresh ${E0:,.0f} account each)
retune_log.csv                    every setting tried in both re-tunes and after the pain-point fix (backtest only; forward data never used)
""")
shutil.make_archive(os.path.join(ROOT, "reports", "serac_submission"), "zip", OUT)
print(stats[["period", "agent", "net_pnl", "avg_net_pnl_per_contract", "profit_factor", "win_pct", "peak_to_valley_drawdown",
             "pct_trades_one_contract", "contracts_per_session", "largest_loss_per_contract"]].to_string(index=False))
print(sorted(os.listdir(OUT)))
