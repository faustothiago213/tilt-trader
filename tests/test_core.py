"""Fast unit tests on synthetic data, plus slower integration checks against the processed dataset."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
import pandas as pd
import pytest

from trader.data import Market, add_features, build_bars, PROC
from trader.execution import walk, market_fill, SLIPPAGE_TICKS, COMMISSION_RT, TRADE_THROUGH_TICKS
from trader.broker import Broker, Position, Fill
from trader.config import AgentConfig, BiasConfig, RiskDeskConfig, LearnConfig, BIASES
from trader.learner import Learner, HABITS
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


# ---------------------------------------------------------------- learning
def test_felt_value_is_prospect_theory_with_present_bias():
    L = Learner(LearnConfig())
    assert L.felt(0) == 0
    assert L.felt(-100) == pytest.approx(-2.25 * L.felt(100))           # losses loom 2.25x larger
    assert L.felt(200) < 2 * L.felt(100)                                  # gains flatten out (risk averse)
    assert L.felt(-200) > 2 * L.felt(-100)                                # losses flatten out (risk seeking)
    assert L.later(-500) == pytest.approx(LearnConfig().present_bias * L.felt(-500))   # a loss felt later hurts less now


def test_confirmation_bias_in_updates():
    def after(A, chose):
        L = Learner(LearnConfig())
        L.update("cut", A, chose)
        return L.H["cut"]
    assert after(2.0, True) == pytest.approx(0.30 * 2.0)                  # it gave in and the habit paid: learns fast
    assert after(2.0, False) == pytest.approx(0.15 * 2.0)                 # it held back and the habit would have paid: slow
    assert after(-2.0, False) == pytest.approx(-0.30 * 2.0)               # it held back and was right: fast
    assert after(-2.0, True) == pytest.approx(-0.15 * 2.0)                # it gave in and was wrong: slow


def test_lessons_wait_for_the_tape_and_frozen_learner_never_changes():
    L = Learner(LearnConfig())
    L.queue(100, "drag0", 5.0, True)
    assert L.apply_until(100) == [] and L.H["drag0"] == 0.0               # known at second 100: not usable at 100
    assert len(L.apply_until(101)) == 1 and L.H["drag0"] > 0
    F = Learner(LearnConfig(frozen=True), state=L.state())
    F.queue(0, "drag0", -50.0, True); F.apply_until(10 ** 9)
    assert F.H == L.H


def test_choice_follows_learned_value_and_mood():
    import random
    L = Learner(LearnConfig())
    L.H["drag0"] = 20.0
    assert sum(L.choose(random.Random(s), [("drag", "drag0", 0.0)]) == "drag" for s in range(200)) > 190
    L.H["drag0"] = -20.0
    assert sum(L.choose(random.Random(s), [("drag", "drag0", 0.0)]) == "drag" for s in range(200)) < 10
    assert L.p("cut", mood=3.0) > L.p("cut") and set(L.snapshot()) == set(HABITS)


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
def test_live_runner_carries_learned_state():
    """The live demo starts from what the official seed learned in the backtest, and then trades like the forward test."""
    import asyncio, copy, json, os
    from trader.data import load_market
    from trader.engine import Simulation
    from trader.feeds import ReplayFeed
    from trader.live import LiveRunner, history_before
    states = os.path.join(os.path.dirname(__file__), "..", "reports", "learned_states.json")
    if not os.path.exists(states):
        pytest.skip("run scripts/run_all.py first")
    S = json.load(open(states))["0"]["backtest_end"]
    start, end = "2026-06-26", "2026-07-03"
    batch = Simulation(load_market(start=start, end=end), AgentConfig(seed=0), record=False, learner_state=copy.deepcopy(S)).run()
    h, off = history_before(start)
    r = LiveRunner(AgentConfig(seed=0), h, off, learner_state=copy.deepcopy(S))
    async def go():
        async for tick in ReplayFeed(start, end, speed=0):
            r.on_tick(*tick)
    asyncio.run(go())
    live_net = [round(t["net"], 2) for t in r.sim.broker.trades]
    assert live_net and live_net == [round(t["net"], 2) for t in batch.broker.trades][: len(live_net)]


@needs_data
def test_recording_does_not_change_decisions():
    from trader.data import load_market
    from trader.engine import Simulation
    m = load_market(start="2026-05-01", end="2026-07-01")
    a = Simulation(m, AgentConfig(seed=21), record=True).run().broker.trades
    b = Simulation(m, AgentConfig(seed=21), record=False).run().broker.trades
    assert [round(t["net"], 2) for t in a] == [round(t["net"], 2) for t in b]


@needs_data
def test_learning_never_uses_the_future():
    """Cutting the data short must not change anything the agent learned, or did, before the cut."""
    from trader.data import load_market
    from trader.engine import Simulation
    short = Simulation(load_market(start="2025-03-03", end="2025-04-14"), AgentConfig(seed=8), record=False).run()
    long = Simulation(load_market(start="2025-03-03", end="2025-05-12"), AgentConfig(seed=8), record=False).run()
    n = len(short.days) - 1                                               # the short run's last day ends early
    assert [d["learn"] for d in short.days[:n]] == [d["learn"] for d in long.days[:n]]
    cut = short.days[n]["date"]
    ts = [t for t in short.broker.trades if t["exit_time"][:10] < cut]
    assert [round(t["net"], 2) for t in ts] == [round(t["net"], 2) for t in long.broker.trades[:len(ts)]]
    assert any(abs(v - 0.0) > 1e-9 for v in long.learn.H.values())        # it did learn something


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
