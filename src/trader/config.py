"""All tunable parameters in one place. Bias intensities are 0..1 (0 = bias switched off).

Serac challenge rules (Nov 3 email) and Tyson Jensen's changes (Dec 20) that these defaults encode:
  * one simple, always-consistent entry rule (the signal doesn't matter; what happens after entry does)
  * every trade starts with a 7-12 point stop and target; after entry the trader can drag either as far as it likes
  * when the pain gets too high it exits at double, triple or more the planned loss (never less than double),
    then often jumps the other way with no signal
  * up to 2 ES contracts at a time, usually 1
  * no daily loss limit (more data if it keeps trading)
  * no slippage or commission (Serac applies costs on their side)
  * backtest 1.5 years, then forward-test the last 6 months once with no optimization

Re-tuned on Dec 27, 2026 at the user's request, on the backtest window only (scripts/retune.py, log in
reports/retune_log.csv): entry window 09:35-11:00, stop 0.20 x daily ATR, drag_base 0.70, add_p 1.00.
Each change had to move both halves of the backtest the same way. Bias intensities were not changed.

Rule fix on Dec 28, 2026 (audit against Serac's Nov 3 email, "it may exit with double, triple, or much more than
planned"): the pain point never falls below 2x the planned loss. Before, fear could pull it down to about 1.2x.

Second re-tune on Dec 28, 2026 at the user's request (the fix had taken the backtest to -$68.77 per contract, short of
Tyson's $100): again on the backtest window only, with fresh tuning seeds (1300-1899), keeping a change only if both
halves lost more. Kept: fear pulls the pain point all the way to 2x when the trader is most afraid (pain_fear_pull
0.35 -> 1.0, still never below 2x), initial stop 0.17 x daily ATR (was 0.20), winners cut from +0.15R (was +0.25R).
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict

# Test windows on Serac's up-to-date 7-year file (Databento GLBX.MDP3 ES, 2019-12-26 .. 2026-12-25).
# Serac: backtest 1.5 years, then forward-test the last 6 months once, with no optimization.
FORWARD_START = "2026-06-26"    # last 6 months: 2026-06-26 .. 2026-12-24 (last session in the file)
BACKTEST_START = "2024-12-26"   # the 1.5 years before the forward window

BIASES = ["loss_aversion", "disposition", "fomo", "revenge", "overconfidence", "strategy_hopping", "risk_escalation"]
BIAS_LABELS = {
    "loss_aversion": "Lets losers run",
    "disposition": "Cuts winners short",
    "fomo": "Chases the market (FOMO)",
    "revenge": "Revenge trading",
    "overconfidence": "Overconfidence",
    "strategy_hopping": "Abandons strategy",
    "risk_escalation": "Escalates risk",
}


@dataclass
class PlanConfig:
    """The trader's written plan and how it reacts once in a trade."""
    entry: str = "fade"               # "fade": top/bottom picking; "orb": opening-range breakout; "chase": 1-hour breakout
    fade_z: float = 0.20              # "fade": stretch from VWAP (in daily ranges) that triggers a top/bottom pick
    fade_bod_min: int = 1             # "fade": entry window, in 5-minute bars after 09:30 (1 = 09:35)
    fade_bod_max: int = 18            # (18 = 11:00): fades the opening move (re-tuned Dec 27 from 09:45-12:00)
    fade_burst: float = 0.0           # "fade": minimum 1-hour move (in daily ranges) before it fades
    or_minutes: int = 30
    last_entry_bar: int = 30          # "orb": no new plan entries after 12:00 ET
    stop_cap_datr: float = 0.25       # "orb": stop = min(opening range, 0.25 x daily ATR) before the 7-12 clip
    bracket_min: float = 7.0          # Serac rule: every initial stop and target is 7-12 points
    bracket_max: float = 12.0
    stop_datr: float = 0.17           # "fade"/"chase": initial stop = 0.17 x daily ATR, clipped to 7-12 points (0.15, then 0.20)
    target_r: float = 1.2             # initial target = 1.2 x stop distance (also clipped to 7-12)
    max_stop_drag_r: float | None = None   # None = stops can be dragged as far as the trader likes (Tyson, Dec 20)
    flatten_bar: int = 76             # decision at the close of the 15:50 bar -> flat by 15:55
    base_contracts: int = 1           # usually 1 contract
    max_plan_trades_per_day: int = 2
    # emotional reactions once in a trade
    drag_base: float = 0.70           # base chance of dragging the stop when price touches it (was 0.45)
    pain_min_r: float = 2.0           # pain point: the loss (in multiples of planned risk) at which it dumps the trade;
                                      # never below double the planned loss (Serac: "double, triple, or much more")
    pain_max_r: float = 3.4
    pain_fear_pull: float = 1.0       # how strongly fear pulls the pain point down toward pain_min_r (1.0: at full fear it
                                      # dumps at exactly 2x; was 0.35)
    breakeven_p: float = 0.00         # chance per bar of switching to "just get me out at break-even" after a deep drawdown
    cut_min_r: float = 0.15           # cuts winners short once the open profit reaches this many R (was 0.25)
    cut_base: float = 0.10            # base chance per 5-minute bar of grabbing that small profit (fear and losses add to it)
    add_p: float = 1.00               # averaging-down propensity (the usual source of a 2nd contract; was 0.60)
    add_at_r: float = 0.8             # averages down once the trade is this many R underwater
    size_up_p: float = 0.08           # chance an emotion actually adds the second contract when it pushes for one
    revenge_double_p: float = 0.2     # chance a revenge trade is doubled
    revenge_flip: float = 0.5         # chance an ordinary revenge trade reverses direction
    panic_flip: float = 0.85          # after a pain exit it usually jumps the other way, no signal
    max_revenge_per_day: int = 2


@dataclass
class RiskDeskConfig:
    """Account rules the trader cannot override."""
    start_equity: float = 100_000.0           # big enough that no test run ever goes below zero (it keeps trading)
    stress_ref: float = 50_000.0              # stress is felt in dollars: it peaks at a $7,500 drawdown (15% of this)
    daily_loss_limit: float | None = None     # None: no daily loss limit (Tyson, Dec 20: more data if it keeps trading)
    max_contracts: int = 2                    # Serac rule: up to 2 ES contracts at a time, adds included
    overnight_margin: float = 15_000.0        # per contract, to carry a position past 17:00 ET
    drawdown_restriction: bool = False        # off: no 1-contract restriction after a drawdown
    rage_quit_breaks: bool = False            # off: the trader never sits out sessions
    restricted_equity_frac: float = 0.80      # (only if drawdown_restriction) below 80% of starting equity -> 1 lot
    restricted_days: int = 15
    trailing_dd: float = 7_500.0


@dataclass
class BiasConfig:
    """The character for Serac's run. FOMO chasing and strategy hopping are off because Serac asks for one
    consistent entry signal. Holding losers and cutting winners run at full strength; revenge trading and
    overconfidence show up regularly but not on every trade; risk escalation is light. Chosen on the backtest only."""
    loss_aversion: float = 1.0
    disposition: float = 1.0
    fomo: float = 0.0
    revenge: float = 0.5
    overconfidence: float = 0.5
    strategy_hopping: float = 0.0
    risk_escalation: float = 0.25

    @classmethod
    def disciplined(cls):
        return cls(**{b: 0.0 for b in BIASES})

    def without(self, bias: str):
        d = asdict(self); d[bias] = 0.0
        return BiasConfig(**d)

    def scaled(self, k: float):
        return BiasConfig(**{b: min(1.0, k) if v > 0 else 0.0 for b, v in asdict(self).items()})

    def active(self):
        return [b for b, v in asdict(self).items() if v > 0]


@dataclass
class AgentConfig:
    plan: PlanConfig = field(default_factory=PlanConfig)
    risk: RiskDeskConfig = field(default_factory=RiskDeskConfig)
    bias: BiasConfig = field(default_factory=BiasConfig)
    seed: int = 7
    name: str = "emotional"
