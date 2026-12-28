"""Fast unit tests on synthetic data, plus slower integration checks against the processed dataset."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
import pandas as pd
import pytest

from trader.data import Market, add_features, build_bars, PROC
from trader.execution import walk, market_fill, SLIPPAGE_TICKS, COMMISSION_RT, TRADE_THROUGH_TICKS
from trader.broker import Broker, Position, Fill
from trader.config import AgentConfig, BiasConfig, RiskDeskConfig, BIASES
from trader.psyche import Psyche

TICK = 0.25


def tape(prices_ohlc):
    a = np.array(prices_ohlc, float)
    ts = np.arange(len(a), dtype=np.int64) * 1_000_000_000
    return Market(pd.DataFrame(), ts, a[:, 0], a[:, 1], a[:, 2], a[:, 3], np.array([]), np.array([]), {})


# ---------------------------------------------------------------- execution
def test_stop_fills_with_slippage_and_gap():
    m = tape([[100, 100.5, 99.75, 100], [99, 99.25, 98.5, 99]])     # second bar gaps below the stop
    k, px, why = walk(m, 0, 2, side=1, stop=99.5, target=None)
    assert (k, why) == (1, "stop")
    assert px == 99 - SLIPPAGE_TICKS * TICK                           # gap fills at the open, minus slippage


def test_target_needs_trade_through_and_stop_wins_ties():
    m = tape([[100, 101.0, 100, 101.0]])
    touched = walk(m, 0, 1, 1, stop=None, target=101.0)
    assert (touched is None) == (TRADE_THROUGH_TICKS > 0)               # touch fills only when no trade-through is required
    m = tape([[100, 101.5, 99, 100]])
    assert walk(m, 0, 1, 1, stop=99.5, target=101.0)[2] == "stop"      # same-second tie -> stop first


def test_market_fill_slippage_direction():
    m = tape([[100, 100, 100, 100]])
    assert market_fill(m, 0, 1) == 100 + SLIPPAGE_TICKS * TICK and market_fill(m, 0, -1) == 100 - SLIPPAGE_TICKS * TICK


# ---------------------------------------------------------------- broker
def test_broker_pnl_and_average_down():
    b = Broker(RiskDeskConfig())
    b.open(Position(side=1, fills=[Fill(0, 1, 100.0)], stop=None, origin="plan", plan_stop=98, plan_risk_pts=2,
                    entry_bar=0, entry_tdate=None))
    b.add(1, 1, 98.0)
    assert b.pos.avg == 99.0 and b.pos.qty == 2
    rec = b.close(2, 101.0, "eod", 2)
    assert rec["gross"] == 2 * 2.0 * 50 and rec["net"] == rec["gross"] - 2 * COMMISSION_RT
    assert b.equity() == b.risk.start_equity + rec["net"]


# ---------------------------------------------------------------- psyche
def test_psyche_bounded_and_tilts_on_losses():
    p = Psyche()
    for _ in range(20):
        p.on_loss(-2, -1000)
    assert p.tilt == 1.0 and 0 <= p.confidence <= 1 and p.loss_streak == 20
    p.on_win(3, 2000)
    assert p.loss_streak == 0 and p.tilt < 1.0


def test_bias_config_helpers():
    d = BiasConfig.disciplined()
    assert all(getattr(d, b) == 0 for b in BIASES)
    assert BiasConfig().without("fomo").fomo == 0 and BiasConfig().without("fomo").revenge > 0


# ---------------------------------------------------------------- features on synthetic bars
def test_features_are_causal():
    idx = pd.date_range("2026-01-05 09:30", periods=78 * 30, freq="5min", tz="America/New_York")
    rng = np.random.default_rng(0)
    c = 5000 + rng.standard_normal(len(idx)).cumsum()
    raw = pd.DataFrame({"open": c, "high": c + 1, "low": c - 1, "close": c, "volume": 100, "contract": "ESH6"}, index=idx)
    t = raw.index; mins = t.hour * 60 + t.minute
    raw["rth"] = (mins >= 570) & (mins < 960)
    raw["tdate"] = (t + pd.Timedelta(hours=6)).normalize().tz_localize(None).date
    full = add_features(raw)
    cut = add_features(raw.iloc[: len(raw) // 2])
    cols = ["vwap", "ema_fast", "atr", "datr", "or_high", "daily_trend"]
    pd.testing.assert_frame_equal(full[cols].iloc[: len(cut)], cut[cols])   # adding future data never changes the past


# ---------------------------------------------------------------- integration (needs the processed data)
needs_data = pytest.mark.skipif(not os.path.exists(os.path.join(PROC, "bars_5m.parquet")), reason="processed data not built")


@needs_data
def test_twin_never_fires_a_bias_and_runs_are_deterministic():
    from trader.data import load_market
    from trader.engine import Simulation
    m = load_market(start="2026-05-01", end="2026-06-01")
    twin = Simulation(m, AgentConfig(bias=BiasConfig.disciplined()), record=False).run()
    assert not twin.counts and all(t["origin"] == "plan" for t in twin.broker.trades)
    a = Simulation(m, AgentConfig(seed=3), record=False).run().broker.realized
    b = Simulation(m, AgentConfig(seed=3), record=False).run().broker.realized
    assert a == b


@needs_data
def test_live_runner_matches_batch():
    import asyncio
    from trader.data import load_market
    from trader.engine import Simulation
    from trader.feeds import ReplayFeed
    from trader.live import LiveRunner, history_before
    start, end = "2026-04-27", "2026-04-30"
    batch = Simulation(load_market(start=start, end=end), AgentConfig(seed=21), record=False).run()
    h, off = history_before(start)
    r = LiveRunner(AgentConfig(seed=21), h, off)
    async def go():
        async for tick in ReplayFeed(start, end, speed=0):
            r.on_tick(*tick)
    asyncio.run(go())
    live_net = [round(t["net"], 2) for t in r.sim.broker.trades]
    assert live_net == [round(t["net"], 2) for t in batch.broker.trades][: len(live_net)] and live_net


@needs_data
def test_recording_does_not_change_decisions():
    from trader.data import load_market
    from trader.engine import Simulation
    m = load_market(start="2026-05-01", end="2026-07-01")
    a = Simulation(m, AgentConfig(seed=21), record=True).run().broker.trades
    b = Simulation(m, AgentConfig(seed=21), record=False).run().broker.trades
    assert [round(t["net"], 2) for t in a] == [round(t["net"], 2) for t in b]


def test_serac_rules_in_defaults():
    cfg = AgentConfig()
    assert cfg.risk.daily_loss_limit is None and cfg.risk.max_contracts == 2 and not cfg.risk.drawdown_restriction
    assert (cfg.plan.bracket_min, cfg.plan.bracket_max) == (7.0, 12.0) and cfg.plan.max_stop_drag_r is None
    assert COMMISSION_RT == 0 and SLIPPAGE_TICKS == 0
    assert cfg.bias.fomo == 0 and cfg.bias.strategy_hopping == 0     # one consistent entry signal


@needs_data
def test_every_trade_starts_inside_the_rules():
    from trader.data import load_market
    from trader.engine import Simulation
    s = Simulation(load_market(start="2025-03-01", end="2025-06-01"), AgentConfig(seed=5), record=True).run()
    ents = [e for e in s.events if e["type"] == "entry"]
    assert ents
    for e in ents:
        assert 7 <= abs(e["price"] - e["stop"]) <= 12 and 7 <= abs(e["target"] - e["price"]) <= 12
        assert e["origin"] in ("plan", "revenge", "overconfidence")
    assert max(t["qty"] for t in s.broker.trades) <= 2


# ---------------------------------------------------------------- sample prices (no market data needed)
def test_sample_market_runs_and_is_deterministic():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
    from try_sample import sample_market
    from trader.engine import Simulation
    m = sample_market(days=10, seed=1)
    a = Simulation(m, AgentConfig(seed=3), record=False).run()
    b = Simulation(sample_market(days=10, seed=1), AgentConfig(seed=3), record=False).run()
    assert m.bars.tdate.nunique() == 10 and a.broker.trades
    assert a.broker.realized == b.broker.realized
    twin = Simulation(m, AgentConfig(bias=BiasConfig.disciplined()), record=False).run()
    assert not twin.counts and all(t["origin"] == "plan" for t in twin.broker.trades)
