"""Performance metrics used for ranking: net P&L, average trade net P&L, peak-to-valley drawdown."""
from __future__ import annotations
import numpy as np
import pandas as pd


def summarize(sim) -> dict:
    t = pd.DataFrame(sim.broker.trades)
    d = pd.DataFrame(sim.days)
    start = sim.cfg.risk.start_equity
    out = dict(name=sim.cfg.name, start_equity=start)
    if t.empty:
        return out | dict(trades=0, net_pnl=0.0)
    eq_bar = pd.Series([b["eq"] for b in sim.bars_out]) if sim.bars_out else None
    # peak-to-valley on the mark-to-market equity curve (5-minute marks + realized fills)
    max_dd = sim.max_dd
    if eq_bar is not None and len(eq_bar):
        max_dd = max(max_dd, float((eq_bar.cummax() - eq_bar).max()))
    wins, losses = t.net[t.net > 0], t.net[t.net <= 0]
    daily = d.pnl if not d.empty else pd.Series(dtype=float)
    out.update(
        trades=int(len(t)),
        net_pnl=round(float(t.net.sum()), 2),
        avg_trade=round(float(t.net.mean()), 2),
        avg_per_contract=round(float(t.net.sum() / t.qty.sum()), 2),
        loss_rate=round(float((t.net <= 0).mean()), 3),
        sessions=int(len(d)) if not d.empty else 0,
        contracts_per_day=round(float(t.qty.sum() / len(d)), 2) if not d.empty else 0.0,
        contracts_per_traded_day=round(float(t.qty.sum() / max(1, int((d.trades > 0).sum()))), 2) if not d.empty else 0.0,
        max_contracts_held=int(t.qty.max()),
        pct_trades_one_contract=round(float(100 * (t.qty == 1).mean()), 1),
        avg_win_per_contract=round(float((t.net / t.qty)[t.net > 0].mean()) if (t.net > 0).any() else 0.0, 2),
        avg_loss_per_contract=round(float((t.net / t.qty)[t.net <= 0].mean()) if (t.net <= 0).any() else 0.0, 2),
        largest_loss_per_contract=round(float((t.net / t.qty).min()), 2),
        daily_pnl_mean=round(float(daily.mean()), 2) if len(daily) else 0.0,
        daily_pnl_std=round(float(daily.std()), 2) if len(daily) else 0.0,
        green_days=int((daily > 0).sum()), red_days=int((daily < 0).sum()),
        win_rate=round(float((t.net > 0).mean()), 3),
        avg_win=round(float(wins.mean()) if len(wins) else 0.0, 2),
        avg_loss=round(float(losses.mean()) if len(losses) else 0.0, 2),
        profit_factor=round(float(wins.sum() / -losses.sum()) if losses.sum() < 0 else float("inf"), 2),
        max_drawdown=round(max_dd, 2),
        max_drawdown_pct=round(100 * max_dd / start, 2),
        end_equity=round(start + float(t.net.sum()), 2),
        commissions=round(float(t.commission.sum()), 2),
        contracts_traded=int(t.qty.sum()),
        avg_contracts=round(float(t.qty.mean()), 2),
        days_traded=int((d.trades > 0).sum()) if not d.empty else 0,
        worst_day=round(float(daily.min()), 2) if len(daily) else 0.0,
        best_day=round(float(daily.max()), 2) if len(daily) else 0.0,
        sharpe_daily=round(float(daily.mean() / daily.std() * np.sqrt(252)) if daily.std() > 0 else 0.0, 2),
        lockout_days=int(d.locked.sum()) if not d.empty else 0,
        overnight_holds=int(t.overnight.sum()),
        bias_counts=dict(sim.counts),
        bias_damage={k: round(v, 2) for k, v in sim.damage.items()},
        by_origin=t.groupby("origin").net.agg(["count", "sum", "mean"]).round(2).to_dict("index"),
        exit_reasons=t.reason.value_counts().to_dict(),
    )
    return out
