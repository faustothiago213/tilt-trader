"""Build the report: figures (reports/figures/*.png), REPORT.md and REPORT.pdf.

Run after scripts/run_all.py.
"""
import os, sys, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import PercentFormatter

from trader.config import AgentConfig, BiasConfig, LearnConfig, BIAS_LABELS
from trader.learner import HABITS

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
OLD = os.path.join(ROOT, "reports", "before_retune")       # first version (Dec 26)
RULES = os.path.join(ROOT, "reports", "before_learning")   # final rules version (Dec 28): hand-set habit chances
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



LEARN_SHOW = [("drag0", "Drags its stop at the first touch"), ("cut", "Grabs a small profit early"),
              ("rev_flip1", "Flips the other way after a pain exit"), ("overnight", "Holds a losing day trade overnight"),
              ("add", "Averages down on a loser"), ("size", "Doubles up to 2 contracts")]


def fig_learning(lc, start):
    """Chance of giving in at a calm moment, day by day: 40-run average, 10th-90th percentile, official run."""
    fig, axes = plt.subplots(2, 3, figsize=(9.6, 4.9), sharex=True, sharey=True)
    fwd0 = pd.Timestamp(R["periods"]["forward"]["start"])
    for ax, (k, title) in zip(axes.flat, LEARN_SHOW):
        d = lc[lc.habit == k].copy()
        d["date"] = pd.to_datetime(d.date)
        d = d.sort_values("date")
        x = pd.DatetimeIndex([d.date.iloc[0] - pd.Timedelta(days=1)]).append(pd.DatetimeIndex(d.date))
        m, lo, hi, off = (np.r_[start[k], d[c].to_numpy(float)] for c in ("mean", "p10", "p90", "official"))
        ax.axvspan(fwd0, x[-1], color="#e9edf2", zorder=0, lw=0)
        ax.fill_between(x, lo, hi, color=EMO, alpha=.2, lw=0)
        ax.plot(x, m, color=EMO, lw=1.9)
        ax.plot(x, off, color=INK, lw=.8, alpha=.85)
        ax.set_title(title, loc="left", fontsize=9.3, color=INK)
        ax.set_ylim(0, 1.02)
        ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.tick_params(labelsize=8)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    fig.legend([Line2D([], [], color=EMO, lw=2), Patch(color=EMO, alpha=.2), Line2D([], [], color=INK, lw=.9), Patch(color="#e9edf2")],
               ["Average of 40 runs", "10th to 90th percentile", f"Official run (seed {R['official_seed']})", "Forward test"],
               frameon=False, ncol=4, fontsize=8.5, loc="lower left", bbox_to_anchor=(0.01, -0.02))
    fig.subplots_adjust(top=0.86, bottom=0.14, hspace=0.38, wspace=0.12)
    fig.suptitle("What it learned: chance of giving in at a calm moment, from its first day to the end of the forward test", x=0.01, ha="left",
                 color=INK, fontsize=11)
    f = os.path.join(FIG, "learning.png"); fig.savefig(f); plt.close(fig); return f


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


def mc_avg(csv):
    m = pd.read_csv(csv)
    return {k: float(m[k].mean()) for k in m.columns if k != "seed"}


def main():
    fwd, bt = load_replay("forward"), load_replay("backtest")
    lc = pd.read_csv(os.path.join(ROOT, "reports", "learning_curves.csv"))
    figs = dict(eq_f=fig_equity("forward", fwd), eq_b=fig_equity("backtest", bt), dmg=fig_damage(), abl=fig_ablation(),
                emo=fig_emotions(fwd), mc=fig_mc(), hist=fig_history(), learn=fig_learning(lc, bt["learn_start"]))
    P = R["periods"]; F, B = P["forward"], P["backtest"]
    fe, ft, be, bt_ = F["emotional"], F["twin"], B["emotional"], B["twin"]
    mcf, mcb = F["monte_carlo"], B["monte_carlo"]
    fa = mc_avg(os.path.join(ROOT, "reports", "monte_carlo_forward.csv"))
    ba = mc_avg(os.path.join(ROOT, "reports", "monte_carlo_backtest.csv"))
    fz = mc_avg(os.path.join(ROOT, "reports", "monte_carlo_forward_frozen.csv"))
    mfz = F["monte_carlo_frozen"]
    t_f = pd.read_csv(os.path.join(ROOT, "reports", "trades_forward_emotional.csv"))
    t_b = pd.read_csv(os.path.join(ROOT, "reports", "trades_backtest_emotional.csv"))
    pf_ = t_f[t_f.reason == "panic"]
    pain_ct = -pf_.net / pf_.qty / (pf_.plan_risk_pts * 50)                  # loss per contract vs the planned stop
    pain_usd = -pf_.net / (pf_.plan_risk_pts * 50 * (pf_.qty - pf_.adds))    # dollar loss vs the planned dollar loss
    pb_ = t_b[t_b.reason == "panic"]
    pain_b = -pb_.net / pb_.qty / (pb_.plan_risk_pts * 50)
    assert min(pain_ct.min(), pain_b.min()) >= PLAN.pain_min_r - 1e-9      # Serac: "double, triple, or much more than planned"
    pain_txt = (f"{pain_ct.min():.1f}-{pain_ct.max():.1f}x per contract in the forward test, {pain_ct.median():.1f}x typical"
                + (f", up to {pain_usd.max():.1f}x the planned dollars after averaging down" if pain_usd.max() > pain_ct.max() + 0.05 else ""))
    GF, GB = F["gave_in_40_runs"], B["gave_in_40_runs"]
    pct = lambda g, k: 100 * g[k]["gave_in"] / max(1, g[k]["on_offer"])
    felt = lambda g, k: 100 * g[k]["felt_right"] / max(1, g[k]["lessons"])
    after_pain_back = pct(GF, "rev_flip1") + pct(GF, "rev_same1")
    after_loss_back = pct(GF, "rev_flip0") + pct(GF, "rev_same0")

    def largest_loss_txt(t):   # the official run's largest loss per contract, and why when it came from a gap after holding overnight
        w = t.loc[(t.net / t.qty).idxmin()]; e_t, x_t = pd.Timestamp(w.entry_time), pd.Timestamp(w.exit_time)
        txt = f"The official run's largest loser was {money(w.net / w.qty)} per contract"
        if x_t.normalize() == e_t.normalize():
            if w.reason == "stop" and w.stop_moves > 0:
                moved = "once" if w.stop_moves == 1 else "twice" if w.stop_moves == 2 else f"{int(w.stop_moves)} times"
                return f"{txt}: it dragged its stop {moved} and was stopped out at {abs(w.r):.1f}x the planned loss."
            return txt + (f", dumped at its pain point ({abs(w.r):.1f}x the planned loss)." if w.reason == "panic" else ".")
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
    import ast
    no_habit = lambda t: 100 * t.tags.map(lambda s: len(ast.literal_eval(s)) == 0 if isinstance(s, str) else True).mean()
    two_f = t_f[t_f.qty == 2]; two_add_f = int((two_f.adds > 0).sum()); two_size_f = len(two_f) - two_add_f
    mf = pd.read_csv(os.path.join(ROOT, "reports", "monte_carlo_forward.csv"))
    mb = pd.read_csv(os.path.join(ROOT, "reports", "monte_carlo_backtest.csv"))
    n_mc = len(mf)
    rank_f = int((mf.avg_per_contract < fe["avg_per_contract"]).sum()) + 1
    rank_txt = ("the biggest loss of the 40 runs" if rank_f == 1 else "the mildest of the 40 runs" if rank_f == n_mc else
                f"number {rank_f} of {n_mc} by loss per contract (1 = biggest loss)")
    lose_f = int((mf.net_pnl < 0).sum())
    runs_lose_txt = "every run loses money" if lose_f == n_mc else f"{lose_f} of {n_mc} runs lose money"
    ratio = abs(fe["avg_loss_per_contract"] / fe["avg_win_per_contract"])
    n100 = lambda m: f"{int((m.avg_per_contract <= -100).sum())} of {len(m)}"
    # tuning log (backtest only)
    tl = pd.read_csv(os.path.join(ROOT, "reports", "tune_learning_log.csv"))
    tl["round"] = tl["round"].astype(str)
    nseeds = lambda r: int(r.split("-")[1]) - int(r.split("-")[0]) + 1
    tuned = tl[tl["round"] != "8"]
    n_set, n_runs_tune = len(tuned), int(sum(nseeds(r) for r in tuned.seeds))
    fin = tl[(tl["round"] == "7") & (tl.name == "f")].iloc[0]
    fin6 = tl[(tl["round"] == "6") & tl.name.str.startswith("f ")].iloc[0]
    st0 = tl[tl["round"] == "8"].iloc[0]
    L0, LC = LearnConfig(present_bias=0.7, discipline=2.0, temperature=2.0, mood=3.0, capitulation=3.0, attention_cut=0.5), LearnConfig()
    # versions: first version, final rules version, learning version
    def version(d):
        r = json.load(open(os.path.join(d, "results.json"))); h = json.load(open(os.path.join(d, "history.json")))
        c = json.load(open(os.path.join(d, "calibration.json")))
        return (pd.read_csv(os.path.join(d, "monte_carlo_forward.csv")), pd.read_csv(os.path.join(d, "monte_carlo_backtest.csv")),
                r["periods"]["forward"], r["periods"]["backtest"], c, h)
    V = [version(OLD), version(RULES), version(os.path.join(ROOT, "reports"))]
    RH = V[1][5]
    ba_rows = [
        ["How often it gives in to each habit", "Set by hand", "Set by hand", "Learned from its own trades"],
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
        "loss_aversion": "When price touches its stop it can drag the stop 1R further, again and again, or pull it off; it can average down and hold a losing day trade overnight. When the loss reaches its pain point ({PLAN.pain_min_r:g}-{PLAN.pain_max_r:g}x the planned risk, closer to {PLAN.pain_min_r:g}x the more afraid it is, never below) it dumps the trade",
        "disposition": "Once a trade is +{PLAN.cut_min_r:g}R it can grab the profit before the target; fear, a losing streak and a trade giving back gains push it to",
        "revenge": "Right after a loss it can jump back in with no setup, the same way or the other way; after a pain exit the urge to flip is stronger",
        "overconfidence": "On a hot streak it can push the target further away, take a third trade the plan doesn't allow, or double up to 2 contracts",
        "risk_escalation": "Red on the day and deep in a drawdown, it can double up to make the money back faster",
    }.items()}
    bias_rows = "\n".join(
        f"| {BIAS_LABELS[k]} | {MECH[k]} | {be['bias_counts'].get(k, 0)} / {fe['bias_counts'].get(k, 0)} | "
        f"{money(-B['ablation'][k]['cost'])} / {money(-F['ablation'][k]['cost'])} |" for k in ACTIVE)
    costly = ", ".join(f"{BIAS_LABELS[k]} ({money(-F['ablation'][k]['cost'])})" for k in ACTIVE if F["ablation"][k]["cost"] > 0) or "none"
    paid = ", ".join(f"{BIAS_LABELS[k]} ({money(-F['ablation'][k]['cost'])})" for k in ACTIVE if F["ablation"][k]["cost"] <= 0)
    paid_txt = (f" Habits that happened to pay in the forward test: {paid}. A habit that pays some of the time is exactly what the agent learns to repeat."
                if paid else " None of them paid on average, though a held loser that comes back or a revenge trade that wins pays on the day, which is how the agent learns them.")
    # what it learned: chance at a calm moment at the start, end of backtest, end of forward (40-run averages)
    last = lambda per: lc[lc.period == per].groupby("habit")["mean"].last()
    end_b, end_f = last("backtest"), last("forward")
    LEARN_ROWS = ["drag0", "drag1", "remove", "add", "overnight", "cut", "push", "extra", "size", "rev_same0", "rev_flip0", "rev_same1", "rev_flip1"]
    p0 = bt["learn_start"]
    learn_rows = [[HABITS[k][0], BIAS_LABELS[HABITS[k][1]], f"{100*p0[k]:.0f}%", f"{100*end_b[k]:.0f}%", f"{100*end_f[k]:.0f}%",
                   f"{pct(GB, k):.0f}% / {pct(GF, k):.0f}%", f"{felt(GF, k):.0f}%"] for k in LEARN_ROWS]
    HA, HN = H["all_periods"], H["new_data"]
    emo_total = sum(p["runs"]["net_mean"] for p in H["periods"]); twin_total = sum(p["twin"]["net_pnl"] for p in H["periods"])
    DL = {"new": "New", "partly new": "Partly new", "first file": "First file", "backtest": "Backtest", "forward test": "Forward test"}
    hist_rows = [[f"{pd.Timestamp(p['start']):%b '%y} to {pd.Timestamp(p['end']):%b '%y}", DL[p["data"]], money(p["runs"]["per_contract_mean"]),
                  f"{p['runs']['pct_losing']:.0f}%", money(p["official"]["avg_per_contract"]), money(p["twin"]["avg_per_contract"]),
                  money(p["from_scratch"]["per_contract_mean"])] for p in H["periods"]]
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
    n_runs = sum(p["runs"]["n"] for p in H["periods"])
    tw_half = lambda t, a, b: t[(t.entry_time.str[:10] >= a) & (t.entry_time.str[:10] < b)]
    twb = pd.read_csv(os.path.join(ROOT, "reports", "trades_backtest_twin.csv"))
    MID = "2025-09-26"
    tw_h1, tw_h2 = tw_half(twb, "0000", MID), tw_half(twb, MID, "9999")
    tw1, tw2 = tw_h1.net.sum() / tw_h1.qty.sum(), tw_h2.net.sum() / tw_h2.qty.sum()
    md = f"""# TILT: an AI trader that learns human mistakes

**Challenge:** an agent that trades E-mini S&P 500 futures (ES) like a young, inexperienced day trader; backtest 1.5 years, then forward-test the last 6 months with no optimization.
**Data:** Serac's up-to-date Databento GLBX.MDP3 ES file, {day(DATA['first_bar'][:10])} to {day(F['end'])}: {DATA['front_month_1s_bars'] / 1e6:.1f} million one-second bars of the front-month contract, back-adjusted, built from the raw download and checked row by row (see Method).
**Account:** ${START_EQ:,.0f} simulated (no run goes below zero), ES at $50 per point. **No commission and no slippage** (Serac applies costs on their side).

**Rules applied (Serac's Nov 3 email plus Tyson's Dec 20 changes):**

* One simple, always-consistent entry rule. No switching to other systems and no chasing moves.
* Every trade starts with a 7-12 point stop and target; after entry the agent can drag either one as far as it likes. Checked: {okb}/{nb} backtest and {okf}/{nf} forward entries start inside 7-12 points.
* When the pain gets too high it dumps the trade at its pain point, never less than double the planned loss ({pain_txt}). After a pain exit it jumps straight back in with no signal {after_pain_back:.0f}% of the time, usually the other way ({pct(GF, 'rev_flip1'):.0f}%).
* Up to 2 contracts at a time, usually 1: {start1(t_f):.0f}% of forward and {start1(t_b):.0f}% of backtest trades start with 1, and {fe['pct_trades_one_contract']:.0f}% of forward and {be['pct_trades_one_contract']:.0f}% of backtest trades stay at 1. Never more than {max(be['max_contracts_held'], fe['max_contracts_held'])}.
* Cutting winners short, holding losers too long, revenge trading and overconfidence all show up, but not on every trade: in the official runs {no_habit(t_f):.0f}% of forward and {no_habit(t_b):.0f}% of backtest trades follow the plan with no habit at all.
* No daily loss limit, no drawdown restriction, no days off.
* Backtest {day(B['start'])} to {day(B['end'])}; forward test {day(F['start'])} to {day(F['end'])}.
* **New on December 30: the habits are learned, not set by hand.** The agent starts the backtest with no experience and learns how often to give in to each habit from its own trades (section 2). How it learns was tuned on the backtest only; the forward test was then run once.

## 1. Results

{table([row("Forward: official run", fe), row("Forward: average of 40 runs", fa), row("Forward: 40 runs, learning frozen", fz), row("Forward: disciplined twin", ft),
        row("Backtest: official run", be), row("Backtest: average of 40 runs", ba), row("Backtest: disciplined twin", bt_)], head)}

The disciplined twin takes the same entries with no emotions: fixed 7-12 point stop and target, always 1 contract. "Average of 40 runs" averages each figure over 40 runs of the same agent with different random choices; each run is its own beginner, learning from its own trades. "Learning frozen" repeats the forward test with what each run had learned by the end of the backtest and no further learning.

* **Forward test, 40 runs of the same agent:** {runs_lose_txt}. The average loss is **{money2(fa['avg_per_contract'])} per contract** (median {money2(mcf['avg_per_contract']['median'])}; 10th to 90th percentile {money2(mcf['avg_per_contract']['p10'])} to {money2(mcf['avg_per_contract']['p90'])}), and {mcf['pct_runs_100_or_more_per_contract']:.0f}% of the runs lose $100 or more per contract.
* **Forward test, official run:** {money(fe['net_pnl'])} net, **{money2(fe['avg_per_contract'])} per contract**, profit factor **{fe['profit_factor']:.2f}**. Average winner {money(fe['avg_win_per_contract'])} per contract, average loser {money(fe['avg_loss_per_contract'])}, largest loser {money(fe['largest_loss_per_contract'])} per contract. The official run was picked on the backtest before the forward test (the most typical of 40 backtest runs) and was not changed afterwards. In the forward test it is {rank_txt}.
* **Learning during the test is not what drives the result:** with learning frozen at the end of the backtest, the same 40 runs lose {money2(fz['avg_per_contract'])} per contract in the forward test (median {money2(mfz['avg_per_contract']['median'])}), against {money2(fa['avg_per_contract'])} when they keep learning.
* **Backtest:** official run {money2(be['avg_per_contract'])} per contract, profit factor {be['profit_factor']:.2f}; average of 40 runs **{money2(ba['avg_per_contract'])} per contract**; {100 - mcb['pct_profitable']:.0f}% of runs lose money and {mcb['pct_runs_100_or_more_per_contract']:.0f}% lose $100 or more per contract. {big_loss_b}
* **The beginner signature:** it wins {100*fe['win_rate']:.0f}% of trades and still loses, because the average loser is {ratio:.1f} times the average winner. It cuts winners early ({fe['exit_reasons'].get('cut_winner', 0)} of {fe['trades']} forward trades in the official run) and dumps losers at the point of maximum pain ({fe['exit_reasons'].get('panic', 0)} trades), while only {fe['exit_reasons'].get('stop', 0)} trades end at a stop it left alone.

![Forward equity]({rel(figs['eq_f'])})

![Backtest equity]({rel(figs['eq_b'])})

## 2. How it learns

Earlier versions gave each habit a chance set by hand (for example, a fixed chance of dragging the stop). This version sets none of them. Each run starts the backtest as a beginner with no experience: at a calm moment every habit is equally unlikely ({100*p0['drag0']:.0f}%; {100*p0['rev_flip1']:.0f}% for flipping after a pain exit, where the urge to capitulate is part of the moment). From then on it learns from its own trades.

**The loop.** At each decision point (price touches the stop, a trade is in profit, a loss was just taken, it is on a hot streak, the session is about to close with a loser open) the agent chooses between the plan and a habit. It gives in with a chance set by three things: what experience has taught it about that habit, its mood right now (fear, hope, tilt, greed, confidence), and a constant pull of the written plan. Afterwards it compares what happened with what the other choice would have done, played out second by second on the same tape, and updates how it feels about the habit. No lesson is used before the market has actually revealed it: a lesson about a choice is applied only once the 1-second tape has passed the moment that choice would have closed. Cutting the data short never changes anything the agent learned or did before the cut (this is tested).

**It learns like a person, not like a trader.** Four findings from behavioral research are built into how it feels a result:

* **Losses hurt more than gains please** (prospect theory: losses weigh 2.25 times as much, and both flatten out; Tversky and Kahneman, 1992).
* **A loss taken now hurts more than the same loss later** (present bias: an outcome felt later counts {LC.present_bias:g} times one felt now; Laibson, 1997). Taking the stop is a sure loss now; dragging it pushes the outcome into the future.
* **It believes what it wants to believe** (confirmation bias: it learns twice as fast from results that agree with what it chose as from results that don't, learning rates {LC.eta_confirm:g} and {LC.eta_disconfirm:g}; Palminteri and colleagues, 2017).
* **Short memory:** each lesson moves its feeling about a habit {100*LC.eta_disconfirm:.0f} to {100*LC.eta_confirm:.0f}% of the way toward the latest result, so recent trades count most.

**What that produces.** One loser that comes back after the stop was dragged feels like a big relief, so it learns to drag stops within days. A dragged stop that blows up hurts, but later, and less than the sure loss it avoided, so the habit survives: over the 40 forward runs, dragging the stop at the first touch felt right after only {felt(GF, 'drag0'):.0f}% of the lessons, yet it drags {pct(GF, 'drag0'):.0f}% of the time. The same arithmetic teaches it to stop averaging down, because the extra contract's loss is felt in full: it averages down on only {pct(GF, 'add'):.0f}% of its chances by the forward test, which is also why it so rarely holds 2 contracts.

![What it learned]({rel(figs['learn'])})

What it learned, as the chance of giving in at a calm moment (40-run averages). Fear, hope, tilt and greed push these up or down in the moment, so the last two columns show what it actually did:

{table(learn_rows, ["Habit", "Bias", "At the start", "End of backtest", "End of forward test", "Gave in when it came to mind (backtest / forward)", "Felt right afterwards (forward)"])}

"Felt right" counts how often giving in felt better than the plan once the result was known, not by how much. A habit can feel right most of the time and still be dropped when the times it felt wrong hurt far more (doubling up: most trades win, but a doubled loser is a doubled loss, felt 2.25 times as hard), or feel wrong most of the time and still stick when the times it felt right were a big relief (dragging the stop).

## 3. Tuning how it learns (backtest only)

Six settings of how it learns were tuned on the backtest; the prospect-theory numbers and the learning rates are the published ones and were not tuned. `scripts/tune_learning.py` never loads the forward window. Each run is a beginner starting on {day(B['start'])} with no experience who learns through the whole backtest, scored as one account and on each 9-month half. It tried {n_set} settings in 7 rounds ({n_runs_tune:,} backtest runs on tuning seeds 1000 to 1199, never the 40 evaluation seeds): a search on seeds 1000 to 1039, then the best settings re-checked on two sets of 80 fresh seeds. The kept setting lost $100 or more per contract on both fresh sets ({money2(fin6['pc'])} and {money2(fin['pc'])}), with about {fin['pct_trades_one_contract']:.0f}% of trades at 1 contract and revenge trades at about {fin['revenge%']:.0f}% of trades (`reports/tune_learning_log.csv`).

| Setting | Before tuning | Tuned | What it means |
|---|---|---|---|
| Present bias | {L0.present_bias:g} | {LC.present_bias:g} | How much a result felt later counts against one felt now. Published estimates run from about 0.4 to 0.9; a beginner sits at the impulsive end |
| Pull of the plan | {L0.discipline:g} | {LC.discipline:g} | How strongly the written plan pulls every choice back |
| Randomness of choices | {L0.temperature:g} | {LC.temperature:g} | How loosely it acts on what it has learned (lower = more consistent) |
| Mood | {L0.mood:g} | {LC.mood:g} | How far fear, hope, tilt and greed can push a choice in the moment |
| Urge to flip after a pain exit | {L0.capitulation:g} | {LC.capitulation:g} | "I was wrong, it's going the other way" |
| Attention to open profits | {L0.attention_cut:g} | {LC.attention_cut:g} | Chance per 5-minute bar that it thinks about grabbing an open profit |

On the same 80 fresh backtest seeds, the settings before tuning lost {money2(st0['pc'])} per contract (first half {money2(st0['H1'])}, second half {money2(st0['H2'])}); the tuned ones lose {money2(fin['pc'])} ({money2(fin['H1'])} and {money2(fin['H2'])}), so both halves lose more. The first half loses more in every setting because the market was harder for this entry then: the twin loses {money2(tw1)} per contract in the first half and {money2(tw2)} in the second.

The official run was then picked by the same rule as every earlier version, on the backtest only: of the 40 evaluation runs, the one closest to the median on both P&L and drawdown (seed {CAL['seed']}). The forward test was run once, with the learned habits carried over from the backtest and learning switched on, as decided before the run.

## 4. Versions

{table(ba_rows, ["", "First version (Dec 26)", "Rules version, final (Dec 28)", "Learning version (Dec 30, this report)"])}

All three use the same entry rule and data. Between the first version and the final rules version the agent was re-tuned twice on the backtest and its pain point was fixed to match Serac's rule (a pain exit never loses less than double the plan). The learning version keeps that plan and pain point, drops one hand-set behavior (exiting at break-even) and turns every other habit into a choice it learns. Earlier results are kept in `reports/before_retune/`, `before_painfix/`, `before_retune2/` and `before_learning/`.

**What to keep in mind:** the forward window is not fully blind for this project. It has now been run five times, once per version (first version, first re-tune, pain-point fix, final rules version, learning version). The learning version's settings were tuned on the backtest only and frozen before its single forward run, but the earlier forward results were known while it was built. After the forward run the pipeline was run twice more, only to add counts to the output (how often each habit came to mind and won); every trade, run and learned value came out identical. The fairest check remains the 3.5 years never used to build or tune any version: there the learning version {new_txt} per contract, against {money2(RH['new_data']['pooled_per_contract'])} for the final rules version, so its losses, like the rules version's, come from the recent markets.

## 5. Seven years of data

Serac's file starts in December 2019, so the same agent (same settings, same official seed) also traded every six-month period of the file, each as a fresh ${START_EQ:,.0f} account, with 40 runs per period and the disciplined twin alongside. Each run starts every period with what it had learned by the end of the backtest and keeps learning, as in the forward test; the last column starts every period from scratch instead.

![Seven years]({rel(figs['hist'])})

Per contract, by six-month period:

{table(hist_rows, ["Six months", "Data", "Average of 40 runs", "Runs losing", "Official run", "Twin", "From scratch (40 runs)"])}

*Data:* New = before Serac's first file, never used to build or tune the agent. First file = in Serac's first 3-year file, parts of which were used while building the agent. Backtest = the official backtest, also used for tuning. Forward test = the official forward window.

* **Over all 14 periods** the agent loses **{money2(HA['pooled_per_contract'])} per contract** ({n_runs} runs pooled); {HA['pct_runs_losing']:.0f}% of runs lose money, and the average run loses in {HA['periods_where_average_run_loses']} of the 14 periods. Starting each period from scratch: {money2(HA['from_scratch_pooled_per_contract'])}.
* **On the 3.5 years it had never seen** (December 2019 to June 2023): {money2(HN['pooled_per_contract'])} per contract ({money2(HN['from_scratch_pooled_per_contract'])} from scratch), and the average run loses in {HN['periods_where_average_run_loses']} of {HN['periods']} periods.
* **The losses depend on the market.** Top and bottom picking pays when stretched moves snap back and loses when they keep running. {paying_txt}; {worst_txt}.
* **Emotions versus discipline:** the average emotional run loses more than the twin in {HA['periods_emotional_worse_than_twin']} of the 14 periods, and {twin_txt} The habits turn the loss into many small wins and a few huge losses.

## 6. What the agent is

A decision-making loop, not a chatbot. Every 5 minutes it perceives the market and its account, updates its emotional state, decides, and trades a simulated account; orders fill on the 1-second tape. Every decision is logged with the trader's thought, confidence, emotions and the habits involved, and every lesson it learns is logged too.

**The entry (one rule, every day):** top and bottom picking early in the session. Between {clock(PLAN.fade_bod_min)} and {clock(PLAN.fade_bod_max)} ET, when price is stretched more than {PLAN.fade_z:g}x the daily range from VWAP and prints a new high (or low) of the day, it sells (or buys), expecting a snap back. At most {PLAN.max_plan_trades_per_day} plan trades a day. The stop is {PLAN.stop_datr:.2f}x the daily range and the target {PLAN.target_r:g}x the stop, both clipped to 7-12 points.

**The mind:** confidence, fear, greed, tilt, hope (denial) and drawdown stress, each 0 to 1, rising and falling with wins, losses and drawdowns, plus what it has learned about each habit (section 2). Mood decides the moment; experience decides the habit.

**The habits:**

| Habit | What the agent can do | Fired (backtest / forward, official runs) | Average $ effect over 40 runs (backtest / forward) |
|---|---|---|---|
{bias_rows}

Chasing moves (FOMO) and switching systems exist in the code but are switched off, because Serac asks for one consistent entry signal.

**The inner voice:** a template engine writes each thought and each lesson from the event, prices, P&L and emotional state, so runs are reproducible. With an Anthropic API key, `--claude` lets Claude voice the thoughts in the live demo.

## 7. Where the money went

![Damage ledger]({rel(figs['dmg'])})

![Ablation]({rel(figs['abl'])})

The ablation switches one habit off at a time across 40 runs (the agent still learns the others). In the forward test, habits that cost money on average: {costly}.{paid_txt}

**Why the loss per contract is where it is:** the entry sets the baseline. The twin takes the same entries with no emotions and loses {money2(ft['avg_per_contract'])} per contract in the forward test ({money2(bt_['avg_per_contract'])} in the backtest, {money2(HA['twin_pooled_per_contract'])} over the 7 years). The habits add the rest: switching all of them off would cut the average forward loss by ${F['ablation']['ALL']['cost']:,.0f}, and holding losers (dragging stops, then dumping at the pain point) is the biggest part. Second contracts are rare: {len(two_f)} of {fe['trades']} forward trades in the official run, {two_size_f} from doubling up at entry and {two_add_f} from averaging down.

![Monte Carlo]({rel(figs['mc'])})

![Emotions]({rel(figs['emo'])})

## 8. Anatomy of the worst week ({d0} to {d1}, {money(wk)})

From the forward-test decision log of the official run (lessons are what it took away from a result):

| Time (ET) | What the trader thought / did | Confidence | Habits |
|---|---|---|---|
{chr(10).join(excerpt)}

## 9. Method

1. **Data.** Serac's 7-year Databento download (GLBX.MDP3, ohlcv-1s, ES.FUT: every contract and calendar spread, {DATA['raw_records']:,} records; the file matches the SHA-256 in Databento's manifest). The front-month series is built from that raw file: {DATA['front_month_1s_bars']:,} one-second bars, {len(DATA['contracts'])} contracts, {DATA['rolls']} rolls at 16:00 Chicago on the Thursday 8 days before expiration, back-adjusted additively so rolls create no fake P&L. It matches the cleaned continuous file in the same folder row for row and matches Serac's first 3-year file on all 33,749,641 bars they share (back-adjusted prices are exactly 63.00 points higher because of the December 2026 roll). Databento marks 22 dates as degraded; their trading hours are complete, and {deg_txt}.
2. **Execution.** Decisions at 5-minute bar closes; market orders fill on the next second's first trade; stops fill at the worse of the stop and the triggering second's open; targets fill on touch; stops win same-second ties. Zero slippage and commission.
3. **Learning.** `src/trader/learner.py`. Each habit has one learned value: how much better giving in has felt than following the plan. The chance of giving in is a softmax over the plan (worth 0) and the habit (learned value plus mood minus the plan's pull, divided by the consistency setting), using one random draw. Each result updates the value with the confirmation-biased learning rates; results are felt through the prospect-theory value function, with present bias for outcomes that come later. The road not taken is played out on the 1-second tape (to its stop, target, pain point or the 15:55 flat) and its lesson waits until the tape has passed that moment. The disciplined twin does not learn.
4. **Tuning.** The entry, the plan and the pain point were chosen on earlier backtest windows and re-tuned on the current backtest in December (section 4). How it learns was tuned on December 30 on the backtest only (section 3). The official run is picked on the backtest only: of 40 backtest runs, the one closest to the median on both P&L and drawdown (seed {CAL['seed']}). Then the forward test was run once.
5. **Live equivalence.** Streaming the data second by second through the live runner reproduces the backtest trade for trade, learning included.
6. **Caveats.** The forward test is not fully blind: the window has been run once per version, five times in all (section 4). Four of the six forward-test months (June 26 to October 26, 2026) were also part of the previous forward test on Serac's first file. December 2019 to June 2023 was never used to build or tune any version.

## 10. Reproduce

```
pip install -r requirements.txt
python scripts/build_data.py --dbn glbx-mdp3-20191226-20261225.ohlcv-1s.dbn.zst   # Serac's 7-year file
python scripts/tune_learning.py '{{"name": "current"}}'   # tuning harness: backtest only
python scripts/calibrate.py        # official seed, backtest only
python scripts/run_all.py          # backtest + forward + 40 runs + learning frozen + ablation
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
