"""The trader's emotional state. Every variable is 0..1 and drifts back toward a baseline."""
from __future__ import annotations
from dataclasses import dataclass, asdict

BASE = dict(confidence=0.5, fear=0.2, greed=0.2, tilt=0.0, hope=0.0, stress=0.0)


def clip(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


@dataclass
class Psyche:
    confidence: float = 0.5   # belief in own skill
    fear: float = 0.2         # fear of losing (money / open profit)
    greed: float = 0.2        # FOMO / desire for action
    tilt: float = 0.0         # anger, need to "get it back"
    hope: float = 0.0         # denial while holding a loser
    stress: float = 0.0       # account drawdown pressure
    habit: float = 0.0        # learned (reinforced) habit of refusing to take losses
    win_streak: int = 0
    loss_streak: int = 0
    mode: str = "plan"
    mode_losses: int = 0
    mode_wins: int = 0
    mode_since: object = None

    def snapshot(self):
        d = {k: round(v, 3) for k, v in asdict(self).items() if isinstance(v, float)}
        d.update(win_streak=self.win_streak, loss_streak=self.loss_streak, mode=self.mode)
        return d

    # --- dynamics -------------------------------------------------------------------------------
    def tick(self):
        """Per 5-minute bar drift back toward baseline."""
        self.confidence += (BASE["confidence"] - self.confidence) * 0.003
        self.fear += (BASE["fear"] - self.fear) * 0.02
        self.greed += (BASE["greed"] - self.greed) * 0.02
        self.tilt *= 0.975

    def new_day(self):
        self.tilt *= 0.35
        self.fear = clip(self.fear * 0.7 + 0.06)
        self.greed = clip(self.greed * 0.6 + 0.08)
        self.hope *= 0.5

    def set_stress(self, dd_frac):
        """dd_frac: drawdown from the equity peak as a fraction of the stress reference ($50,000)."""
        self.stress = clip(dd_frac / 0.15)
        self.fear = clip(max(self.fear, 0.15 + 0.35 * self.stress))

    def on_win(self, r, pnl):
        self.win_streak += 1; self.loss_streak = 0
        self.confidence = clip(self.confidence + 0.06 + 0.035 * min(self.win_streak, 5) + 0.02 * min(r, 3))
        self.greed = clip(self.greed + 0.06)
        self.fear = clip(self.fear - 0.08)
        self.tilt *= 0.4
        self.mode_wins += 1; self.mode_losses = 0

    def on_loss(self, r, pnl):
        self.loss_streak += 1; self.win_streak = 0
        self.confidence = clip(self.confidence - 0.07 - 0.02 * min(abs(r), 3))
        self.fear = clip(self.fear + 0.08 + 0.04 * min(abs(r), 3))
        self.tilt = clip(self.tilt + 0.22 + 0.10 * min(abs(r), 3) + 0.05 * min(self.loss_streak, 4))
        self.mode_losses += 1; self.mode_wins = 0

    def on_missed_move(self, size_datr):
        self.greed = clip(self.greed + 0.12 * size_datr)

    def holding(self, r_open):
        """While in a trade: a loser breeds hope (denial); a winner breeds fear of giving it back."""
        if r_open < 0:
            self.hope = clip(0.25 + 0.35 * min(-r_open, 2) * (1 - 0.5 * self.fear) + 0.2 * self.tilt)
        else:
            self.hope *= 0.8
            self.fear = clip(self.fear + 0.01 * min(r_open, 2))

    @property
    def overconfident(self):
        return self.confidence > 0.72
