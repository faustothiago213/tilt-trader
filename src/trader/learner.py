"""How TILT learns its habits from its own trades (reinforcement learning with a beginner's biases).

Nobody tells the agent how often to drag a stop, grab a small profit or jump back in after a loss. Every time it
faces one of those choices it can follow its plan or give in to the habit, and for each habit it keeps one learned
number: how much better giving in has FELT than following the plan, on its own past trades. After every result the
number moves toward what just happened, and the chance of giving in next time rises or falls with it. A novice starts
out mostly following its plan; the habits grow (or fade) from experience.

Three things make it learn like a beginner rather than like a professional:

* It learns from how a result feels, not from the dollars (prospect theory, Tversky and Kahneman 1992). Losses feel
  2.25 times as strong as gains, and both flatten out, so a sure loss feels worse than a gamble that could lose more,
  and a sure small gain feels better than a gamble for a bigger one. That alone makes holding losers and cutting
  winners feel right.
* Confirmation bias (Palminteri et al. 2017): a result that says its choice was right moves the number three times
  as much as a result that says it was wrong.
* Present bias (Laibson 1997): a result it will only feel later counts for less than one it feels right now. Taking
  a stop means feeling the loss now; dragging it pushes the feeling into the future, where it weighs less. Grabbing a
  small profit means feeling the win now instead of later. That is the disposition effect: sell winners early, sit on
  losers.
* A short memory: a high learning rate, so the last few results count most.

Hindsight comes from watching what the other choice would have done: "if I had held, it would have come back", "if I
had sold, I'd have kept the profit". The other branch is played out second by second on the tape as time passes (a
Watch), so the agent never learns anything before the market has actually shown it.
"""
from __future__ import annotations
import heapq
import math
from dataclasses import dataclass, field

# The habits it can learn, one learned value each. Keys are short because they go into every day's record.
HABITS = {
    "drag0":     ("Drags its stop (first time price hits it)", "loss_aversion"),
    "drag1":     ("Drags its stop a second time", "loss_aversion"),
    "drag2":     ("Drags its stop again (3rd time or more)", "loss_aversion"),
    "remove":    ("Pulls the stop off completely", "loss_aversion"),
    "add":       ("Averages down on a loser", "loss_aversion"),
    "overnight": ("Holds a losing day trade overnight", "loss_aversion"),
    "cut":       ("Grabs a small profit before the target", "disposition"),
    "push":      ("Pushes the target further away", "overconfidence"),
    "extra":     ("Takes a third trade the plan doesn't allow", "overconfidence"),
    "size":      ("Doubles up to 2 contracts", "overconfidence"),
    "rev_same0": ("Jumps back in the same way after a loss", "revenge"),
    "rev_flip0": ("Jumps in the other way after a loss", "revenge"),
    "rev_same1": ("Jumps back in the same way after a pain exit", "revenge"),
    "rev_flip1": ("Jumps in the other way after a pain exit", "revenge"),
}


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x)) if x > -40 else 0.0


@dataclass
class Watch:
    """A 'what if' the trader keeps an eye on after a choice. One branch (the one it took) has a known result;
    the other is a position it did not take, played out on the 1-second tape until a stop, a target or the next
    15:55 flat. Both results go into the learned value of the habit."""
    key: str
    chose_habit: bool          # did it give in to this habit (True) or not (False)?
    habit_is_cf: bool          # is the watched (not taken) branch the habit branch?
    side: int
    qty: int
    entry: float               # price the watched position is marked against
    stop: float | None
    target: float | None
    k: int                     # next 1-second index to scan
    ref: float = 0.0           # reference point in $ (the loss it is trying to win back, for revenge trades)
    now: str | None = None     # which branch would have been felt immediately ("habit", "plan" or None: both later)
    known: float | None = None # $ result of the branch it took (None until that trade is closed)
    k_known: int = 0
    cf: float | None = None    # $ result of the watched branch (None until the tape has played it out)
    k_cf: int = 0


@dataclass(order=True)
class _Pending:
    k: int                     # 1-second index at which the result is known
    seq: int
    key: str = field(compare=False)
    A: float = field(compare=False)
    chose_habit: bool = field(compare=False)


class Learner:
    def __init__(self, lc, state=None):
        self.lc = lc
        self.H = {k: lc.prior for k in HABITS}
        self.n = {k: 0 for k in HABITS}
        if state:
            self.H.update(state.get("H", {}))
            self.n.update(state.get("n", {}))
        self._q: list[_Pending] = []
        self._seq = 0
        self.sA = {k: 0.0 for k in HABITS}      # diagnostics: sum of lessons and how often it gave in, per habit
        self.nh = {k: 0 for k in HABITS}
        self.n0 = dict(self.n)                  # lessons learned before this run (carried in with the state)
        self.asked = {k: 0 for k in HABITS}     # diagnostics for this run: times the habit was on offer ...
        self.took = {k: 0 for k in HABITS}      # ... and times it gave in (no effect on any decision)
        self.right = {k: 0 for k in HABITS}     # lessons in which giving in felt better than the plan

    # ---------------------------------------------------------------- feel and choose
    def felt(self, x):
        """How a result of $x feels (prospect theory value function, in units of 'winning $100')."""
        s = x / self.lc.pt_scale
        return s ** self.lc.pt_alpha if s >= 0 else -self.lc.pt_lambda * (-s) ** self.lc.pt_beta

    def choose(self, rng, opts):
        """opts: [(name, key, mood)] habit options; following the plan is always an option worth 0.
        A habit is worth its learned value plus a mood term (fear, hope, tilt, greed, confidence right now), minus the
        constant pull of the plan (discipline). Returns 'plan' or the chosen habit's name. Uses exactly one random draw."""
        T, D = self.lc.temperature, self.lc.discipline
        logits = [0.0] + [(self.H[key] + mood - D) / T for _, key, mood in opts]
        top = max(logits)
        w = [math.exp(x - top) for x in logits]
        u = rng.random() * sum(w)
        for _, key, _ in opts:
            self.asked[key] += 1
        if u < w[0]:
            return "plan"
        acc = w[0]
        for (name, key, _), wi in zip(opts, w[1:]):
            acc += wi
            if u < acc:
                self.took[key] += 1
                return name
        self.took[opts[-1][1]] += 1
        return opts[-1][0]

    def decisions(self):
        """This run: {habit: [times it gave in, times on offer, lessons learned, lessons where giving in felt better]}."""
        return {k: [self.took[k], self.asked[k], self.n[k] - self.n0[k], self.right[k]] for k in HABITS}

    def p(self, key, mood=0.0):
        """Chance of giving in to a habit when it is the only habit on offer, at a given mood."""
        return sigmoid((self.H[key] + mood - self.lc.discipline) / self.lc.temperature)

    # ---------------------------------------------------------------- learn
    def queue(self, k, key, A, chose_habit):
        """A result that becomes known at 1-second index k: A = how much better the habit felt than the plan."""
        if self.lc.frozen:
            return
        self._seq += 1
        heapq.heappush(self._q, _Pending(int(k), self._seq, key, float(A), bool(chose_habit)))

    def apply_until(self, k_now):
        """Learn from every result known strictly before k_now. Returns [(key, A, change, chose_habit)] for narration."""
        out = []
        while self._q and self._q[0].k < k_now:
            e = heapq.heappop(self._q)
            out.append((e.key, e.A, self.update(e.key, e.A, e.chose_habit), e.chose_habit))
        return out

    def update(self, key, A, chose_habit):
        delta = A - self.H[key]
        confirms = (delta > 0) == chose_habit           # the result says its choice was right
        eta = self.lc.eta_confirm if confirms else self.lc.eta_disconfirm
        self.H[key] += eta * delta
        self.n[key] += 1
        self.sA[key] += A
        self.nh[key] += chose_habit
        self.right[key] += A > 0
        return eta * delta

    def later(self, x):
        """How a result of $x that will only be realized later feels right now (present bias)."""
        return self.lc.present_bias * self.felt(x)

    def resolve(self, w: Watch):
        """Both branches of a watch are known: queue the lesson."""
        habit, plan = (w.cf, w.known) if w.habit_is_cf else (w.known, w.cf)
        fh = self.felt(w.ref + habit) if w.now == "habit" else self.later(w.ref + habit)
        fp = self.felt(w.ref + plan) if w.now == "plan" else self.later(w.ref + plan)
        self.queue(max(w.k_cf, w.k_known), w.key, fh - fp, w.chose_habit)

    # ---------------------------------------------------------------- state
    def state(self):
        return dict(H={k: round(v, 6) for k, v in self.H.items()}, n=dict(self.n))

    def snapshot(self):
        """Chance of giving in to each habit at a calm mood (what experience alone has taught it). A flip after a pain
        exit always comes with the urge to capitulate, so that one includes it."""
        return {k: round(self.p(k, self.lc.capitulation if k == "rev_flip1" else 0.0), 3) for k in HABITS}
