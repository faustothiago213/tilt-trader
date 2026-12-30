"""All tunable parameters in one place.

Serac challenge rules (Nov 3 email) and Tyson Jensen's changes (Dec 20) that these defaults encode:
  * one simple, always-consistent entry rule (the signal doesn't matter; what happens after entry does)
  * every trade starts with a 7-12 point stop and target; after entry the trader can drag either as far as it likes
  * when the pain gets too high it exits at double, triple or more the planned loss (never less than double),
    then often jumps the other way with no signal
  * up to 2 ES contracts at a time, usually 1
  * no daily loss limit (more data if it keeps trading)
  * no slippage or commission (Serac applies costs on their side)
  * backtest 1.5 years, then forward-test the last 6 months with no optimization

History. Until Dec 28, 2026 every habit had a hand-set chance (re-tuned twice on the backtest, Dec 27 and Dec 28, with
the pain point fixed in between so it never falls below 2x). On Dec 30, 2026, at the user's request, those hand-set
chances were replaced by learning (learner.py, LearnConfig): the trader now learns how often to give in to each habit
from its own trades. The entry rule, the 7-12 point brackets and the pain point carry over unchanged.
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
    # pain point and the levels at which a habit is even on offer (how often it gives in is learned, see LearnConfig)
    pain_min_r: float = 2.0           # pain point: the loss (in multiples of planned risk) at which it dumps the trade;
                                      # never below double the planned loss (Serac: "double, triple, or much more")
    pain_max_r: float = 3.4
    pain_fear_pull: float = 1.0       # how strongly fear pulls the pain point down toward pain_min_r (1.0: at full fear it
                                      # dumps at exactly 2x)
    cut_min_r: float = 0.15           # a winner is "grabbable" once the open profit reaches this many R
    add_at_r: float = 0.8             # averaging down is on offer each time the loss grows by another 0.8R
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
    """Which habits the trader can learn: 1 = on (how often it gives in is learned from its own trades), 0 = off
    (it always follows the plan there). FOMO chasing and strategy hopping stay off because Serac asks for one
    consistent entry signal. The ablation switches one habit off at a time; the disciplined twin has them all off."""
    loss_aversion: float = 1.0        # drag / pull the stop, average down, hold overnight
    disposition: float = 1.0          # grab a small profit before the target
    fomo: float = 0.0
    revenge: float = 1.0              # jump back in after a loss (same way or the other way)
    overconfidence: float = 1.0       # push the target, take a third trade, double up when confident
    strategy_hopping: float = 0.0
    risk_escalation: float = 1.0      # double up when deep in a drawdown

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
class LearnConfig:
    """How the trader learns its habits (see learner.py). The prospect-theory numbers are the published ones."""
    pt_lambda: float = 2.25           # losses feel 2.25x as strong as gains (Tversky & Kahneman 1992)
    pt_alpha: float = 0.88            # gains flatten out (a sure small gain beats a gamble for a bigger one)
    pt_beta: float = 0.88             # losses flatten out (a gamble beats a sure loss)
    pt_scale: float = 100.0           # one felt unit = how winning $100 feels
    present_bias: float = 0.55        # a result felt later counts 0.55x one felt now (quasi-hyperbolic beta, Laibson 1997;
                                      # published estimates run from about 0.4 to 0.9; a beginner sits at the impulsive end)
    eta_confirm: float = 0.30         # learning rate when a result says its choice was right
    eta_disconfirm: float = 0.15      # ... and when it says the choice was wrong (confirmation bias, Palminteri et al. 2017)
    temperature: float = 0.75         # how inconsistent its choices are, in felt units
    prior: float = 0.0                # where every learned value starts: no experience yet
    discipline: float = 1.5           # constant pull of the written plan, in felt units (it knows the rules)
    mood: float = 2.0                 # how far fear, hope, tilt, greed and confidence can push a choice, in felt units
    capitulation: float = 1.5         # after a pain exit: "I was wrong, it's going the other way" (pull to flip, felt units)
    attention_cut: float = 0.75       # chance per 5-minute bar that it even thinks about grabbing an open profit
    # present_bias, temperature, discipline, mood, capitulation and attention_cut were tuned on the backtest only
    # (scripts/tune_learning.py, 9,256 backtest runs on tuning seeds 1000-1199; reports/tune_learning_log.csv)
    frozen: bool = False              # True = stop learning (checks the forward test with only what it knew at the start)


@dataclass
class AgentConfig:
    plan: PlanConfig = field(default_factory=PlanConfig)
    risk: RiskDeskConfig = field(default_factory=RiskDeskConfig)
    bias: BiasConfig = field(default_factory=BiasConfig)
    learn: LearnConfig = field(default_factory=LearnConfig)
    seed: int = 7
    name: str = "emotional"
