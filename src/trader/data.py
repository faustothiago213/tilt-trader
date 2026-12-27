"""Market data: 1-second back-adjusted ES bars -> decision bars + tick-level arrays for fills.

The 1s series is a continuous, back-adjusted front-month series (Databento GLBX.MDP3).
All P&L is computed on back-adjusted prices (differences are exact inside a contract and
roll gaps are removed). For display we subtract the per-contract adjustment so the UI shows
the real traded ES price.
"""
from __future__ import annotations
import os
from dataclasses import dataclass
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROC = os.path.join(ROOT, "data", "processed")
ET = "America/New_York"
TICK = 0.25
POINT_VALUE = 50.0  # $ per ES point


@dataclass
class Market:
    """Everything the engine needs: decision bars + 1s arrays + bar->1s index map."""
    bars: pd.DataFrame          # decision bars (ET index) with features
    s_ts: np.ndarray            # 1s timestamps, int64 ns UTC
    s_open: np.ndarray
    s_high: np.ndarray
    s_low: np.ndarray
    s_close: np.ndarray
    bar_i0: np.ndarray          # first 1s index belonging to the bar AFTER this bar closes (exec window start)
    bar_i1: np.ndarray          # end of exec window (exclusive) = next decision bar close
    offsets: dict               # contract -> back-adjustment offset (adj - real)

    def real(self, price: float, contract: str) -> float:
        return price - self.offsets.get(contract, 0.0)


def load_1s() -> pd.DataFrame:
    return pd.read_parquet(os.path.join(PROC, "es_1s.parquet"))


def contract_offsets(s: pd.DataFrame) -> dict:
    """adj - real price per contract, estimated from the unadjusted 15m companion file."""
    path = os.path.join(PROC, "offsets.json")
    if os.path.exists(path):
        return pd.read_json(path, typ="series").to_dict()
    u = pd.read_parquet(os.path.join(PROC, "es_15m_unadj.parquet")).set_index("ts")
    x = s.assign(ts_et=s.ts.dt.tz_convert(ET)).set_index("ts_et")
    b = x.resample("15min").agg({"close": "last", "contract": "last"}).dropna()
    j = b.join(u[["close"]], rsuffix="_u", how="inner")
    off = (j.close - j.close_u).groupby(j.contract).agg(lambda v: v.round(2).mode().iloc[0]).to_dict()
    pd.Series(off).to_json(path)
    return off


def build_bars(s: pd.DataFrame, minutes: int = 5) -> pd.DataFrame:
    x = s.assign(ts_et=s.ts.dt.tz_convert(ET)).set_index("ts_et")
    b = x.resample(f"{minutes}min").agg({"open": "first", "high": "max", "low": "min", "close": "last",
                                         "volume": "sum", "contract": "last"}).dropna(subset=["open"])
    b["volume"] = b.volume.astype(int)
    t = b.index
    mins = t.hour * 60 + t.minute
    b["rth"] = (mins >= 9 * 60 + 30) & (mins < 16 * 60)
    # trading date: Globex session 18:00 ET -> next day's date
    b["tdate"] = (t + pd.Timedelta(hours=6)).normalize().tz_localize(None).date
    return b


def add_features(b: pd.DataFrame, minutes: int = 5) -> pd.DataFrame:
    b = b.copy()
    c = b.close
    tr = pd.concat([b.high - b.low, (b.high - c.shift()).abs(), (b.low - c.shift()).abs()], axis=1).max(axis=1)
    b["atr"] = tr.ewm(span=14 * 3, adjust=False).mean()            # ~14-period, smoothed on all bars
    b["ema_fast"] = c.ewm(span=20, adjust=False).mean()
    b["ema_slow"] = c.ewm(span=50, adjust=False).mean()
    b["ret_3"] = c - c.shift(3)                                      # 15-minute move
    b["ret_12"] = c - c.shift(12)                                    # 1-hour move
    b["vol_z"] = (b.volume - b.volume.rolling(78).mean()) / b.volume.rolling(78).std()
    # RTH VWAP + opening range per trading date
    r = b[b.rth]
    pv = (r.close * r.volume).groupby(r.tdate).cumsum()
    vv = r.volume.groupby(r.tdate).cumsum()
    b.loc[r.index, "vwap"] = pv / vv
    first = r.groupby(r.tdate)
    b.loc[r.index, "rth_open"] = first.open.transform("first")
    b.loc[r.index, "day_high"] = first.high.cummax()
    b.loc[r.index, "day_low"] = first.low.cummin()
    k = 30 // minutes
    orh = r.groupby(r.tdate).high.transform(lambda v: v.iloc[:k].max())
    orl = r.groupby(r.tdate).low.transform(lambda v: v.iloc[:k].min())
    b.loc[r.index, "or_high"] = orh
    b.loc[r.index, "or_low"] = orl
    b.loc[r.index, "bar_of_day"] = first.cumcount()
    # daily context (RTH closes): trend + daily ATR, known as of the prior day
    d = r.groupby(r.tdate).agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    d["sma20"] = d.c.rolling(20).mean()
    d["datr"] = (d.h - d.l).rolling(14).mean()
    d["prev_close"] = d.c
    d = d.shift(1)  # only information available before today's open
    b = b.join(d[["sma20", "datr", "prev_close"]], on="tdate")
    b["daily_trend"] = np.sign(b.prev_close - b.sma20)
    return b


def _tick_arrays():
    """1s arrays as memory-mapped .npy files (shared across processes via the page cache)."""
    d = os.path.join(PROC, "npy")
    names = ["ts", "open", "high", "low", "close"]
    if not all(os.path.exists(os.path.join(d, f"{n}.npy")) for n in names):
        os.makedirs(d, exist_ok=True)
        s = load_1s()
        np.save(os.path.join(d, "ts.npy"), s.ts.values.astype("datetime64[ns]").astype(np.int64))
        for n in names[1:]:
            np.save(os.path.join(d, f"{n}.npy"), s[n].values.astype(np.float64))
    return [np.load(os.path.join(d, f"{n}.npy"), mmap_mode="r") for n in names]


def load_market(minutes: int = 5, start=None, end=None) -> Market:
    cache = os.path.join(PROC, f"bars_{minutes}m.parquet")
    if os.path.exists(cache) and os.path.exists(os.path.join(PROC, "offsets.json")):
        bars = pd.read_parquet(cache)
        offsets = pd.read_json(os.path.join(PROC, "offsets.json"), typ="series").to_dict()
    else:
        s = load_1s()
        offsets = contract_offsets(s)
        bars = add_features(build_bars(s, minutes), minutes)
        bars.to_parquet(cache)
        del s
    s_ts, s_open, s_high, s_low, s_close = _tick_arrays()
    if start is not None or end is not None:
        m = np.ones(len(bars), bool)
        if start is not None: m &= bars.tdate.values >= pd.Timestamp(start).date()
        if end is not None: m &= bars.tdate.values < pd.Timestamp(end).date()
        bars = bars[m]
    return market_from(bars, s_ts, s_open, s_high, s_low, s_close, offsets, minutes)


def market_from(bars, s_ts, s_open, s_high, s_low, s_close, offsets, minutes=5) -> Market:
    """Wire decision bars to the 1s arrays: for bar i, orders placed at its close execute in [bar_i0[i], bar_i1[i])."""
    bar_close_ns = (bars.index + pd.Timedelta(minutes=minutes)).tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]").astype(np.int64)
    i_close = np.searchsorted(s_ts, bar_close_ns, side="left")       # first second at/after bar close
    i1 = np.append(i_close[1:], len(s_ts))
    return Market(bars, s_ts, s_open, s_high, s_low, s_close, i_close, i1, offsets)


def tick_volume():
    d = os.path.join(PROC, "npy")
    f = os.path.join(d, "volume.npy")
    if not os.path.exists(f):
        np.save(f, load_1s().volume.values.astype(np.int32))
    return np.load(f, mmap_mode="r")


def tick_contracts():
    """Contract label for every 1s row (used by the replay feed so the UI can show real prices)."""
    d = os.path.join(PROC, "npy")
    if not os.path.exists(os.path.join(d, "contract.npy")):
        s = load_1s()
        cat = s.contract.astype("category")
        np.save(os.path.join(d, "contract.npy"), cat.cat.codes.values.astype(np.int8))
        pd.Series(list(cat.cat.categories)).to_json(os.path.join(d, "contract_names.json"))
    codes = np.load(os.path.join(d, "contract.npy"), mmap_mode="r")
    names = pd.read_json(os.path.join(d, "contract_names.json"), typ="series").tolist()
    return codes, names
