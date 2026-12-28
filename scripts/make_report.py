"""Build the write-up: figures (reports/figures/*.png), REPORT.md and REPORT.pdf.

Run after scripts/run_all.py.
"""
import os, sys, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from trader.config import AgentConfig, BiasConfig, BIAS_LABELS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIG = os.path.join(ROOT, "reports", "figures")
os.makedirs(FIG, exist_ok=True)
R = json.load(open(os.path.join(ROOT, "reports", "results.json")))
CAL = json.load(open(os.path.join(ROOT, "reports", "calibration.json")))
H = json.load(open(os.path.join(ROOT, "reports", "history.json")))
DATA = json.load(open(os.path.join(ROOT, "data", "processed", "data_summary.json")))
DEG = json.load(open(os.path.join(ROOT, "reports", "degraded_dates_check.json")))
EMO, TWIN, INK, MUTED, GRID, LOSS, GAIN = "#c46a12", "#3c6fb0", "#17212b", "#5b6977", "#dde3e9", "#c2362f", "#13804f"
plt.rcParams.update({"font.family": "Inter", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 160, "savefig.bbox": "tight"})
money = lambda x: "$0" if abs(x) < 0.5 else ("+" if x >= 0 else "-") + f"${abs(x):,.0f}"
money2 = lambda x: ("+" if x >= 0 else "-") + f"${abs(x):,.2f}"
day = lambda d: f"{pd.Timestamp(d):%B} {pd.Timestamp(d).day}, {pd.Timestamp(d).year}"
ACTIVE = BiasConfig().active()
CFG = AgentConfig()
START_EQ, PLAN = CFG.risk.start_equity, CFG.plan
OLD = os.path.join(ROOT, "reports", "before_retune")
PREFIX = os.path.join(ROOT, "reports", "before_painfix")   # re-tuned agent before the Dec 28 pain-point fix
RT2 = os.path.join(ROOT, "reports", "before_retune2")      # agent after the pain-point fix, before the second re-tune
clock = lambda bod: f"{9 + (30 + 5 * bod) // 60:02d}:{(30 + 5 * bod) % 60:02d}"


def load_replay(period):
    return json.load(open(os.path.join(ROOT, "dashboard", "data", f"{period}.json")))


def _spread_labels(items, gap):
    """items: [(y, text)] -> same with y nudged apart by at least `gap` (data units) so end labels don't overlap."""
    items = sorted(items)
    for k in range(1, len(items)):
        if items[k][0] - items[k - 1][0] < gap:
            items[k] = (items[k - 1][0] + gap, items[k][1])
    return items


def fig_equity(period, d):
    b = pd.DataFrame(d["bars"])
    b["t"] = pd.to_datetime(b.t, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    b = b.groupby(b.t.dt.date).last()           # end-of-day marks
    x = pd.to_datetime(b.index)
    mc = pd.read_csv(os.path.join(ROOT, "reports", f"monte_carlo_equity_{period}.csv"), index_col="date")
    xm = pd.to_datetime(mc.index)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for c in mc.columns:
        ax.plot(xm, mc[c], color=EMO, alpha=.13, lw=.8)
    ax.plot([], [], color=EMO, alpha=.35, lw=2, label="40 runs of the same agent")
    ax.plot(x, b.teq, color=TWIN, lw=2, label="Disciplined twin (same entries, no emotions)")
    ax.plot(x, b["eq"], color=EMO, lw=2.2, label=f"Official run (seed {d['seed']})")
    med = float(mc.iloc[-1].median())
    E0 = d["start_equity"]
    ends = [(b.teq.iloc[-1], f"Twin {money(b.teq.iloc[-1] - E0)}"), (b["eq"].iloc[-1], f"Official {money(b['eq'].iloc[-1] - E0)}"),
            (med, f"Median of 40 {money(med - E0)}")]
    lo, hi = min(mc.min().min(), b.teq.min(), b["eq"].min()), max(mc.max().max(), b.teq.max(), b["eq"].max())
    for y, text in _spread_labels(ends, 0.055 * (hi - lo)):
        ax.annotate(text, (x[-1], y), xytext=(6, 0), textcoords="offset points", color=INK, va="center", fontsize=9)
    ax.axhline(E0, color=MUTED, lw=.8, ls=(0, (3, 3)))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v/1000:.0f}k"))
    if period == "backtest":
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    else:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, -0.1), ncol=3, fontsize=9)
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


def fig_mc():
    runs = pd.read_csv(os.path.join(ROOT, "reports", "monte_carlo_forward.csv"))
    fig, ax = plt.subplots(figsize=(9, 2.9))
    counts, _, _ = ax.hist(runs.avg_per_contract, bins=14, color=EMO, alpha=.85, edgecolor="white", linewidth=2)
    tw = R["periods"]["forward"]["twin"]["avg_per_contract"]; off = R["periods"]["forward"]["emotional"]["avg_per_contract"]
    avg = runs.avg_per_contract.mean()
    peak = counts.max(); ax.set_ylim(0, peak * 1.75)                      # headroom so the labels sit above the bars
    for x, c, ls, lab, yy in ((avg, INK, "-", f"Average of 40 {money(avg)}", 1.62), (off, INK, (0, (2, 2)), f"Official run {money(off)}", 1.40),
                              (tw, TWIN, "-", f"Twin {money(tw)}", 1.18)):
        ax.axvline(x, color=c, lw=1.8, ls=ls)
        ax.annotate(lab, (x, peak * yy), xytext=(5, 0), textcoords="offset points", color=INK, fontsize=9, va="center",
                    bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: ("-" if v < 0 else "") + f"${abs(v):,.0f}"))
    ax.set_ylabel("runs"); ax.grid(axis="x", visible=False)
    ax.set_title("Forward test: average net P&L per contract in 40 runs of the same agent", loc="left", color=INK, fontsize=11)
    f = os.path.join(FIG, "mc_forward.png"); fig.savefig(f); plt.close(fig); return f


def half_label(p):
    s = pd.Timestamp(p["start"])
    return f"H1 '{(s.year + 1) % 100:02d}" if s.month == 12 else f"H2 '{s.year % 100:02d}"


def fig_history():
    ps = H["periods"]
    x = np.arange(len(ps))
    mean = np.array([p["runs"]["per_contract_mean"] for p in ps])
    lo = np.array([p["runs"]["per_contract_p10"] for p in ps]); hi = np.array([p["runs"]["per_contract_p90"] for p in ps])
    fig, ax = plt.subplots(figsize=(9, 3.25))
    groups = [("Never seen before", [i for i, p in enumerate(ps) if p["data"] == "new"], "#eef1f4"),
              ("Backtest", [i for i, p in enumerate(ps) if p["data"] == "backtest"], "#e8eff8"),
              ("Forward", [i for i, p in enumerate(ps) if p["data"] == "forward test"], "#fbeee0")]
    ymax = max(hi.max(), max(p["official"]["avg_per_contract"] for p in ps)) + 25
    for name, idx, color in groups:
        if idx:
            ax.axvspan(min(idx) - .5, max(idx) + .5, color=color, zorder=0, lw=0)
            ax.text((min(idx) + max(idx)) / 2, ymax, name, ha="center", va="bottom", color=MUTED, fontsize=8.5)
    ax.bar(x, mean, width=.6, color=EMO, alpha=.9, zorder=2, label="Average of 40 runs")
    ax.errorbar(x, mean, yerr=[mean - lo, hi - mean], fmt="none", ecolor=MUTED, elinewidth=1, capsize=2.5, zorder=3, label="10th to 90th percentile")
    ax.scatter(x, [p["official"]["avg_per_contract"] for p in ps], color=INK, s=16, zorder=4, label=f"Official run (seed {H['official_seed']})")
    ax.scatter(x, [p["twin"]["avg_per_contract"] for p in ps], marker="D", color=TWIN, s=14, zorder=4, label="Disciplined twin")
    ax.axhline(0, color=MUTED, lw=.8)
    ax.axhline(-100, color=LOSS, lw=.9, ls=(0, (3, 3)))
    ax.annotate("-$100", (len(ps) - .45, -100), xytext=(2, 0), textcoords="offset points", color=LOSS, va="center", fontsize=8.5)
    ax.set_xticks(x, [half_label(p) for p in ps], fontsize=8.5)
    ax.set_xlim(-.6, len(ps) - .4)
    ax.set_ylim(top=ymax + 22)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: ("-" if v < 0 else "") + f"${abs(v):,.0f}"))
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, -0.1), ncol=4, fontsize=9)
    ax.set_title(f"Average net P&L per contract in each six-month period (a fresh ${START_EQ:,.0f} account each)", loc="left", color=INK, fontsize=11)
    f = os.path.join(FIG, "history.png"); fig.savefig(f); plt.close(fig); return f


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


def worst_week_excerpt(d, n=28):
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
    figs = dict(eq_f=fig_equity("forward", fwd), eq_b=fig_equity("backtest", bt), dmg=fig_damage(), abl=fig_ablation(),
                emo=fig_emotions(fwd), mc=fig_mc(), hist=fig_history())
    P = R["periods"]; F, B = P["forward"], P["backtest"]
    fe, ft, be, bt_ = F["emotional"], F["twin"], B["emotional"], B["twin"]
    mcf, mcb = F["monte_carlo"], B["monte_carlo"]
    avg = lambda mc: {k: v["mean"] for k, v in mc.items() if isinstance(v, dict) and "mean" in v}
    fa, ba = avg(mcf), avg(mcb)
    for a, per in ((fa, "forward"), (ba, "backtest")):
        mc_csv = pd.read_csv(os.path.join(ROOT, "reports", f"monte_carlo_{per}.csv"))
        a.update({k: float(mc_csv[k].mean()) for k in a if k in mc_csv})
    t_f = pd.read_csv(os.path.join(ROOT, "reports", "trades_forward_emotional.csv"))
    pf_ = t_f[t_f.reason == "panic"]
    pain_ct = -pf_.net / pf_.qty / (pf_.plan_risk_pts * 50)                  # loss per contract vs the planned stop
    pain_usd = -pf_.net / (pf_.plan_risk_pts * 50 * (pf_.qty - pf_.adds))    # dollar loss vs the planned dollar loss
    assert pain_ct.min() >= PLAN.pain_min_r - 1e-9, pain_ct.min()            # Serac: "double, triple, or much more than planned"
    pain_txt = (f"{pain_ct.min():.1f}-{pain_ct.max():.1f}x per contract in the forward test, {pain_ct.median():.1f}x typical, "
                f"up to {pain_usd.max():.1f}x the planned dollars after averaging down")
    t_pre = pd.read_csv(os.path.join(PREFIX, "trades_forward_emotional.csv")); p_pre = t_pre[t_pre.reason == "panic"]
    pre_below = int((-p_pre.net / p_pre.qty / (p_pre.plan_risk_pts * 50) < 2).sum()); pre_pain = len(p_pre)
    pre_f = pd.read_csv(os.path.join(PREFIX, "monte_carlo_forward.csv")).avg_per_contract.mean()
    pre_mb = pd.read_csv(os.path.join(PREFIX, "monte_carlo_backtest.csv")); pre_b = pre_mb.avg_per_contract.mean()
    t_b = pd.read_csv(os.path.join(ROOT, "reports", "trades_backtest_emotional.csv"))

    def largest_loss_txt(t):   # the official run's largest loss per contract, and why when it came from a gap after holding overnight
        w = t.loc[(t.net / t.qty).idxmin()]; e_t, x_t = pd.Timestamp(w.entry_time), pd.Timestamp(w.exit_time)
        txt = f"The official run's largest loser was {money(w.net / w.qty)} per contract"
        if x_t.normalize() == e_t.normalize():
            return txt + "."
        from trader.data import load_market
        mk = load_market(start=str(e_t.date()), end=str((x_t + pd.Timedelta(days=1)).date()))
        ts = pd.DatetimeIndex(pd.to_datetime(mk.s_ts, utc=True)).tz_convert("America/New_York")
        prev = float(mk.s_close[ts < x_t - pd.Timedelta(minutes=30)][-1]); gap = (prev - float(w.exit)) * int(w.side)
        weekend = e_t.weekday() == 4 and x_t.weekday() in (6, 0)
        side = "long" if w.side > 0 else "short"; way = "below" if w.side > 0 else "above"
        reopen = ts[(ts > e_t.normalize() + pd.Timedelta(hours=17)) & (ts <= x_t)]
        if len(reopen) == 0 or x_t - reopen[0] > pd.Timedelta(minutes=2) or gap <= 0:   # not filled at the reopen after a gap
            added = " it averaged down into," if w.adds > 0 else ""
            when = "the next evening" if x_t.hour >= 17 else "the next day"
            return f"{txt}: a {side}{added} held overnight and dumped at its pain point {when}."
        if weekend:
            return (f"{txt}, on a {side} it held from Friday afternoon over the weekend: the market opened Sunday evening "
                    f"{gap:.0f} points {way} Friday's last price, and its stop filled at the open.")
        return (f"{txt}, on a {side} it held overnight: the market opened {gap:.0f} points {way} the previous session's last price, "
                f"and its stop filled at the open.")
    big_loss_b = largest_loss_txt(t_b)
    start1 = lambda t: 100 * ((t.qty - t.adds) == 1).mean()                  # trades that start with 1 contract
    two_f = t_f[t_f.qty == 2]; two_add_f = int((two_f.adds > 0).sum())
    pf_log = pd.read_csv(os.path.join(ROOT, "reports", "retune_log.csv")); pf_log = pf_log[pf_log["round"] == "painfix"]
    n_pf_checks = len(pf_log) - 1                                            # settings tried after the fix (row 0 = the agent itself)
    rt2_log = pd.read_csv(os.path.join(ROOT, "reports", "retune_log.csv")); rt2_log = rt2_log[rt2_log["round"].str.startswith("retune2")]
    n_rt2 = int((~rt2_log.name.isin(["current", "current (pain-point fix)", "fear0.35 stop0.2 cut0.25"])).sum())   # baselines excluded
    n_rt2_rounds = rt2_log["round"].nunique()
    RR_ = json.load(open(os.path.join(RT2, "results.json"))); RH_ = json.load(open(os.path.join(RT2, "history.json")))
    RC_ = json.load(open(os.path.join(RT2, "calibration.json")))
    rmf, rmb = pd.read_csv(os.path.join(RT2, "monte_carlo_forward.csv")), pd.read_csv(os.path.join(RT2, "monte_carlo_backtest.csv"))
    rF, rB = RR_["periods"]["forward"], RR_["periods"]["backtest"]
    rt2_f, rt2_b = rmf.avg_per_contract.mean(), rmb.avg_per_contract.mean()
    mf = pd.read_csv(os.path.join(ROOT, "reports", "monte_carlo_forward.csv"))
    mb = pd.read_csv(os.path.join(ROOT, "reports", "monte_carlo_backtest.csv"))
    n_mc = len(mf)
    rank_f = int((mf.avg_per_contract < fe["avg_per_contract"]).sum()) + 1
    rank_txt = ("the biggest loss of the 40 runs" if rank_f == 1 else "the mildest of the 40 runs" if rank_f == n_mc else
                f"number {rank_f} of {n_mc} by loss per contract (1 = biggest loss)")
    lose_f = int((mf.net_pnl < 0).sum())
    runs_lose_txt = "every run loses money" if lose_f == n_mc else f"{lose_f} of {n_mc} runs lose money"
    ratio = abs(fe["avg_loss_per_contract"] / fe["avg_win_per_contract"])
    # before / after the Dec 27 re-tune
    OR, OH = json.load(open(os.path.join(OLD, "results.json"))), json.load(open(os.path.join(OLD, "history.json")))
    OC = json.load(open(os.path.join(OLD, "calibration.json")))
    omf, omb = pd.read_csv(os.path.join(OLD, "monte_carlo_forward.csv")), pd.read_csv(os.path.join(OLD, "monte_carlo_backtest.csv"))
    oF, oB = OR["periods"]["forward"], OR["periods"]["backtest"]
    stop_pts = lambda d, p: pd.read_csv(os.path.join(d, f"trades_{p}_emotional.csv")).plan_risk_pts.mean()
    old_stop = (stop_pts(OLD, "backtest") + stop_pts(OLD, "forward")) / 2
    new_stop = (stop_pts(os.path.join(ROOT, "reports"), "backtest") + stop_pts(os.path.join(ROOT, "reports"), "forward")) / 2
    n100 = lambda m: f"{int((m.avg_per_contract <= -100).sum())} of {len(m)}"
    PR_ = json.load(open(os.path.join(PREFIX, "results.json"))); PH_ = json.load(open(os.path.join(PREFIX, "history.json")))
    PC_ = json.load(open(os.path.join(PREFIX, "calibration.json")))
    pmf = pd.read_csv(os.path.join(PREFIX, "monte_carlo_forward.csv")); pmb = pre_mb
    pF, pB = PR_["periods"]["forward"], PR_["periods"]["backtest"]
    V = [(omf, omb, oF, oB, OC, OH), (pmf, pmb, pF, pB, PC_, PH_), (rmf, rmb, rF, rB, RC_, RH_),
         (mf, mb, {"emotional": fe, "twin": ft}, {"emotional": be, "twin": bt_}, CAL, H)]
    ba_rows = [
        ["Forward: average of 40 runs"] + [money2(v[0].avg_per_contract.mean()) for v in V],
        ["Forward: runs losing $100+"] + [n100(v[0]) for v in V],
        ["Forward: official run"] + [money2(v[2]["emotional"]["avg_per_contract"]) for v in V],
        ["Forward: profit factor (40 runs)"] + [f"{v[0].profit_factor.mean():.2f}" for v in V],
        ["Backtest: average of 40 runs"] + [money2(v[1].avg_per_contract.mean()) for v in V],
        ["Backtest: runs losing $100+"] + [n100(v[1]) for v in V],
        ["Backtest: official run"] + [money2(v[3]["emotional"]["avg_per_contract"]) for v in V],
        ["Official seed (picked on the backtest)"] + [str(v[4]["seed"]) for v in V],
        ["Twin: forward / backtest"] + [f"{money2(v[2]['twin']['avg_per_contract'])} / {money2(v[3]['twin']['avg_per_contract'])}" for v in V],
        ["Seven years, all 14 periods"] + [money2(v[5]["all_periods"]["pooled_per_contract"]) for v in V],
        ["3.5 years never used"] + [money2(v[5]["new_data"]["pooled_per_contract"]) for v in V],
        ["Forward: trades with 1 contract"] + [f"{v[0].pct_trades_one_contract.mean():.0f}%" for v in V],
        ["Forward: contracts per session"] + [f"{v[0].contracts_per_day.mean():.2f}" for v in V],
    ]
    new_f = H["new_data"]["pooled_per_contract"]
    new_txt = (f"makes {money2(new_f)}" if new_f > 0 else f"loses {money2(new_f)}")
    new_tail = (", so its losses come from the recent markets, the ones it was built and tuned on"
                if new_f > OH["new_data"]["pooled_per_contract"] and new_f > H["all_periods"]["pooled_per_contract"] else "")
    d0, d1, wk, excerpt = worst_week_excerpt(fwd)
    okf, nf = compliance(fwd); okb, nb = compliance(bt)
    rel = lambda f: os.path.relpath(f, os.path.join(ROOT, "reports"))
    head = ["Period / agent", "Net P&L", "Avg net P&L per contract", "Profit factor", "Win %", "Peak-to-valley", "Contracts / session",
            "Contracts / traded day", "Trades with 1 contract", "Daily P&L mean", "Daily P&L std"]

    def row(name, s):
        return [name, money(s["net_pnl"]), money2(s["avg_per_contract"]), f"{s['profit_factor']:.2f}", f"{100*s['win_rate']:.1f}%", f"${s['max_drawdown']:,.0f}",
                f"{s['contracts_per_day']:.2f}", f"{s['contracts_per_traded_day']:.2f}", f"{s['pct_trades_one_contract']:.0f}%",
                money(s["daily_pnl_mean"]), f"${s['daily_pnl_std']:,.0f}"]
    MECH = {k: v.format(PLAN=PLAN) for k, v in {
        "loss_aversion": "When price touches its stop it usually drags it another 1R on the spot, as often as it likes; it pulls stops, averages down into the loser (the usual reason for a 2nd contract), holds losers overnight, then dumps the trade at its pain point (set at {PLAN.pain_min_r:g}-{PLAN.pain_max_r:g}x the planned risk; the more afraid, the closer to {PLAN.pain_min_r:g}x, never below it)",
        "disposition": "Once a trade is +{PLAN.cut_min_r:g}R it grabs the profit early, more often when afraid, after losses, or when the trade gives back gains",
        "revenge": "Right after a loss it trades again with no setup, sometimes doubled; after a pain exit it usually jumps the other way",
        "overconfidence": "After a winning streak it takes an extra trade, sometimes adds a contract, and near the target it pushes the target further away",
        "risk_escalation": "Deep in a drawdown it occasionally adds a contract to make it back faster",
    }.items()}
    bias_rows = "\n".join(
        f"| {BIAS_LABELS[k]} | {MECH[k]} | {be['bias_counts'].get(k, 0)} / {fe['bias_counts'].get(k, 0)} | "
        f"{money(-B['ablation'][k]['cost'])} / {money(-F['ablation'][k]['cost'])} |" for k in ACTIVE)
    costly = ", ".join(f"{BIAS_LABELS[k]} ({money(-F['ablation'][k]['cost'])})" for k in ACTIVE if F["ablation"][k]["cost"] > 0) or "none"
    paid = ", ".join(f"{BIAS_LABELS[k]} ({money(-F['ablation'][k]['cost'])})" for k in ACTIVE if F["ablation"][k]["cost"] <= 0)
    paid_txt = (f" Habits that happened to pay: {paid}. A habit that sometimes pays, like a held loser coming back, is how beginners get hooked on it."
                if paid else " None of them paid on average, though a held loser that comes back or a revenge trade that wins pays on the day, which is how beginners get hooked.")
    HA, HN = H["all_periods"], H["new_data"]
    emo_total = sum(p["runs"]["net_mean"] for p in H["periods"]); twin_total = sum(p["twin"]["net_pnl"] for p in H["periods"])
    DL = {"new": "New", "partly new": "Partly new", "first file": "First file", "backtest": "Backtest", "forward test": "Forward test"}
    hist_rows = [[f"{pd.Timestamp(p['start']):%b '%y} to {pd.Timestamp(p['end']):%b '%y}", DL[p["data"]], money(p["runs"]["per_contract_mean"]),
                  f"{p['runs']['pct_losing']:.0f}%", money(p["official"]["avg_per_contract"]), money(p["twin"]["avg_per_contract"])] for p in H["periods"]]
    worst = min(H["periods"], key=lambda p: p["runs"]["per_contract_mean"])
    paying = [p for p in H["periods"] if p["runs"]["net_mean"] > 0]
    fwd_h = [p for p in H["periods"] if p["data"] == "forward test"][0]
    worst_txt = (f"the worst period in the file is {half_label(worst)} ({money2(worst['runs']['per_contract_mean'])} per contract)"
                 + (", which is the forward test" if worst is fwd_h else f"; the forward test is next ({money2(fwd_h['runs']['per_contract_mean'])})"
                    if sorted(H["periods"], key=lambda p: p["runs"]["per_contract_mean"])[1] is fwd_h else ""))
    paying_txt = (f"The average run made money in {len(paying)} periods ({', '.join(half_label(p) for p in paying)})" if paying
                  else "The average run lost money in every period")
    e_pc, t_pc = HA["pooled_per_contract"], HA["twin_pooled_per_contract"]
    if emo_total < twin_total and e_pc < t_pc:
        twin_txt = (f"over all 7 years it loses ${-emo_total:,.0f} in total against the twin's ${-twin_total:,.0f}, and more per contract too "
                    f"({money2(e_pc)} against the twin's {money2(t_pc)}).")
    elif emo_total < twin_total:
        twin_txt = (f"over all 7 years it loses ${-emo_total:,.0f} in total against the twin's ${-twin_total:,.0f}. It spreads that loss over more "
                    f"contracts, so per contract the twin loses more ({money2(t_pc)} against the agent's {money2(e_pc)}).")
    else:
        twin_txt = (f"over all 7 years it loses ${-emo_total:,.0f} in total against the twin's ${-twin_total:,.0f} "
                    f"({money2(e_pc)} per contract against the twin's {money2(t_pc)}).")
    deg = DEG["effect"]
    dg_f, dg_b = deg["forward_emotional"]["trades_touching_degraded_dates"], deg["backtest_emotional"]["trades_touching_degraded_dates"]
    deg_txt = ("no trade in either test falls on them" if dg_f == 0 and dg_b == 0 else
               f"{dg_f} of {fe['trades']} forward-test and {dg_b} of {be['trades']} backtest trades fall on them "
               f"(backtest {money2(deg['backtest_emotional']['per_contract_all'])} per contract with them, "
               f"{money2(deg['backtest_emotional']['per_contract_without'])} without)")
    deg = DEG["effect"]
    n_runs = sum(p["runs"]["n"] for p in H["periods"])
    md = f"""# TILT: an AI trader that makes human mistakes

**Challenge:** an agent that trades E-mini S&P 500 futures (ES) like a young, inexperienced day trader; backtest 1.5 years, then forward-test the last 6 months with no optimization.
**Data:** Serac's up-to-date Databento GLBX.MDP3 ES file, {day(DATA['first_bar'][:10])} to {day(F['end'])}: {DATA['front_month_1s_bars'] / 1e6:.1f} million one-second bars of the front-month contract, back-adjusted, built from the raw download and checked row by row (see Method).
**Account:** ${START_EQ:,.0f} simulated (no run goes below zero), ES at $50 per point. **No commission and no slippage** (Serac applies costs on their side).

**Rules applied (Serac's Nov 3 email plus Tyson's Dec 20 changes):**

* One simple, always-consistent entry rule. No switching to other systems and no chasing moves.
* Every trade starts with a 7-12 point stop and target; after entry the agent can drag either one as far as it likes. Checked: {okb}/{nb} backtest and {okf}/{nf} forward entries start inside 7-12 points.
* When the pain gets too high it dumps the trade at its pain point, never less than double the planned loss ({pain_txt}), then often jumps back in with no signal, usually the other way.
* Up to 2 contracts at a time, usually 1: {start1(t_f):.0f}% of forward and {start1(t_b):.0f}% of backtest trades start with 1; the second contract mostly comes from averaging down into a loser. Counting those adds, {fe['pct_trades_one_contract']:.0f}% of forward and {be['pct_trades_one_contract']:.0f}% of backtest trades stay at 1. Never more than {max(be['max_contracts_held'], fe['max_contracts_held'])}.
* No daily loss limit, no drawdown restriction, no days off.
* Backtest {day(B['start'])} to {day(B['end'])}; forward test {day(F['start'])} to {day(F['end'])}. The agent was re-tuned twice on the backtest only (December 27 and 28), and on December 28 its pain point was fixed to match Serac's rule (section 2).

## 1. Results

{table([row("Forward: official run", fe), row("Forward: average of 40 runs", fa), row("Forward: disciplined twin", ft),
        row("Backtest: official run", be), row("Backtest: average of 40 runs", ba), row("Backtest: disciplined twin", bt_)], head)}

The disciplined twin takes the same entries with no emotions: fixed 7-12 point stop and target, always 1 contract. "Average of 40 runs" averages each figure over 40 runs of the same agent with different random choices.

* **Forward test, 40 runs of the same agent:** {runs_lose_txt}. The average loss is **{money2(fa['avg_per_contract'])} per contract** (median {money2(mcf['avg_per_contract']['median'])}; 10th to 90th percentile {money2(mcf['avg_per_contract']['p10'])} to {money2(mcf['avg_per_contract']['p90'])}), and {mcf['pct_runs_100_or_more_per_contract']:.0f}% of the runs lose $100 or more per contract.
* **Forward test, official run:** {money(fe['net_pnl'])} net, **{money2(fe['avg_per_contract'])} per contract**, profit factor **{fe['profit_factor']:.2f}**. Average winner {money(fe['avg_win_per_contract'])} per contract, average loser {money(fe['avg_loss_per_contract'])}, largest loser {money(fe['largest_loss_per_contract'])} per contract. The official run was picked on the backtest before the forward test (the most typical of 40 backtest runs) and was not changed afterwards. In the forward test it is {rank_txt}. A run's luck does not carry over from one period to the next, so the 40-run average is the better guide to what the agent does.
* **Backtest:** official run {money2(be['avg_per_contract'])} per contract, profit factor {be['profit_factor']:.2f}; average of 40 runs {money2(ba['avg_per_contract'])} per contract; {100 - mcb['pct_profitable']:.0f}% of runs lose money. {big_loss_b}
* **The beginner signature:** it wins {100*fe['win_rate']:.0f}% of trades and still loses, because the average loser is {ratio:.1f} times the average winner. It cuts winners early ({fe['exit_reasons'].get('cut_winner', 0)} forward trades in the official run), drags stops, averages down, and dumps losers at the point of maximum pain ({fe['exit_reasons'].get('panic', 0)} trades).

![Forward equity]({rel(figs['eq_f'])})

![Backtest equity]({rel(figs['eq_b'])})

## 2. Re-tuning on the backtest (twice), and the pain-point fix

The first run on the 7-year data used the agent exactly as submitted. Afterwards it was re-tuned on December 27, on the backtest window only. The tuning script never loads the forward window. It splits the backtest into two 9-month halves, uses its own random seeds (1000 and up, never the 40 evaluation seeds), and keeps a change only if it makes both halves lose more. It tried 67 settings (`reports/retune_log.csv`) and kept four. The strength of every emotion is unchanged.

On December 28 an audit against Serac's rules found that fear could pull the pain point below double the planned loss: in the re-tuned agent's forward test, {pre_below} of its {pre_pain} pain exits lost less than double the planned loss per contract. Serac's email says the agent exits \"with double, triple, or much more than planned\", so the pain point now never falls below 2x. Nothing else changed. Before this fix the re-tuned agent averaged {money2(pre_f)} per contract in the forward test and {money2(pre_b)} in the backtest; after it, {money2(rt2_f)} and {money2(rt2_b)}. The fix lowered the backtest loss: the agent held losers further, so more of them came back (over the same 40 backtest runs the win rate rose from {100*pre_mb.win_rate.mean():.0f}% to {100*rmb.win_rate.mean():.0f}%), while the losers it did dump were bigger (average loser {money(pre_mb.avg_loss_per_contract.mean())} before, {money(rmb.avg_loss_per_contract.mean())} after, per contract). The tuning harness then tried {n_pf_checks} more settings on the backtest only (same log, round \"painfix\"); none made both halves lose more.

That left the backtest at {money2(rt2_b)} per contract, short of the $100 target, so later on December 28 the agent was re-tuned a second time, again on the backtest only. The harness now also scores the whole backtest as one account, the way the official numbers are computed, and still keeps a change only if both halves lose more. It tried {n_rt2} more settings in {n_rt2_rounds} rounds on fresh seeds (1300 to 1899): single changes, combinations, a check on 80 new seeds, a 200-seed test of every combination of the three changes that held up, and a final check on 200 more seeds (rounds \"retune2\" in the log). Three changes were kept: the more afraid the trader is, the closer its pain point now sits to double the planned loss (exactly double at full fear, never below), the initial stop is a little tighter, and winners are cut from +{PLAN.cut_min_r:g}R instead of +0.25R. Break-even exits, smaller targets, fewer adds, a third plan trade a day and more same-direction revenge trades were tried and dropped, because each made at least one half lose less.

On the backtest the average loss grew from {money2(rt2_b)} to {money2(mb.avg_per_contract.mean())} per contract. In the forward test, run for the fourth time after this change, it went the other way, from {money2(rt2_f)} to {money2(mf.avg_per_contract.mean())}, and on the 3.5 years never used to build or tune the agent it moved from {money2(RH_['new_data']['pooled_per_contract'])} to {money2(new_f)}. Tuning made the period it was tuned on lose more without doing the same elsewhere, so the backtest figure should be read as tuned and the forward test as the fairer measure.

| Setting | First version | Final agent (changed in) |
|---|---|---|
| Entry window | 09:45 to 12:00 ET | {clock(PLAN.fade_bod_min)} to {clock(PLAN.fade_bod_max)} ET (first re-tune) |
| Initial stop, x daily range | 0.15x ({old_stop:.1f} points on average) | {PLAN.stop_datr:.2f}x ({new_stop:.1f} points), 7-12 points (0.20x, then {PLAN.stop_datr:.2f}x) |
| Chance of dragging the stop | 0.45 | {PLAN.drag_base:.2f} (first re-tune) |
| Tendency to average down | 0.60 | {PLAN.add_p:.2f} (first re-tune) |
| Pain point, x planned loss | 1.8-3.4x, down to about 1.2x when afraid | {PLAN.pain_min_r:g}-{PLAN.pain_max_r:g}x, never below {PLAN.pain_min_r:g}x (fix), exactly {PLAN.pain_min_r:g}x at peak fear (second re-tune) |
| Cuts winners from | +0.25R | +{PLAN.cut_min_r:g}R (second re-tune) |
| Simulated account | $50,000 | ${START_EQ:,.0f}, so no run goes below zero; stress still peaks at a $7,500 drawdown |

Per contract unless noted:

{table(ba_rows, ["", "First version", "First re-tune (Dec 27)", "Pain-point fix (Dec 28)", "Second re-tune: final (Dec 28)"])}

**What to keep in mind:** the forward test is not fully blind. The forward result on these dates was known before each change: the first agent's before the first re-tune, the re-tuned agent's before the pain-point fix, and the fixed agent's before the second re-tune, so the forward window has now been run four times. Both re-tunes used only backtest data, and the official run was picked on the backtest by the same rule each time, but the forward numbers should be read with that in mind. The fairest check is the 3.5 years that were never used to build or tune the agent: there the final agent {new_txt} per contract, against {money2(OH['new_data']['pooled_per_contract'])} for the first version{new_tail}.

## 3. Seven years of data

Serac's new file starts in December 2019, so the same agent (same settings, same official seed) also traded every six-month period of the file, each as a fresh ${START_EQ:,.0f} account, with 40 runs per period and the disciplined twin alongside.

![Seven years]({rel(figs['hist'])})

Per contract, by six-month period:

{table(hist_rows, ["Six months", "Data", "Average of 40 runs", "Runs losing", "Official run", "Twin"])}

*Data:* New = before Serac's first file, never used to build or tune the agent. First file = in Serac's first 3-year file, parts of which were used while building the agent. Backtest = the official backtest, also used for both re-tunes. Forward test = the official forward window.

* **Over all 14 periods** the agent loses **{money2(HA['pooled_per_contract'])} per contract** ({n_runs} runs pooled); {HA['pct_runs_losing']:.0f}% of runs lose money, and the average run loses in {HA['periods_where_average_run_loses']} of the 14 periods.
* **On the 3.5 years it had never seen** (December 2019 to June 2023): {money2(HN['pooled_per_contract'])} per contract, and the average run loses in {HN['periods_where_average_run_loses']} of {HN['periods']} periods.
* **The losses depend on the market.** Top and bottom picking pays when stretched moves snap back and loses when they keep running. {paying_txt}; {worst_txt}.
* **Emotions versus discipline:** the average emotional run loses more than the twin in {HA['periods_emotional_worse_than_twin']} of the 14 periods, and {twin_txt} The habits turn the loss into many small wins and a few huge losses.

## 4. What the agent is

A decision-making loop, not a chatbot. Every 5 minutes it perceives the market and its account, updates its emotional state, decides, and trades a simulated account; orders fill on the 1-second tape. Every decision is logged with the trader's thought, confidence, emotions and the habits involved.

**The entry (one rule, every day):** top and bottom picking early in the session. Between {clock(PLAN.fade_bod_min)} and {clock(PLAN.fade_bod_max)} ET, when price is stretched more than {PLAN.fade_z:g}x the daily range from VWAP and prints a new high (or low) of the day, it sells (or buys), expecting a snap back. At most {PLAN.max_plan_trades_per_day} plan trades a day. The stop is {PLAN.stop_datr:.2f}x the daily range and the target {PLAN.target_r:g}x the stop, both clipped to 7-12 points.

**The mind:** confidence, fear, greed, tilt, hope (denial) and drawdown stress, each 0 to 1, rising and falling with wins, losses and drawdowns. A loser that comes back strengthens a habit variable, which makes the next stop drag more likely.

**The habits:**

| Habit | What the agent does | Fired (backtest / forward, official runs) | Average $ effect over 40 runs (backtest / forward) |
|---|---|---|---|
{bias_rows}

Chasing moves (FOMO) and switching systems exist in the code but are switched off, because Serac asks for one consistent entry signal.

**The inner voice:** a template engine writes each thought from the event, prices, P&L and emotional state, so runs are reproducible. With an Anthropic API key, `--claude` lets Claude voice the thoughts in the live demo.

## 5. Where the money went

![Damage ledger]({rel(figs['dmg'])})

![Ablation]({rel(figs['abl'])})

The ablation switches one habit off at a time across 40 runs. In the forward test, habits that cost money on average: {costly}.{paid_txt}

**Why the loss per contract is where it is:** the entry sets the baseline. The twin takes the same entries with no emotions and loses {money2(ft['avg_per_contract'])} per contract in the forward test ({money2(bt_['avg_per_contract'])} in the backtest, {money2(HA['twin_pooled_per_contract'])} over the 7 years). The habits add the rest: switching all of them off would cut the average forward loss by ${F['ablation']['ALL']['cost']:,.0f}, and holding losers (dragging stops, averaging down, then dumping at the pain point) is the biggest part. Averaging down is also where most second contracts come from, so the biggest positions sit in the worst trades.

![Monte Carlo]({rel(figs['mc'])})

![Emotions]({rel(figs['emo'])})

## 6. Anatomy of the worst week ({d0} to {d1}, {money(wk)})

From the forward-test decision log of the official run:

| Time (ET) | What the trader thought / did | Confidence | Habits |
|---|---|---|---|
{chr(10).join(excerpt)}

## 7. Method

1. **Data.** Serac's 7-year Databento download (GLBX.MDP3, ohlcv-1s, ES.FUT: every contract and calendar spread, {DATA['raw_records']:,} records; the file matches the SHA-256 in Databento's manifest). The front-month series is built from that raw file: {DATA['front_month_1s_bars']:,} one-second bars, {len(DATA['contracts'])} contracts, {DATA['rolls']} rolls at 16:00 Chicago on the Thursday 8 days before expiration, back-adjusted additively so rolls create no fake P&L. It matches the cleaned continuous file in the same folder row for row and matches Serac's first 3-year file on all 33,749,641 bars they share (back-adjusted prices are exactly 63.00 points higher because of the December 2026 roll). Rerunning the agent as first submitted on the old windows with the new data reproduces all 1,371 submitted trades exactly. Databento marks 22 dates as degraded; their trading hours are complete, and {deg_txt}.
2. **Execution.** Decisions at 5-minute bar closes; market orders fill on the next second's first trade; stops fill at the worse of the stop and the triggering second's open; targets fill on touch; stops win same-second ties. Zero slippage and commission.
3. **Tuning.** The entry, the sizing and every emotional parameter were first chosen on the earlier backtest window (October 2024 to April 2026). On December 27 four plan settings were re-tuned on the new backtest only (section 2): `scripts/retune.py` never loads the forward window, tests each change on the backtest's two 9-month halves with seeds 1000 and up, and keeps it only if both halves agree. On December 28 the pain point was fixed so that it never falls below double the planned loss (Serac's rule), and three more settings were then re-tuned the same way, with fresh seeds (1300 to 1899) and the whole backtest also scored as one account. The official run is picked by the same rule as before, on the backtest only: of 40 backtest runs, the one closest to the median on both P&L and drawdown (seed {CAL['seed']}). The forward test was then run with the final agent, and nothing that affects its trades has changed since (the forward window had also been run before each earlier change; see section 2).
4. **Live equivalence.** Streaming the data second by second through the live runner reproduces the backtest trade for trade.
5. **Caveats.** The forward test is not fully blind: its result was known before each of the three changes (section 2). Four of the six forward-test months (June 26 to October 26, 2026) were also part of the previous forward test on Serac's first file. December 2019 to June 2023 was never used to build or tune the agent. The pain-point fix brings the agent in line with Serac's rule. The results of the first version are kept in `reports/before_retune/`, those of the re-tuned agent before the fix in `reports/before_painfix/`, and those of the fixed agent before the second re-tune in `reports/before_retune2/`.

## 8. Reproduce

```
pip install -r requirements.txt
python scripts/build_data.py --dbn glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst   # Serac's 7-year file
python scripts/retune.py '{{"name": "current"}}' --full   # tuning harness: backtest only
python scripts/calibrate.py        # official seed, backtest only
python scripts/run_all.py          # backtest + forward + 40-run Monte Carlo + ablation
python scripts/run_history.py      # every six-month period of the 7 years
python scripts/check_degraded.py   # trades on Databento's degraded dates
python scripts/make_report.py      # this report
python scripts/make_submission.py  # stats, equity curves, trade logs, daily P&L for Serac
python scripts/serve_live.py --feed replay --start {F['start']} --speed 60   # live demo
```
"""
    open(os.path.join(ROOT, "reports", "REPORT.md"), "w").write(md)
    # HTML -> PDF via headless Chromium
    import markdown
    body = markdown.markdown(md, extensions=["tables", "fenced_code"])
    import re   # keep short tables on one page; long ones (the decision log) may split between rows
    body = re.sub(r"<table>.*?</table>", lambda m: m.group(0).replace("<table>", '<table style="break-inside: avoid">', 1)
                  if m.group(0).count("<tr>") <= 16 else m.group(0), body, flags=re.S)
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>TILT report</title><style>
    @page {{ size: Letter; margin: 16mm 15mm; }}
    body {{ font-family: Inter, system-ui, sans-serif; color: {INK}; font-size: 10.2pt; line-height: 1.45; }}
    h1 {{ font-size: 21pt; margin: 0 0 6px; }} h2 {{ font-size: 13.5pt; margin: 20px 0 6px; border-bottom: 1px solid {GRID}; padding-bottom: 3px; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 8.4pt; margin: 6px 0 10px; }}
    th, td {{ border-bottom: 1px solid {GRID}; padding: 3px 5px; text-align: left; vertical-align: top; }}
    th {{ color: {MUTED}; font-weight: 600; }}
    img {{ width: 100%; margin: 4px 0 8px; }} code, pre {{ font-family: "DejaVu Sans Mono", monospace; font-size: 8.5pt; }}
    pre {{ background: #f1f4f7; padding: 8px; border-radius: 4px; white-space: pre-wrap; }}
    p, li {{ max-width: 100%; }} h2, h3, p:has(+ table) {{ break-after: avoid; page-break-after: avoid; }} pre, tr {{ break-inside: avoid; }} </style></head><body>{body}</body></html>"""
    hp = os.path.join(ROOT, "reports", "REPORT.html")
    open(hp, "w").write(html)
    js = f"""const {{ chromium }} = require('playwright');
(async () => {{ const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{hp}'); await p.waitForTimeout(500);
  await p.pdf({{ path: '{os.path.join(ROOT, "reports", "REPORT.pdf")}', format: 'Letter', printBackground: true }});
  await b.close(); }})();"""
    jf = os.path.join(ROOT, "reports", ".pdf.js"); open(jf, "w").write(js)
    subprocess.run(["node", jf], check=True); os.remove(jf)
    print("wrote reports/REPORT.md, REPORT.html, REPORT.pdf")


if __name__ == "__main__":
    main()
