"""Collect what Serac asked for into reports/serac_submission/ (+ a zip): stats, equity curves, trade logs, daily P/L, report.

    python scripts/make_submission.py      (after run_all.py and make_report.py)
"""
import os, json, shutil
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
R = json.load(open(os.path.join(ROOT, "reports", "results.json")))
OUT = os.path.join(ROOT, "reports", "serac_submission")
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)

KEYS = ["net_pnl", "avg_per_contract", "avg_trade", "profit_factor", "win_rate", "loss_rate", "max_drawdown", "trades",
        "contracts_traded", "pct_trades_one_contract", "max_contracts_held", "contracts_per_day", "contracts_per_traded_day",
        "avg_win_per_contract", "avg_loss_per_contract", "largest_loss_per_contract", "daily_pnl_mean", "daily_pnl_std",
        "best_day", "worst_day", "green_days", "red_days"]
rows = []
for p in ("backtest", "forward"):
    per = R["periods"][p]
    for agent, label in (("emotional", "emotional trader (official run)"), ("twin", "disciplined twin (same entry, no emotions)")):
        s = per[agent]
        rows.append({"period": p, "agent": label, "start": per["start"], "end": per["end"], **{k: s.get(k) for k in KEYS}})
    mc = per["monte_carlo"]
    rows.append({"period": p, "agent": "emotional trader, median of 40 runs", "start": per["start"], "end": per["end"],
                 "net_pnl": mc["net_pnl"]["median"], "avg_per_contract": mc["avg_per_contract"]["median"],
                 "max_drawdown": mc["max_drawdown"]["median"], "trades": mc["trades"]["median"]})
stats = pd.DataFrame(rows)
stats["win_rate"] = (stats.win_rate * 100).round(1); stats["loss_rate"] = (stats.loss_rate * 100).round(1)
stats = stats.rename(columns={"avg_per_contract": "avg_net_pnl_per_contract", "avg_trade": "avg_net_pnl_per_trade", "win_rate": "win_pct",
                      "loss_rate": "loss_pct", "max_drawdown": "peak_to_valley_drawdown", "contracts_per_day": "contracts_per_session"})
stats.to_csv(os.path.join(OUT, "stats_summary.csv"), index=False)

for p in ("backtest", "forward"):
    for f in (f"equity_curve_{p}.csv", f"daily_pnl_{p}.csv"):
        shutil.copy(os.path.join(ROOT, "reports", f), os.path.join(OUT, f))
    t = pd.read_csv(os.path.join(ROOT, "reports", f"trades_{p}_emotional.csv"))
    keep = ["entry_time", "exit_time", "side", "qty", "entry", "avg", "exit", "net", "reason", "origin", "tags", "adds",
            "stop_moves", "overnight", "plan_stop", "r"]
    t = t[[c for c in keep if c in t]].rename(columns={"avg": "avg_entry_after_adds", "r": "r_multiple", "tags": "habits",
                                                       "plan_stop": "initial_stop", "net": "net_pnl"})
    t["net_pnl_per_contract"] = (t.net_pnl / t.qty).round(2)
    t.to_csv(os.path.join(OUT, f"trades_{p}.csv"), index=False)
    shutil.copy(os.path.join(ROOT, "reports", "figures", f"equity_{p}.png"), os.path.join(OUT, f"equity_curve_{p}.png"))
shutil.copy(os.path.join(ROOT, "reports", "REPORT.pdf"), os.path.join(OUT, "TILT_report.pdf"))
shot = os.path.join(ROOT, "reports", "figures", "dashboard_forward_end.png")
if os.path.exists(shot):
    shutil.copy(shot, os.path.join(OUT, "dashboard_screenshot.png"))
shutil.make_archive(os.path.join(ROOT, "reports", "serac_submission"), "zip", OUT)
print(stats[["period", "agent", "net_pnl", "avg_net_pnl_per_contract", "profit_factor", "win_pct", "peak_to_valley_drawdown",
             "pct_trades_one_contract", "contracts_per_session"]].to_string(index=False))
print(sorted(os.listdir(OUT)))
