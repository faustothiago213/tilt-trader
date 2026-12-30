"""Run the emotional trader on a live (or live-paced replay) 1-second feed.

Bars are built from the incoming 1s stream; at each 5-minute bar close the same Simulation used
for backtests steps forward one bar, so live behaviour is identical to the tested agent.
History (for indicators: VWAP, ATR, 20-day trend) comes from 5-minute bars before the start.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

from .config import AgentConfig
from .data import add_features, build_bars, market_from, PROC, ET
from .engine import Simulation

BAR_NS = 5 * 60 * 1_000_000_000


class LiveRunner:
    def __init__(self, cfg: AgentConfig, history_bars: pd.DataFrame, offsets: dict | None = None,
                 on_bar=None, on_event=None, narrator=None, learner_state=None):
        self.cfg = cfg
        self.narrator = narrator
        self.learner_state = learner_state   # what the trader has learned so far (None = a beginner with no experience)
        cols = ["open", "high", "low", "close", "volume", "contract"]
        self.hist = history_bars[cols].copy()
        self.offsets = offsets or {}
        self.on_bar, self.on_event = on_bar or (lambda b: None), on_event or (lambda e: None)
        self.buf = {k: [] for k in ("ts", "open", "high", "low", "close", "volume", "contract")}
        self.sim = None
        self.next_i = None
        self.cur_bucket = None
        self.bucket_start = 0
        self.live_rows = []
        self.n_events = self.n_bars = 0

    def on_tick(self, ts, o, h, l, c, v, contract):
        """Append the tick; when it opens a new 5-minute bucket, close the previous bar. The new tick is already in
        the buffer, so orders placed at that close fill on it, exactly as in the backtest."""
        bucket = ts - ts % BAR_NS
        new_bucket = self.cur_bucket is not None and bucket != self.cur_bucket
        for k, x in zip(self.buf, (ts, o, h, l, c, v, contract)):
            self.buf[k].append(x)
        if new_bucket:
            self._bar_closed(end=len(self.buf["ts"]) - 1)
        if new_bucket or self.cur_bucket is None:
            self.bucket_start = len(self.buf["ts"]) - 1
        self.cur_bucket = bucket

    def _bar_closed(self, end):
        """Close the 5-minute bucket that just ended (ticks [bucket_start, end)), rebuild indicators, step the agent."""
        a = self.bucket_start
        b = self.buf
        t = pd.Timestamp(self.cur_bucket, tz="UTC").tz_convert(ET)
        self.live_rows.append((t, b["open"][a], max(b["high"][a:end]), min(b["low"][a:end]), b["close"][end - 1],
                               int(sum(b["volume"][a:end])), b["contract"][end - 1]))
        lb = pd.DataFrame(self.live_rows, columns=["ts", "open", "high", "low", "close", "volume", "contract"]).set_index("ts")
        lb = lb[lb.index > self.hist.index[-1]]
        raw = pd.concat([self.hist, lb])
        tt = raw.index; mins = tt.hour * 60 + tt.minute
        raw["rth"] = (mins >= 570) & (mins < 960)
        raw["tdate"] = (tt + pd.Timedelta(hours=6)).normalize().tz_localize(None).date
        bars = add_features(raw)
        ts = np.asarray(b["ts"], np.int64)
        arr = {k: np.asarray(b[k], float) for k in ("open", "high", "low", "close")}
        m = market_from(bars, ts, arr["open"], arr["high"], arr["low"], arr["close"], self.offsets)
        n_closed = len(bars)
        if self.sim is None:
            self.sim = Simulation(m, self.cfg, record=True, narrator=self.narrator, learner_state=self.learner_state)
            self.next_i = len(self.hist)
        self.sim.bind(m, live=True)
        for i in range(self.next_i, n_closed):
            self.sim.step(i)
        for e in self.sim.events[self.n_events:]:
            self.on_event(e)
        self.n_events = len(self.sim.events)
        for bb in self.sim.bars_out[self.n_bars:]:
            self.on_bar(bb)
        self.n_bars = len(self.sim.bars_out)
        self.next_i = max(self.next_i, n_closed)


def history_before(start: str, days: int = 45) -> tuple[pd.DataFrame, dict]:
    """5-minute history from the processed dataset, ending just before `start` (ET date)."""
    bars = pd.read_parquet(f"{PROC}/bars_5m.parquet")
    offsets = pd.read_json(f"{PROC}/offsets.json", typ="series").to_dict()
    t0 = pd.Timestamp(start, tz=ET)
    h = bars[(bars.index < t0) & (bars.index >= t0 - pd.Timedelta(days=days))]
    return h, offsets
