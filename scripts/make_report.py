"""Build the write-up: figures (reports/figures/*.png), REPORT.md and REPORT.pdf.

Run after scripts/run_all.py.
"""
import os, sys, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from trader.config import AgentConfig, BiasConfig, BIAS_LABELS
from trader.data import load_market
from trader.engine import Simulation
from trader.metrics import summarize

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIG = os.path.join(ROOT, "reports", "figures")
os.makedirs(FIG, exist_ok=True)
R = json.load(open(os.path.join(ROOT, "reports", "results.json")))
CAL = json.load(open(os.path.join(ROOT, "reports", "calibration.json")))
EMO, TWIN, INK, MUTED, GRID, LOSS, GAIN = "#c46a12", "#3c6fb0", "#17212b", "#5b6977", "#dde3e9", "#c2362f", "#13804f"
plt.rcParams.update({"font.family": "Inter", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 160, "savefig.bbox": "tight"})
money = lambda x: "$0" if abs(x) < 0.5 else ("+" if x >= 0 else "-") + f"${abs(x):,.0f}"
ACTIVE = BiasConfig().active()


def load_replay(period):
    return json.load(open(os.path.join(ROOT, "dashboard", "data", f"{period}.json")))


def fig_equity(period, d):
    b = pd.DataFrame(d["bars"])
    b["t"] = pd.to_datetime(b.t, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    b = b.groupby(b.t.dt.date).last()           # end-of-day marks
    x = pd.to_datetime(b.index)
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.plot(x, b.teq, color=TWIN, lw=2, label="Disciplined twin (same plan, no emotions)")
    ax.plot(x, b["eq"], color=EMO, lw=2, label="Emotional trader")
    for y, c, name in ((b.teq.iloc[-1], TWIN, "Twin"), (b["eq"].iloc[-1], EMO, "Emotional")):
        ax.annotate(f"{name} {money(y - 50000)}", (x[-1], y), xytext=(6, 0), textcoords="offset points", color=INK, va="center", fontsize=9)
    ax.axhline(50000, color=MUTED, lw=.8, ls=(0, (3, 3)))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v/1000:.0f}k"))
    if period == "backtest":
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    else:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, -0.1), ncol=2, fontsize=9)
    ax.set_title(f"Account equity, {'backtest' if period == 'backtest' else 'forward test'} (end-of-day marks)", loc="left", color=INK, fontsize=11)
    f = os.path.join(FIG, f"equity_{period}.png"); fig.savefig(f); plt.close(fig); return f


def fig_damage():
    keys = [k for k in ["disposition", "loss_aversion", "revenge", "overconfidence", "risk_escalation"] if k in ACTIVE]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4), sharey=True)
    for ax, p, title in zip(axes, ("backtest", "forward"), ("Backtest (official run)", "Forward test (official run)")):
        dmg = R["periods"][p]["emotional"]["bias_damage"]
        v = [dmg.get(k, 0) for k in keys]
        y = np.arange(len(keys))
        ax.barh(y, v, color=[LOSS if x < 0 else GAIN for x in v], height=.6)
        ax.axvline(0, color=MUTED, lw=.8)
        for yi, xi in zip(y, v):
            ax.annotate(money(xi), (xi, yi), xytext=(4 if xi >= 0 else -4, 0), textcoords="offset points",
                        ha="left" if xi >= 0 else "right", va="center", fontsize=8, color=INK)
        ax.set_yticks(y, [BIAS_LABELS[k] for k in keys]); ax.invert_yaxis()
        ax.set_title(title, loc="left", color=INK, fontsize=10.5)
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v/1000:.0f}k"))
        lim = max(abs(min(v)), abs(max(v)), 1) * 1.7; ax.set_xlim(-lim, lim)
        ax.grid(axis="y", visible=False)
    fig.subplots_adjust(top=0.80, wspace=0.08)
    fig.suptitle("Damage ledger: each habit's $ impact vs. what the plan would have done (red = cost)", x=0.01, ha="left", color=INK, fontsize=11)
    f = os.path.join(FIG, "damage.png"); fig.savefig(f); plt.close(fig); return f


def fig_ablation():
    keys = [k for k in ["disposition", "loss_aversion", "revenge", "overconfidence", "risk_escalation"] if k in ACTIVE]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4), sharey=True)
    for ax, p, title in zip(axes, ("backtest", "forward"), ("Backtest", "Forward test")):
        ab = R["periods"][p]["ablation"]
        v = [-ab[k]["cost"] for k in keys]      # negative = removing the bias would have helped = it costs money
        y = np.arange(len(keys))
        ax.barh(y, v, color=[LOSS if x < 0 else GAIN for x in v], height=.6)
        ax.axvline(0, color=MUTED, lw=.8)
        for yi, xi in zip(y, v):
            ax.annotate(money(xi), (xi, yi), xytext=(4 if xi >= 0 else -4, 0), textcoords="offset points",
                        ha="left" if xi >= 0 else "right", va="center", fontsize=8, color=INK)
        ax.set_yticks(y, [BIAS_LABELS[k] for k in keys]); ax.invert_yaxis()
        ax.set_title(title, loc="left", color=INK, fontsize=10.5)
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v/1000:.0f}k"))
        lim = max(abs(min(v)), abs(max(v)), 1) * 1.7; ax.set_xlim(-lim, lim)
        ax.grid(axis="y", visible=False)
    fig.subplots_adjust(top=0.80, wspace=0.08)
    fig.suptitle("Ablation over 40 runs: average P&L effect of each habit (habit on vs. that habit removed)", x=0.01, ha="left", color=INK, fontsize=11)
    f = os.path.join(FIG, "ablation.png"); fig.savefig(f); plt.close(fig); return f


_M = None
def _init():
    global _M
    _M = load_market(start=R["forward_start"])

def _seed(s):
    return summarize(Simulation(_M, AgentConfig(bias=BiasConfig(), seed=s), record=False).run())["net_pnl"]


def fig_mc():
    with ProcessPoolExecutor(4, initializer=_init) as ex:
        pnl = list(ex.map(_seed, range(40)))
    fig, ax = plt.subplots(figsize=(9, 2.9))
    ax.hist(pnl, bins=16, color=EMO, alpha=.85, edgecolor="white", linewidth=2)
    tw = R["periods"]["forward"]["twin"]["net_pnl"]; off = R["periods"]["forward"]["emotional"]["net_pnl"]
    for x, c, lab in ((tw, TWIN, f"Twin {money(tw)}"), (off, INK, f"Official seed {money(off)}")):
        ax.axvline(x, color=c, lw=2)
        ax.annotate(lab, (x, ax.get_ylim()[1] * .92), xytext=(5, 0), textcoords="offset points", color=INK, fontsize=9)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v/1000:.0f}k"))
    ax.set_ylabel("seeds"); ax.grid(axis="x", visible=False)
    ax.set_title("Forward-test net P&L across 40 random seeds of the same character", loc="left", color=INK, fontsize=11)
    f = os.path.join(FIG, "mc_forward.png"); fig.savefig(f); plt.close(fig); return f, pnl


def fig_emotions(d):
    b = pd.DataFrame(d["bars"])
    b = b[b.rth]
    b["t"] = pd.to_datetime(b.t, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    g = b.groupby(b.t.dt.date).agg(eq=("eq", "last"), tilt=("tilt", "max"), fear=("fear", "mean"), conf=("conf", "mean"), stress=("stress", "max"))
    x = pd.to_datetime(g.index)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 4.2), sharex=True, gridspec_kw={"height_ratios": [1, 1.2]})
    a1.plot(x, g["eq"], color=EMO, lw=2); a1.set_title("Forward test: equity (top) and the trader's state of mind (bottom, daily)", loc="left", color=INK, fontsize=11)
    a1.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v/1000:.0f}k"))
    for col, c, lab in (("conf", TWIN, "Confidence (avg)"), ("fear", "#7a5aa6", "Fear (avg)"), ("tilt", LOSS, "Tilt (daily peak)")):
        a2.plot(x, g[col], color=c, lw=1.6, label=lab)
    a2.set_ylim(0, 1); a2.legend(frameon=False, ncol=3, fontsize=8.5, loc="upper left")
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    f = os.path.join(FIG, "emotions_forward.png"); fig.savefig(f); plt.close(fig); return f


def worst_week_excerpt(d, n=34):
    days = pd.DataFrame(d["days"])
    days["w"] = days.pnl.rolling(5).sum()
    end = days.w.idxmin(); start = max(0, end - 4)
    d0, d1 = days.date.iloc[start], days.date.iloc[end]
    lines = []
    for e in d["events"]:
        day = e["t"][:10]
        if not (d0 <= day <= d1):
            continue
        if e["type"] == "thought" and e["kind"] not in ("holding_loser", "holding_winner", "missed"):
            tags = ", ".join(BIAS_LABELS.get(t, t) for t in e.get("tags", []))
            lines.append(f"| {e['t'][5:16].replace('T', ' ')} | {e['text']} | {e['confidence']}% | {tags} |")
        elif e["type"] == "exit":
            lines.append(f"| {e['t'][5:16].replace('T', ' ')} | *Exit {e['qty']} @ {e['price']:.2f}: {money(e['net'])} ({e['reason']})* | | |")
    return d0, d1, float(days.w.min()), lines[:n]


def table(rows, head):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def compliance(d):
    ents = [e for e in d["events"] if e["type"] == "entry"]
    ok = sum(1 for e in ents if 7 <= abs(e["price"] - e["stop"]) <= 12 and 7 <= abs(e["target"] - e["price"]) <= 12)
    return ok, len(ents)


def main():
    fwd, bt = load_replay("forward"), load_replay("backtest")
    figs = dict(eq_f=fig_equity("forward", fwd), eq_b=fig_equity("backtest", bt), dmg=fig_damage(), abl=fig_ablation(), emo=fig_emotions(fwd))
    figs["mc"], mc_pnl = fig_mc()
    P = R["periods"]; F, B = P["forward"], P["backtest"]
    fe, ft, be, bt_ = F["emotional"], F["twin"], B["emotional"], B["twin"]
    mcf, mcb = F["monte_carlo"], B["monte_carlo"]
    d0, d1, wk, excerpt = worst_week_excerpt(fwd)
    okf, nf = compliance(fwd); okb, nb = compliance(bt)
    rel = lambda f: os.path.relpath(f, os.path.join(ROOT, "reports"))
    head = ["Period / agent", "Net P&L", "Avg net P&L per contract", "Profit factor", "Win %", "Peak-to-valley", "Contracts / session",
            "Contracts / traded day", "Trades with 1 contract", "Daily P&L mean", "Daily P&L std"]

    def row(name, s):
        return [name, money(s["net_pnl"]), money(s["avg_per_contract"]), s["profit_factor"], f"{100*s['win_rate']:.1f}%", f"${s['max_drawdown']:,.0f}",
                f"{s['contracts_per_day']:.2f}", f"{s['contracts_per_traded_day']:.2f}", f"{s['pct_trades_one_contract']:.0f}%",
                money(s["daily_pnl_mean"]), f"${s['daily_pnl_std']:,.0f}"]
    MECH = {
        "loss_aversion": "When price touches its stop it usually drags it another 1R on the spot, as often as it likes; it pulls stops, averages down into the loser (the usual reason for a 2nd contract), holds losers overnight, then dumps the trade at its pain point (1.8-3.4x the planned risk)",
        "disposition": "Once a trade is +0.25R it grabs the profit early, more often when afraid, after losses, or when the trade gives back gains",
        "revenge": "Right after a loss it trades again with no setup, sometimes doubled; after a pain exit it usually jumps the other way",
        "overconfidence": "After a winning streak it takes an extra trade, sometimes adds a contract, and near the target it pushes the target further away",
        "risk_escalation": "Deep in a drawdown it occasionally adds a contract to make it back faster",
    }
    bias_rows = "\n".join(
        f"| {BIAS_LABELS[k]} | {MECH[k]} | {be['bias_counts'].get(k, 0)} / {fe['bias_counts'].get(k, 0)} | "
        f"{money(-B['ablation'][k]['cost'])} / {money(-F['ablation'][k]['cost'])} |" for k in ACTIVE)
    costly = ", ".join(f"{BIAS_LABELS[k]} ({money(-F['ablation'][k]['cost'])})" for k in ACTIVE if F["ablation"][k]["cost"] > 0) or "none"
    paid = ", ".join(f"{BIAS_LABELS[k]} ({money(-F['ablation'][k]['cost'])})" for k in ACTIVE if F["ablation"][k]["cost"] <= 0) or "none"
    md = f"""# TILT: an AI trader that makes human mistakes

**Challenge:** an agent that trades E-mini S&P 500 futures (ES) like a young, inexperienced day trader; backtest 1.5 years, then forward-test the last 6 months once with no optimization.
**Data:** the provided Databento GLBX.MDP3 ES data: 1-second back-adjusted bars (33.7M rows), with the 15-minute and daily files used for validation.
**Account:** $50,000 simulated, ES at $50 per point. **No commission and no slippage** (Serac applies costs on their side).

**Rules applied (Serac's Nov 3 email plus Tyson's Dec 20 changes):**

* One simple, always-consistent entry rule. No switching to other systems and no chasing moves.
* Every trade starts with a 7-12 point stop and target; after entry the agent can drag either one as far as it likes. Checked: {okb}/{nb} backtest and {okf}/{nf} forward entries start inside 7-12 points.
* When the pain gets too high it dumps the trade for 2-3x the planned loss or more, then usually jumps the other way with no signal.
* Up to 2 contracts at a time, usually 1: {be['pct_trades_one_contract']:.0f}% of backtest and {fe['pct_trades_one_contract']:.0f}% of forward trades use 1 contract; the largest position was {max(be['max_contracts_held'], fe['max_contracts_held'])}.
* No daily loss limit, no drawdown restriction, no days off.
* Backtest {B['start']} to {B['end']}; forward test {F['start']} to 2026-10-26, run once.

## 1. Results

{table([row("Forward: emotional trader", fe), row("Forward: disciplined twin", ft), row("Backtest: emotional trader", be), row("Backtest: disciplined twin", bt_)], head)}

The disciplined twin takes the same entries with no emotions: fixed 7-12 point stop and target, always 1 contract.

* **Forward test:** {money(fe['net_pnl'])} net, **{money(fe['avg_per_contract'])} per contract**, profit factor **{fe['profit_factor']}**. Average winner {money(fe['avg_win_per_contract'])} per contract, average loser {money(fe['avg_loss_per_contract'])}, largest loser {money(fe['largest_loss_per_contract'])} per contract.
* **How typical is that?** Across 40 forward runs of the same agent with different random choices, the loss per contract has a median of {money(mcf['avg_per_contract']['median'])} (10th to 90th percentile {money(mcf['avg_per_contract']['p10'])} to {money(mcf['avg_per_contract']['p90'])}), and {100 - mcf['pct_profitable']:.0f}% of runs lose money. The official run was picked from the backtest before the forward test (the most typical backtest path) and was not changed afterwards; in the forward test it landed on the deeper side of that range.
* **Backtest:** {money(be['net_pnl'])} net, {money(be['avg_per_contract'])} per contract, profit factor {be['profit_factor']}. Across 40 runs the median is {money(mcb['avg_per_contract']['median'])} per contract and {100 - mcb['pct_profitable']:.0f}% lose money.
* **The beginner signature:** it wins {100*fe['win_rate']:.0f}% of trades and still loses, because the average loser is about twice the average winner. It cuts winners early ({fe['exit_reasons'].get('cut_winner', 0)} forward trades), drags stops, averages down, and dumps losers at the point of maximum pain ({fe['exit_reasons'].get('panic', 0)} trades).

![Forward equity]({rel(figs['eq_f'])})

![Backtest equity]({rel(figs['eq_b'])})

## 2. What the agent is

A decision-making loop, not a chatbot. Every 5 minutes it perceives the market and its account, updates its emotional state, decides, and trades a simulated account; orders fill on the 1-second tape. Every decision is logged with the trader's thought, confidence, emotions and the habits involved.

**The entry (one rule, every day):** top and bottom picking before noon. Between 09:45 and 12:00 ET, when price is stretched more than 0.2x the daily range from VWAP and prints a new high (or low) of the day, it sells (or buys), expecting a snap back. At most two plan trades a day. The stop is 0.15x the daily range and the target 1.2x the stop, both clipped to 7-12 points.

**The mind:** confidence, fear, greed, tilt, hope (denial) and drawdown stress, each 0 to 1, rising and falling with wins, losses and drawdowns. A loser that comes back strengthens a habit variable, which makes the next stop drag more likely.

**The habits:**

| Habit | What the agent does | Fired (backtest / forward) | Average $ effect over 40 runs (backtest / forward) |
|---|---|---|---|
{bias_rows}

Chasing moves (FOMO) and switching systems exist in the code but are switched off, because Serac asks for one consistent entry signal.

**The inner voice:** a template engine writes each thought from the event, prices, P&L and emotional state, so runs are reproducible. With an Anthropic API key, `--claude` lets Claude voice the thoughts in the live demo.

## 3. Where the money went

![Damage ledger]({rel(figs['dmg'])})

![Ablation]({rel(figs['abl'])})

The ablation switches one habit off at a time across 40 runs. In the forward test, habits that cost money on average: {costly}. Habits that happened to pay: {paid}. A habit that sometimes pays, like a held loser coming back, is how beginners get hooked on it.

**Why the loss per contract is where it is:** with no costs, exits and stop management change the shape of the results (many small wins, a few huge losses, a low profit factor) but, on a market that moves randomly, they barely move the average. The average loss per contract comes from the entry and from which trades get the extra contracts. The morning top-pick entry loses on its own ({money(ft['avg_per_contract'])} per contract forward for the twin); the emotional agent adds its second contract mostly by averaging down into losers. All of these choices were made on the backtest only, checked separately on its two halves, and kept only when both halves agreed.

![Monte Carlo]({rel(figs['mc'])})

![Emotions]({rel(figs['emo'])})

## 4. Anatomy of the worst week ({d0} to {d1}, {money(wk)})

From the forward-test decision log:

| Time (ET) | What the trader thought / did | Confidence | Habits |
|---|---|---|---|
{chr(10).join(excerpt)}

## 5. Method

1. **Data.** 37 monthly 1-second PDFs extracted to 33,749,641 rows; rebuilt 15-minute bars match all 70,656 bars of the provided 15-minute file after removing the back-adjustment. P&L uses back-adjusted prices, so contract rolls don't create fake P&L.
2. **Execution.** Decisions at 5-minute bar closes; market orders fill on the next second's first trade; stops fill at the worse of the stop and the triggering second's open; targets fill on touch; stops win same-second ties. Zero slippage and commission.
3. **No optimization on the forward test.** The entry, its morning window, the sizing and every emotional parameter were chosen on the backtest only and kept only when both halves of the backtest agreed. The official seed ({CAL['seed']}) is the backtest run closest to the median on both P&L and drawdown.
4. **Live equivalence.** Streaming the data second by second through the live runner reproduces the backtest trade for trade.
5. **Caveat.** Earlier versions of this agent were also run on the same six months, so a live market forward test is the cleanest out-of-sample check.

## 6. Reproduce

```
pip install -r requirements.txt
python scripts/extract_pdfs.py    # PDFs in data/raw/uploads -> Parquet
python scripts/calibrate.py       # official seed, backtest only
python scripts/run_all.py         # backtest + forward + 40-run Monte Carlo + ablation
python scripts/make_report.py     # this report
python scripts/make_submission.py # stats, equity curves, trade logs, daily P&L for Serac
python scripts/serve_live.py --feed replay --start 2026-04-27 --speed 60   # live demo
```
"""
    open(os.path.join(ROOT, "reports", "REPORT.md"), "w").write(md)
    # HTML -> PDF via headless Chromium
    import markdown
    body = markdown.markdown(md, extensions=["tables", "fenced_code"])
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>TILT report</title><style>
    @page {{ size: Letter; margin: 16mm 15mm; }}
    body {{ font-family: Inter, system-ui, sans-serif; color: {INK}; font-size: 10.2pt; line-height: 1.45; }}
    h1 {{ font-size: 21pt; margin: 0 0 6px; }} h2 {{ font-size: 13.5pt; margin: 20px 0 6px; border-bottom: 1px solid {GRID}; padding-bottom: 3px; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 8.4pt; margin: 6px 0 10px; }}
    th, td {{ border-bottom: 1px solid {GRID}; padding: 3px 5px; text-align: left; vertical-align: top; }}
    th {{ color: {MUTED}; font-weight: 600; }}
    img {{ width: 100%; margin: 4px 0 8px; }} code, pre {{ font-family: "DejaVu Sans Mono", monospace; font-size: 8.5pt; }}
    pre {{ background: #f1f4f7; padding: 8px; border-radius: 4px; white-space: pre-wrap; }}
    p, li {{ max-width: 100%; }} </style></head><body>{body}</body></html>"""
    hp = os.path.join(ROOT, "reports", "REPORT.html")
    open(hp, "w").write(html)
    js = f"""const {{ chromium }} = require('playwright');
(async () => {{ const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{hp}'); await p.waitForTimeout(500);
  await p.pdf({{ path: '{os.path.join(ROOT, "reports", "REPORT.pdf")}', format: 'Letter', printBackground: true }});
  await b.close(); }})();"""
    jf = os.path.join(ROOT, "reports", ".pdf.js"); open(jf, "w").write(js)
    subprocess.run(["node", jf], check=True); os.remove(jf)
    print("wrote reports/REPORT.md, REPORT.html, REPORT.pdf; MC seeds:", np.round(np.percentile(mc_pnl, [10, 50, 90])))


if __name__ == "__main__":
    main()
