"""Market-data feeds. Every feed yields 1-second OHLCV bars: (ts_ns_utc, open, high, low, close, volume, contract).

* ReplayFeed        - the provided historical 1s data, paced like a live feed (speed multiplier).
* TradeTickAggregator - turns raw trades (ts, price, size) from ANY platform into 1s bars. Use this to
                        bridge the trading platform's live feed: push each trade into it.
* JsonLinesFeed     - reads trades or 1s bars as JSON lines from a socket/pipe (platform bridge).
* DatabentoLiveFeed - Databento GLBX.MDP3 ohlcv-1s live subscription for the continuous ES contract
                      (same vendor/schema as the provided files). Requires `pip install databento`
                      and DATABENTO_API_KEY. Not exercised in this repo's tests (no credentials).
"""
from __future__ import annotations
import asyncio, json, os, sys, time
from typing import AsyncIterator
import numpy as np
import pandas as pd

from .data import _tick_arrays, tick_contracts, tick_volume, ET

Bar1s = tuple  # (ts_ns, o, h, l, c, v, contract)


class ReplayFeed:
    """Replays the historical 1s tape from `start` (ET date) at `speed` x real time.
    Gaps (overnight, weekends) are compressed to at most `max_gap_s` of wall time."""
    def __init__(self, start: str, end: str | None = None, speed: float = 60.0, max_gap_s: float = 0.5):
        ts, o, h, l, c = _tick_arrays()
        codes, names = tick_contracts()
        a = np.searchsorted(ts, pd.Timestamp(start, tz=ET).tz_convert("UTC").value)
        b = np.searchsorted(ts, pd.Timestamp(end, tz=ET).tz_convert("UTC").value) if end else len(ts)
        self.ts, self.o, self.h, self.l, self.c = ts[a:b], o[a:b], h[a:b], l[a:b], c[a:b]
        self.codes, self.names = codes[a:b], names
        self.v = tick_volume()[a:b]
        self.speed, self.max_gap_s = speed, max_gap_s
        self.start = start

    async def __aiter__(self) -> AsyncIterator[Bar1s]:
        prev = None
        for k in range(len(self.ts)):
            t = int(self.ts[k])
            if prev is not None and self.speed > 0:
                gap = (t - prev) / 1e9 / self.speed
                if gap > 0.002:
                    await asyncio.sleep(min(gap, self.max_gap_s))
            prev = t
            yield (t, float(self.o[k]), float(self.h[k]), float(self.l[k]), float(self.c[k]), int(self.v[k]), self.names[self.codes[k]])
            if k % 2000 == 0:
                await asyncio.sleep(0)


class TradeTickAggregator:
    """Aggregate trades into 1-second OHLCV bars. Call .trade(); completed bars come back from it."""
    def __init__(self, contract: str = "ES"):
        self.contract = contract
        self.cur = None

    def trade(self, ts_ns: int, price: float, size: int = 1):
        sec = ts_ns - ts_ns % 1_000_000_000
        out = None
        if self.cur is not None and sec != self.cur[0]:
            out = tuple(self.cur)
            self.cur = None
        if self.cur is None:
            self.cur = [sec, price, price, price, price, size, self.contract]
        else:
            self.cur[2] = max(self.cur[2], price); self.cur[3] = min(self.cur[3], price)
            self.cur[4] = price; self.cur[5] += size
        return out


class JsonLinesFeed:
    """Bridge for a trading platform: read JSON lines from a TCP socket (host:port) or stdin.
    Accepted line formats:
      {"ts": <ns or ISO>, "price": 6812.25, "size": 3}                      (trade)
      {"ts": ..., "open":..., "high":..., "low":..., "close":..., "volume":...}  (1s bar)"""
    def __init__(self, address: str | None = None, contract: str = "ES"):
        self.address, self.agg = address, TradeTickAggregator(contract)
        self.contract = contract

    @staticmethod
    def _ts(v):
        return int(v) if isinstance(v, (int, float)) else pd.Timestamp(v).tz_convert("UTC").value if pd.Timestamp(v).tzinfo else pd.Timestamp(v, tz="UTC").value

    async def __aiter__(self):
        if self.address:
            host, port = self.address.rsplit(":", 1)
            reader, _ = await asyncio.open_connection(host, int(port))
        else:
            loop = asyncio.get_running_loop()
            reader = asyncio.StreamReader()
            await loop.connect_read_pipe(lambda: asyncio.StreamReaderProtocol(reader), sys.stdin)
        while line := await reader.readline():
            try:
                m = json.loads(line)
            except ValueError:
                continue
            ts = self._ts(m["ts"])
            if "price" in m:
                bar = self.agg.trade(ts, float(m["price"]), int(m.get("size", 1)))
                if bar:
                    yield bar
            else:
                yield (ts, float(m["open"]), float(m["high"]), float(m["low"]), float(m["close"]), int(m.get("volume", 0)), m.get("contract", self.contract))


class DatabentoLiveFeed:
    """Live 1s bars for the front-month ES (continuous symbology ES.c.0) from Databento."""
    def __init__(self, symbol: str = "ES.c.0", dataset: str = "GLBX.MDP3"):
        self.symbol, self.dataset = symbol, dataset

    async def __aiter__(self):
        import databento as db   # optional dependency
        client = db.Live(key=os.environ["DATABENTO_API_KEY"])
        client.subscribe(dataset=self.dataset, schema="ohlcv-1s", stype_in="continuous", symbols=[self.symbol])
        async for rec in client:
            if not hasattr(rec, "open"):
                continue          # symbol mappings / system messages
            px = lambda v: v / 1e9  # Databento fixed-point prices
            yield (int(rec.ts_event), px(rec.open), px(rec.high), px(rec.low), px(rec.close), int(rec.volume), self.symbol)
