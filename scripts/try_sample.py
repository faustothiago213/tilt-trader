"""Try the agent without any market data: runs it on made-up prices (a random walk), so no download or license is needed.

    python scripts/try_sample.py                      # 60 made-up sessions, 10 runs, a few seconds
    python scripts/try_sample.py --days 120 --runs 20

It prints one day's worth of the trader's own thoughts, then compares the emotional trader with its disciplined twin.
Every run gets its own random prices, and the twin trades the same ones.
The prices are random, so the numbers show how the agent behaves. They are not test results: those are in reports/.
Nothing is saved to disk.
"""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
import pandas as pd

from trader.config import AgentConfig, BiasConfig, BIAS_LABELS
from trader.data import ET, TICK, add_features, build_bars, market_from
from trader.engine import Simulation
from trader.metrics import summarize

SESSION_SECONDS = 23_400      # 09:30 to 16:00 ET
WARMUP_DAYS = 21              # the daily range and trend indicators need about a month of history


def sample_market(days=60, seed=0, start_price=6000.0, daily_sd=37.0):
    """`days` weekday sessions of random 1-second prices, plus a warm-up, shaped like the real 1-second data."""
    rng = np.random.default_rng(seed)
    frames, last = [], start_price
    for d in pd.bdate_range("2030-01-02", periods=days + WARMUP_DAYS):
        steps = rng.normal(0, daily_sd / np.sqrt(SESSION_SECONDS * 4), (SESSION_SECONDS, 4))
        path = last + np.cumsum(steps.ravel()).reshape(SESSION_SECONDS, 4)
        path = np.round(path / TICK) * TICK
        ts = pd.date_range(d + pd.Timedelta(hours=9, minutes=30), periods=SESSION_SECONDS, freq="s", tz=ET).tz_convert("UTC")
        frames.append(pd.DataFrame({"ts": ts, "open": path[:, 0], "high": path.max(1), "low": path.min(1),
                                    "close": path[:, 3], "volume": rng.integers(1, 50, SESSION_SECONDS), "contract": "SAMPLE"}))
        last = path[-1, 3]
    s = pd.concat(frames, ignore_index=True)
    bars = add_features(build_bars(s))
    first = sorted(set(bars.tdate))[WARMUP_DAYS]
    ts = s.ts.dt.tz_localize(None).values.astype("datetime64[ns]").astype(np.int64)
    return market_from(bars[bars.tdate >= first], ts, *(s[k].to_numpy(float) for k in ("open", "high", "low", "close")), {})


def main():
    ap = argparse.ArgumentParser(description="Run the agent on made-up prices.")
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0, help="first seed for the made-up prices")
    a = ap.parse_args()
    if a.days < 1 or a.runs < 1:
        ap.error("--days and --runs must be at least 1")
    sims, twins = [], []
    for k in range(a.runs):
        m = sample_market(a.days, a.seed + k)
        sims.append(Simulation(m, AgentConfig(seed=k), record=k == 0).run())
        twins.append(Simulation(m, AgentConfig(bias=BiasConfig.disciplined(), seed=k), record=False).run())

    thoughts = [e for e in sims[0].events if e["type"] == "thought"]
    if thoughts:
        print("What the trader was thinking (first few thoughts of run 1):")
        for e in thoughts[:8]:
            print(f"  {e['t']}  {e['text']}")
    emo, tw = [summarize(s) for s in sims], [summarize(s) for s in twins]
    print(f"\n{a.days} made-up sessions, average of {a.runs} runs")
    print(f"  {'':<20}{'Emotional':>12}{'Disciplined':>14}")
    for key, label in (("net_pnl", "Net P&L, $"), ("trades", "Trades"), ("max_drawdown", "Peak-to-valley, $")):
        print(f"  {label:<20}{np.mean([r.get(key, 0) for r in emo]):>12,.0f}{np.mean([r.get(key, 0) for r in tw]):>14,.0f}")
    counts = {b: np.mean([s.counts.get(b, 0) for s in sims]) for b in BIAS_LABELS}
    print("\nHow often each habit fired per run:")
    for b, n in sorted(counts.items(), key=lambda x: -x[1]):
        if n:
            print(f"  {BIAS_LABELS[b]:<28}{n:>6.0f}")
    print("\nThese prices are random, so this shows behavior, not performance. The real tests are in reports/.")


if __name__ == "__main__":
    main()
