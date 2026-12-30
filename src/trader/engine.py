"""Event-driven simulation: the learning trader agent vs. the market, one 5-minute bar at a time.

Each bar:
  1. Resting orders are resolved against the 1-second tape inside the bar. When price touches the
     trader's own stop, it chooses on the spot: take the stop, drag it further away, or pull it; when the
     loss reaches its pain point, it dumps the position at that second.
  2. The agent learns from every result the tape has now shown (its own trades, and the "what if" of
     the choices it didn't make), perceives the closed bar, updates its emotional state, and decides.
  3. Market orders fill at the first trade of the next bar.

Every habit is a choice made by the learner (learner.py): its chance comes from what experience has taught the
trader that habit is worth, plus its mood right now. Nothing about how often it drags a stop or cuts a winner is
set by hand.

Serac challenge rules (Nov 3 email + Tyson's Dec 20 changes) are enforced here and in config.py:
one simple, consistent entry rule; every trade starts with a 7-12 point stop and target, which the
trader can then drag as far as it likes; up to 2 contracts, usually 1; no daily loss limit; no
slippage or commission (Serac applies costs on their side).

Every decision is emitted as an event with the trader's thought, confidence and emotions, and every
trade carries the habits that shaped it so we can measure what each mistake cost.
"""
from __future__ import annotations
import math
import random
from collections import defaultdict
import numpy as np
import pandas as pd

from .config import AgentConfig, BIASES
from .broker import Broker, Position, Fill
from .data import Market, POINT_VALUE, ET, TICK
from .execution import walk, market_fill, COMMISSION_RT
from .learner import Learner, Watch, HABITS
from .narrator import Narrator, fmt_money, MODE_DESC
from .psyche import Psyche, clip

ALT_MODES = ["fader", "scalper", "momentum"]
LESSON_FAMILY = {"drag0": "drag", "drag1": "drag", "drag2": "drag", "remove": "drag", "add": "add", "overnight": "overnight",
                 "cut": "cut", "push": "push", "extra": "extra", "size": "size",
                 "rev_same0": "revenge", "rev_same1": "revenge", "rev_flip0": "flip", "rev_flip1": "flip"}


class Simulation:
    def __init__(self, market: Market, cfg: AgentConfig, record=True, narrator: Narrator | None = None, learner_state=None):
        self.m, self.cfg = market, cfg
        self.B = cfg.bias
        self.rng = random.Random(cfg.seed)
        self.vrng = random.Random(cfg.seed + 10_007)   # narration-only randomness: never affects decisions
        self.narr = narrator or Narrator(seed=cfg.seed)
        self.broker = Broker(cfg.risk)
        self.psy = Psyche()
        self.learn = Learner(cfg.learn, state=learner_state)
        self.learns = bool(self.B.active())             # the disciplined twin has no habits to learn
        self.watches: list[Watch] = []
        self.flat_day = None
        self.record = record
        self.events, self.bars_out, self.days = [], [], []
        self.damage = defaultdict(float)      # bias -> cumulative $ impact (negative = cost)
        self.counts = defaultdict(int)        # bias -> number of times it fired
        self.bind(market)
        self.peak = cfg.risk.start_equity
        self.max_dd = 0.0
        self.day = None
        self.restricted_left = 0
        self.break_left = 0
        self.recent_days = []
        self.last_panic = False
        self.revenge_decided = True
        self.extra_decided = False

    def bind(self, market: Market, live: bool = False):
        """(Re)attach market arrays. Live mode calls this every bar as new data arrives (append-only)."""
        self.m = market
        b = market.bars
        self.n = len(b)
        self.idx = b.index
        g = lambda c: b[c].to_numpy()
        self.o, self.h, self.l, self.c = g("open"), g("high"), g("low"), g("close")
        self.rth, self.td, self.bod = g("rth"), g("tdate"), np.nan_to_num(g("bar_of_day"), nan=-1).astype(int)
        self.vwap, self.datr, self.trend = g("vwap"), g("datr"), np.nan_to_num(g("daily_trend"))
        self.orh, self.orl, self.ret12 = g("or_high"), g("or_low"), np.nan_to_num(g("ret_12"))
        self.dhi, self.dlo, self.contract = g("day_high"), g("day_low"), g("contract")
        if live:   # the session's last bar isn't known yet: use the regular 15:50 decision
            self.flat_at = np.full(self.n, self.cfg.plan.flatten_bar)
        else:      # historical: handles half-days (13:00 / 13:15 closes)
            bod_s = pd.Series(np.where(self.rth, self.bod, -1))
            last_bod = bod_s.groupby(self.td).transform("max").to_numpy()
            self.flat_at = np.minimum(self.cfg.plan.flatten_bar, last_bod - 1)

    # ------------------------------------------------------------------ helpers
    def real(self, px, i):
        return round(float(px) - float(self.m.offsets.get(self.contract[i], 0.0)), 2)

    def t_close(self, i):
        return (self.idx[i] + pd.Timedelta(minutes=5)).isoformat()

    def t_sec(self, k):
        return pd.Timestamp(int(self.m.s_ts[min(k, len(self.m.s_ts) - 1)]), tz="UTC").tz_convert(ET).isoformat()

    def emit(self, etype, i, t=None, **data):
        if self.record:
            self.events.append(dict(type=etype, t=t or self.t_close(i), **data))

    def think(self, kind, i, conf=None, tags=(), at=None, template=None, data=None, **ctx):
        if not self.record:
            return
        ctx.setdefault("mode", self.psy.mode)
        ctx["emotions"] = self.psy.snapshot()
        text = self.narr.say(template or kind, **ctx)   # template: wording only; the event keeps its kind
        self.emit("thought", i, t=at, kind=kind, text=text, tags=list(tags),
                  confidence=int(round(100 * clip(conf if conf is not None else self.psy.confidence))),
                  emotions=ctx["emotions"], **(data or {}))

    def fire(self, bias):
        self.counts[bias] += 1

    def _tick(self, px):
        return round(px / TICK) * TICK

    def _pain_px(self, pos):
        """Price at which the loss reaches the trader's pain point (rounded away from the entry, so rounding never
        cuts the pain short). None when the trader has no pain point (holding losers switched off)."""
        if self.B.loss_aversion <= 0 or not getattr(pos, "pain_r", None):
            return None
        raw = pos.avg - pos.side * pos.pain_r * pos.plan_risk_pts
        return (math.floor(raw / TICK + 1e-9) if pos.side > 0 else math.ceil(raw / TICK - 1e-9)) * TICK

    @staticmethod
    def _nearer(side, a, b):
        """Of two exit levels below a long (above a short), the one price reaches first."""
        if a is None or b is None:
            return a if b is None else b
        return max(a, b) if side > 0 else min(a, b)

    def _dragged_stop(self, pos):
        new = self._tick(pos.stop - pos.side * 1.0 * pos.plan_risk_pts)
        cap = self.cfg.plan.max_stop_drag_r
        if cap is not None:
            floor = pos.first_price - pos.side * cap * pos.plan_risk_pts
            new = max(new, floor) if pos.side > 0 else min(new, floor)
        return new

    # ------------------------------------------------------------------ main loop
    def run(self):
        for i in range(self.n):
            self.step(i)
        return self.finish()

    def step(self, i):
        """Process the close of bar i: learn what the tape has shown so far, resolve resting orders inside the bar,
        follow every open 'what if', learn again, then let the agent decide."""
        if self.td[i] != self.day:
            self._new_day(i)
        if i > 0:
            self._learn(i, self.m.bar_i0[i - 1])
        if self.broker.pos is not None and i > 0:
            self._resolve(i)
        self._follow_watches(i)
        self._learn(i, self.m.bar_i0[i])
        px = self.c[i]
        pos = self.broker.pos
        if pos is not None:
            ex = pos.side * (px - pos.first_price)
            pos.mfe, pos.mae = max(pos.mfe, ex), min(pos.mae, ex)
        eq = self.broker.equity(px)
        self.peak = max(self.peak, eq)
        dd = self.peak - eq
        self.max_dd = max(self.max_dd, dd)
        self.psy.set_stress(dd / self.cfg.risk.stress_ref)
        if self.rth[i] and not np.isnan(self.datr[i]) and not np.isnan(self.vwap[i]):
            self.psy.tick()
            if not self.day_locked:
                self._check_daily_limit(i)
            if not self.day_locked:
                self._decide(i)
            elif self.broker.pos is not None and self.bod[i] >= self.flat_at[i]:
                self._close(i, market_fill(self.m, self.m.bar_i0[i], -self.broker.pos.side), "eod")
        if self.record and (self.rth[i] or self.broker.pos is not None):
            self._record_bar(i)

    def finish(self):
        if self.broker.pos is not None:
            i = self.n - 1
            self._close(i, self.c[i], "end_of_data", t=self.t_close(i))
        self._end_day(self.n - 1)
        self.learn.apply_until(float("inf"))      # results the tape had shown by the end of the data
        return self

    # ------------------------------------------------------------------ learning
    def _watch(self, key, chose_habit, habit_is_cf, side, qty, entry, stop, target, k, known=None, k_known=0, ref=0.0, now=None):
        """Start following the branch it didn't take. now: which branch would have been felt immediately."""
        w = Watch(key, chose_habit, habit_is_cf, int(side), int(qty), float(entry), stop, target, int(k),
                  ref=float(ref), now=now, known=known, k_known=int(k_known))
        if self.learns and not self.cfg.learn.frozen:
            self.watches.append(w)
        return w

    def _follow_watches(self, i):
        """Play every open 'what if' forward through the seconds of bar i. A branch that hits nothing is closed at
        the next 15:55 flat, like a real day trade."""
        k1 = self.m.bar_i0[i]
        flat = bool(self.rth[i]) and self.bod[i] >= self.flat_at[i] and self.flat_day != self.td[i]
        if flat:
            self.flat_day = self.td[i]
        if not self.watches:
            return
        keep = []
        for w in self.watches:
            if w.cf is None:
                if w.k < k1:
                    hit = walk(self.m, w.k, k1, w.side, w.stop, w.target)
                    if hit:
                        w.cf, w.k_cf = w.side * (hit[1] - w.entry) * w.qty * POINT_VALUE, int(hit[0])
                    else:
                        w.k = int(k1)
                if w.cf is None and flat:
                    w.cf, w.k_cf = w.side * (market_fill(self.m, k1, -w.side) - w.entry) * w.qty * POINT_VALUE, int(k1)
            if w.cf is not None and w.known is not None:
                self.learn.resolve(w)
            else:
                keep.append(w)
        self.watches = keep

    def _learn(self, i, k_now):
        """Apply every lesson whose result was known before second k_now."""
        for key, A, change, chose in self.learn.apply_until(k_now):
            if self.record and abs(change) >= 0.5 and self.vrng.random() < 0.5:
                fam = LESSON_FAMILY[key]
                self.think("lesson", i, tags=[HABITS[key][1]],
                           template=f"lesson_{fam}_{'yes' if chose else 'no'}_{'pos' if A > 0 else 'neg'}",
                           data=dict(habit=key, learned=round(self.learn.p(key), 3), felt=round(A, 2)))

    def _learn_from_trade(self, pos, net, price, reason, k):
        """The trade is closed: every choice made during it gets its lesson, and every 'what if' that was waiting for
        this result can now be scored."""
        if not self.learns:
            return
        v, later = self.learn.felt, self.learn.later
        for d in pos.decisions:
            kind, key = d[0], d[1]
            if kind == "final":            # gave in to a habit instead of taking d[2] right then (felt now)
                A, chose = later(net) - v(d[2]), True
            elif kind in ("add", "size"):  # one more contract, at d[3] (add) or at the entry (size)
                chose = d[2]
                extra = pos.side * (price - (d[3] if kind == "add" else pos.first_price)) * POINT_VALUE
                A = (later(net) - later(net - extra)) if chose else (later(net + extra) - later(net))
            elif kind == "revenge":        # judged against the loss it was trying to win back
                A, chose = later(d[2] + net) - later(d[2]), True
            else:                          # "extra": a trade the plan wouldn't have taken at all
                A, chose = later(net), True
            self.learn.queue(k, key, A, chose)
        if pos.peak_net is not None and reason != "cut_winner":
            # hindsight: it could have grabbed pos.peak_net (felt right then) at the best moment and didn't
            self.learn.queue(k, "cut", v(pos.peak_net) - later(net), False)
        for w in pos.watches:
            w.known, w.k_known = net, int(k)

    # ------------------------------------------------------------------ day handling
    def _new_day(self, i):
        if self.day is not None:
            self._end_day(i - 1)
        self.day = self.td[i]
        self.day_start_realized = self.broker.realized
        self.day_locked = False
        self.plan_trades_today = 0
        self.trades_today = 0
        self.mode_trades_today = 0
        self.fomo_today = 0
        self.revenge_today = 0
        self.last_close_bar = -99
        self.last_loss = 0.0
        self.last_side = 0
        self.last_panic = False
        self.revenge_decided = True
        self.extra_decided = False
        self.missed_cooldown = -99
        self.psy.new_day()
        R = self.cfg.risk
        week = sum(self.recent_days[-5:])
        if self.break_left > 0:
            self.break_left -= 1
            self.day_locked = True
        elif R.rage_quit_breaks and week < -3 * (R.daily_loss_limit or 1500) * 0.9 and self.rng.random() < 0.6:
            self.break_left = self.rng.choice([1, 2])
            self.day_locked = True
            self.recent_days.clear()
            self.emit("break", i, days=self.break_left + 1)
            self.think("rage_quit", i, conf=0.15, pnl=fmt_money(week))
        if self.restricted_left > 0:
            self.restricted_left -= 1
        self._maybe_return_to_plan(i)
        if self.broker.pos is not None:
            self.broker.pos.overnight = True

    def _end_day(self, i):
        if self.day is None:
            return
        pnl = self.broker.realized - self.day_start_realized
        eq = self.broker.equity(self.c[i])
        rec = dict(date=str(self.day), pnl=round(pnl, 2), equity=round(eq, 2), trades=self.trades_today,
                   mode=self.psy.mode, locked=self.day_locked, **{k: round(v, 3) for k, v in self.psy.snapshot().items() if isinstance(v, float)})
        if self.learns:
            rec["learn"] = self.learn.snapshot()
        self.days.append(rec)
        self.recent_days.append(pnl)
        if self.record and self.trades_today:
            self.emit("journal", i, text=self.narr.journal(pnl, eq), pnl=round(float(pnl), 2), equity=round(float(eq), 2), date=str(self.day))

    @property
    def daily_limit(self):
        lim = self.cfg.risk.daily_loss_limit
        return None if lim is None else lim * (0.5 if self.restricted else 1.0)

    @property
    def restricted(self):
        return self.restricted_left > 0

    # ------------------------------------------------------------------ resting orders
    def _risk_level(self, pos):
        """Price at which a daily loss limit would liquidate (None when there is no daily limit)."""
        if self.daily_limit is None:
            return None
        allowance = self.daily_limit + (self.broker.realized - self.day_start_realized) - COMMISSION_RT * pos.qty
        return pos.avg - pos.side * max(allowance, 0) / (pos.qty * POINT_VALUE)

    def _resolve(self, i):
        """Walk the 1-second tape inside bar i. When price touches the trader's own stop, it chooses on the spot (take
        it, drag it, or pull it); when the loss reaches its pain point, it dumps the position."""
        pos = self.broker.pos
        i0, i1 = self.m.bar_i0[i - 1], self.m.bar_i1[i - 1]
        k0 = i0
        while True:
            risk_px = self._risk_level(pos)
            stop, reason = risk_px, "risk_desk"
            if pos.stop is not None and (risk_px is None or pos.side * (pos.stop - risk_px) >= 0):
                stop, reason = pos.stop, "stop"
            pain_px = self._pain_px(pos)
            if pain_px is not None and (stop is None or pos.side * (pain_px - stop) > 0):   # the pain point comes first
                stop, reason = pain_px, "panic"
            hit = walk(self.m, k0, i1, pos.side, stop, getattr(pos, "target", None))
            if not hit:
                return
            k, fill, why = hit
            if why == "stop" and reason == "panic":
                self.last_panic = True
                self._close(i, fill, "panic", t=self.t_sec(k), k=k)
                return
            if why == "stop" and reason == "stop" and pos.stop_moves < 12:
                choice = self._stop_choice(i, k, pos, fill)
                if choice != "plan":
                    if choice == "drag":
                        pos.stop = self._dragged_stop(pos)
                        pos.stop_moves += 1
                    else:
                        pos.stop = None
                    pos.tags.add("loss_aversion"); pos.exit_tags.append("loss_aversion"); self.fire("loss_aversion")
                    if choice == "drag":
                        self.think("stop_widen", i, conf=self.psy.confidence * 0.9, tags=["loss_aversion"], at=self.t_sec(k),
                                   stop=self.real(pos.stop, i), upnl=fmt_money(pos.upnl(float(self.m.s_close[k]))))
                    else:
                        self.think("stop_cancel", i, conf=0.3, tags=["loss_aversion"], at=self.t_sec(k))
                    k0 = k
                    continue
            self._close(i, fill, reason if why == "stop" else "target", t=self.t_sec(k), k=k)
            return

    def _stop_choice(self, i, k, pos, fill):
        """Price is at its stop. Take it (the plan), drag it one planned risk further, or (after two drags) pull it."""
        if self.B.loss_aversion <= 0:
            return "plan"
        psy, lc = self.psy, self.cfg.learn
        new = self._dragged_stop(pos)
        opts = []
        if pos.side * (pos.stop - new) > TICK / 2:
            opts.append(("drag", f"drag{min(pos.stop_moves, 2)}", lc.mood * (0.5 * psy.hope + 0.3 * psy.tilt + 0.2 * psy.fear)))
        if pos.stop_moves >= 2:
            opts.append(("remove", "remove", lc.mood * psy.tilt))
        if not opts:
            return "plan"
        choice = self.learn.choose(self.rng, opts)
        take = pos.side * (fill - pos.avg) * pos.qty * POINT_VALUE        # what taking the stop pays
        if choice == "plan":
            pain = self._pain_px(pos)
            for name, key, _ in opts:                                       # "what if I had given it more room?"
                stop = self._nearer(pos.side, new if name == "drag" else None, pain)
                self._watch(key, False, True, pos.side, pos.qty, pos.avg, stop, pos.target, k, known=take, k_known=k, now="plan")
        else:
            pos.decisions.append(("final", next(key for name, key, _ in opts if name == choice), take))
        return choice

    def _check_daily_limit(self, i):
        if self.daily_limit is None:
            return
        pnl = self.broker.realized - self.day_start_realized
        if self.broker.pos is not None:
            pnl += self.broker.pos.upnl(self.c[i])
        if pnl <= -self.daily_limit:
            if self.broker.pos is not None:
                self._close(i, market_fill(self.m, self.m.bar_i0[i], -self.broker.pos.side), "risk_desk")
            self.day_locked = True

    # ------------------------------------------------------------------ decision making
    def _decide(self, i):
        if self.broker.pos is not None:
            self._manage(i)
        elif self.bod[i] < self.flat_at[i] - 2:
            self._look_for_entry(i)

    def _manage(self, i):
        pos, psy, B, P, lc = self.broker.pos, self.psy, self.B, self.cfg.plan, self.cfg.learn
        px, bod = self.c[i], self.bod[i]
        r = pos.r_multiple(px)
        psy.holding(r)
        upnl = pos.upnl(px)
        k_next = self.m.bar_i0[i]
        exit_px = market_fill(self.m, k_next, -pos.side)                     # what a market exit now would get
        net_now = pos.side * (exit_px - pos.avg) * pos.qty * POINT_VALUE
        if bod == 0 and pos.overnight:
            self.think("gap_overnight", i, price=self.real(px, i), upnl=fmt_money(upnl))
        # --- end of day: flatten, or carry a loser overnight ---------------------------------------------------
        if bod >= self.flat_at[i]:
            eq = self.broker.equity(px)
            can_carry = eq >= self.cfg.risk.overnight_margin * pos.qty and not self.restricted
            if r < -0.3 and can_carry and B.loss_aversion > 0:
                if self.learn.choose(self.rng, [("hold", "overnight", lc.mood * psy.hope)]) == "hold":
                    pos.overnight = True
                    pos.decisions.append(("final", "overnight", net_now))
                    pos.tags.add("loss_aversion"); pos.exit_tags.append("loss_aversion"); self.fire("loss_aversion")
                    self.think("hold_overnight", i, conf=psy.confidence * 0.8, tags=["loss_aversion"], upnl=fmt_money(upnl), qty=pos.qty)
                    return
                self._watch("overnight", False, True, pos.side, pos.qty, pos.avg, self._nearer(pos.side, pos.stop, self._pain_px(pos)),
                            pos.target, k_next, known=net_now, k_known=k_next, now="plan")   # "what if I had held it?"
            self._close(i, exit_px, "eod")
            return
        rng = self.rng
        if r < 0:
            # --- a loser: average down? ----------------------------------------------------------------------
            maxc = self.broker.max_contracts(self.broker.equity(px), self.restricted)
            level = int(-r / P.add_at_r)          # asks itself again each time the loss grows by another 0.8R
            if level > pos.add_level and pos.adds < 1 and pos.qty < maxc and B.loss_aversion > 0:
                pos.add_level = level
                fill = market_fill(self.m, k_next, pos.side)
                choice = self.learn.choose(rng, [("add", "add", lc.mood * 0.5 * (psy.hope + psy.tilt))])
                pos.decisions.append(("add", "add", choice == "add", fill))
                if choice == "add":
                    self.broker.add(self.t_close(i), 1, fill)
                    pos.size_tags["loss_aversion"] = pos.size_tags.get("loss_aversion", 0) + 1
                    pos.tags.add("loss_aversion"); self.fire("loss_aversion")
                    self.emit("add", i, side=pos.side, qty=1, price=self.real(fill, i), total=pos.qty, tags=["loss_aversion"])
                    self.think("average_down", i, conf=psy.confidence, tags=["loss_aversion"], add=1, qty=pos.qty,
                               avg=self.real(pos.avg, i), entry=self.real(pos.first_price, i), price=self.real(fill, i))
                    return
            if self.record and self.vrng.random() < 0.06:
                self.think("holding_loser", i, conf=psy.confidence * 0.8, upnl=fmt_money(upnl))
        else:
            mfe_r = pos.mfe / pos.plan_risk_pts
            giveback = 1.0 if (mfe_r > 0.8 and r < 0.6 * mfe_r) else 0.0
            # --- close to the target: push it further away? ---------------------------------------------------
            tgt = pos.target
            if tgt is not None and B.overconfidence > 0 and pos.push_seen != tgt and pos.side * (tgt - px) / pos.plan_risk_pts < 0.35:
                pos.push_seen = tgt
                oc = max(0.0, psy.confidence - 0.5) * 2
                choice = self.learn.choose(rng, [("push", "push", lc.mood * (0.5 * psy.greed + 0.5 * oc))])
                new = self._tick(tgt + pos.side * 0.75 * pos.plan_risk_pts)
                stop_now = self._nearer(pos.side, pos.stop, self._pain_px(pos))
                if choice == "push":
                    pos.watches.append(self._watch("push", True, False, pos.side, pos.qty, pos.avg, stop_now, tgt, k_next))
                    pos.target = new
                    pos.tags.add("overconfidence"); pos.exit_tags.append("overconfidence"); self.fire("overconfidence")
                    self.think("target_widen", i, conf=min(1.0, psy.confidence + 0.2), tags=["overconfidence"],
                               target=self.real(pos.target, i), upnl=fmt_money(upnl))
                    return
                pos.watches.append(self._watch("push", False, True, pos.side, pos.qty, pos.avg, stop_now, new, k_next))
            # --- a winner: grab the profit now? ---------------------------------------------------------------
            if r >= P.cut_min_r and B.disposition > 0:
                if pos.peak_net is None or net_now > pos.peak_net:
                    pos.peak_net = net_now
                if rng.random() < lc.attention_cut:       # it doesn't agonize over it every single bar
                    mood = lc.mood * (0.35 * psy.fear + 0.15 * min(psy.loss_streak, 3) / 3 + 0.3 * giveback)
                    if self.learn.choose(rng, [("cut", "cut", mood)]) == "cut":
                        self._watch("cut", True, False, pos.side, pos.qty, pos.avg, self._nearer(pos.side, pos.stop, self._pain_px(pos)),
                                    pos.target, k_next, known=net_now, k_known=k_next, now="habit")  # "what if I had let it run?"
                        pos.tags.add("disposition"); pos.exit_tags.append("disposition"); self.fire("disposition")
                        self._close(i, exit_px, "cut_winner", say=False)
                        self.think("cut_winner", i, conf=psy.confidence, tags=["disposition"], upnl=fmt_money(upnl), price=self.real(px, i))
                        return
            if self.record and r > 0.3 and self.vrng.random() < 0.05:
                self.think("holding_winner", i, upnl=fmt_money(upnl))

    # ------------------------------------------------------------------ entries
    def _plan_signal(self, i):
        """The single, consistent entry rule. Returns (side, ok) or (0, False)."""
        P = self.cfg.plan
        if P.entry == "fade":    # top/bottom picking: "it's gone up too much, it has to come down"
            if not (P.fade_bod_min <= self.bod[i] <= P.fade_bod_max) or np.isnan(self.vwap[i]):
                return 0, False
            if abs(self.ret12[i]) < P.fade_burst * self.datr[i]:
                return 0, False
            d = (self.c[i] - self.vwap[i]) / self.datr[i]
            if d > P.fade_z and self.c[i] >= self.dhi[i] - 0.05 * self.datr[i]:
                return -1, True          # sells into a new high of the day
            if d < -P.fade_z and self.c[i] <= self.dlo[i] + 0.05 * self.datr[i]:
                return 1, True           # buys a new low of the day
            return 0, False
        if P.entry == "chase":   # buy a new 1-hour high, sell a new 1-hour low
            if not (3 <= self.bod[i] <= 66) or i < 13:
                return 0, False
            hh, ll = self.h[i - 12:i].max(), self.l[i - 12:i].min()
            if self.c[i] > hh and self.o[i] <= hh:
                return 1, True
            if self.c[i] < ll and self.o[i] >= ll:
                return -1, True
            return 0, False
        # "orb": 30-minute opening-range breakout with the daily trend
        if not (6 <= self.bod[i] <= P.last_entry_bar) or np.isnan(self.orh[i]):
            return 0, False
        if self.c[i] > self.orh[i] and self.o[i] <= self.orh[i]:
            return 1, self.trend[i] >= 0
        if self.c[i] < self.orl[i] and self.o[i] >= self.orl[i]:
            return -1, self.trend[i] <= 0
        return 0, False

    def _bracket(self, pts):
        P = self.cfg.plan
        return self._tick(min(max(float(pts), P.bracket_min), P.bracket_max))

    def _plan_stop_pts(self, i):
        P = self.cfg.plan
        if P.entry in ("chase", "fade"):
            return self._bracket(P.stop_datr * self.datr[i])
        return self._bracket(min(self.orh[i] - self.orl[i], P.stop_cap_datr * self.datr[i]))

    def _target_pts(self, stop_pts):
        return self._bracket(stop_pts * self.cfg.plan.target_r)

    def _shadow_trade(self, key, i, side, stop_pts, ref=0.0):
        """Follow a plan-managed 1-lot trade it did not take, from the next bar's open ("what if I had gone in?")."""
        k_next = self.m.bar_i0[i]
        e = market_fill(self.m, k_next, side)
        self._watch(key, False, True, side, 1, e, self._tick(e - side * stop_pts), self._tick(e + side * self._target_pts(stop_pts)),
                    k_next, known=0.0, k_known=k_next, ref=ref)

    def _look_for_entry(self, i):
        psy, B, rng, P, lc = self.psy, self.B, self.rng, self.cfg.plan, self.cfg.learn
        datr = self.datr[i]
        mv = self.ret12[i]
        big_move = abs(mv) >= 0.35 * datr
        # watching big moves it isn't in feeds greed / FOMO
        if big_move and i - self.missed_cooldown > 12:
            psy.on_missed_move(abs(mv) / datr)
            self.missed_cooldown = i
            if self.record and self.vrng.random() < 0.2:
                self.think("missed", i, move=f"{abs(mv):.0f}")
        # 1) right after a loss: jump straight back in (the same way, or the other way with no signal), or wait
        if (self.last_loss < 0 and i - self.last_close_bar <= 3 and not self.revenge_decided
                and self.revenge_today < P.max_revenge_per_day and B.revenge > 0):
            self.revenge_decided = True
            pc = int(self.last_panic)
            mood = lc.mood * 0.6 * psy.tilt
            # after a pain exit it is sure it was wrong about the direction (Serac: "then jump in the other direction")
            opts = [("same", f"rev_same{pc}", mood), ("flip", f"rev_flip{pc}", mood + (lc.capitulation if pc else 0.0))]
            choice = self.learn.choose(rng, opts)
            stop_pts = self._plan_stop_pts(i)
            for name, key, _ in opts:
                if name != choice:
                    self._shadow_trade(key, i, self.last_side if name == "same" else -self.last_side, stop_pts, ref=self.last_loss)
            if choice != "plan":
                self.revenge_today += 1
                key = next(key for name, key, _ in opts if name == choice)
                loss = self.last_loss
                self._enter(i, self.last_side if choice == "same" else -self.last_side, stop_pts, "revenge", lost=fmt_money(loss))
                self.broker.pos.decisions.append(("revenge", key, loss))
                return
        # 2) FOMO chase (off by default: Serac wants one consistent entry signal)
        if B.fomo > 0 and big_move and psy.greed > 0.4 and self.fomo_today < 1 and rng.random() < B.fomo * psy.greed * 0.45:
            self.fomo_today += 1
            self._enter(i, int(np.sign(mv)), 0.25 * datr, "fomo", move=f"{abs(mv):.0f}")
            return
        # 3) the plan
        side, ok = self._plan_signal(i)
        if psy.mode == "plan":
            if side != 0:
                if ok and self.plan_trades_today < P.max_plan_trades_per_day:
                    if B.strategy_hopping > 0 and psy.fear > 0.6 and rng.random() < B.strategy_hopping * min(0.4, (psy.fear - 0.5) * 1.2):
                        self._skipped_plan(i, side)
                        return
                    self._enter(i, side, self._plan_stop_pts(i), "plan")
                elif not self.extra_decided and B.overconfidence > 0:
                    # the plan's trades for the day are used up, and here's the signal again
                    self.extra_decided = True
                    stop_pts = self._plan_stop_pts(i)
                    oc = max(0.0, psy.confidence - 0.5) * 2
                    if self.learn.choose(rng, [("extra", "extra", lc.mood * oc)]) == "extra":
                        self._enter(i, side, stop_pts, "overconfidence")
                        self.broker.pos.decisions.append(("extra", "extra"))
                    else:
                        self._shadow_trade("extra", i, side, stop_pts)
                return
        else:
            if side != 0 and ok and self.plan_trades_today < P.max_plan_trades_per_day:
                self._skipped_plan(i, side, silent=True)
            self._mode_entry(i)

    def _mode_entry(self, i):
        mode, datr, c = self.psy.mode, self.datr[i], self.c[i]
        if self.bod[i] < 3:
            return
        lim = {"fader": 1, "scalper": 2, "momentum": 2}[mode]
        if self.mode_trades_today >= lim:
            return
        if mode == "fader":
            d = c - self.vwap[i]
            if abs(d) > 0.30 * datr:
                self._enter(i, -int(np.sign(d)), 0.30 * datr, "mode:fader", target=self.vwap[i])
        elif mode == "scalper":
            j0 = max(0, i - 6)
            if c > self.h[j0:i].max():
                self._enter(i, 1, 0.06 * datr, "mode:scalper", target=c + 0.06 * datr)
            elif c < self.l[j0:i].min():
                self._enter(i, -1, 0.06 * datr, "mode:scalper", target=c - 0.06 * datr)
        elif mode == "momentum":
            mv = self.ret12[i]
            if mv > 0.2 * datr and c >= self.dhi[i]:
                self._enter(i, 1, 0.2 * datr, "mode:momentum")
            elif mv < -0.2 * datr and c <= self.dlo[i]:
                self._enter(i, -1, 0.2 * datr, "mode:momentum")

    def _size(self, origin):
        """Usually 1 contract. Doubling up to 2 only crosses its mind when a mood brings it up: angry after a loss (a
        revenge trade), on a hot streak (overconfident), or red on the day while deep in a drawdown (risk escalation).
        Whether it then does it is learned. The habit it is charged to follows the mood that brought it up."""
        psy, B, P, lc = self.psy, self.B, self.cfg.plan, self.cfg.learn
        maxc = self.broker.max_contracts(self.broker.equity(), self.restricted)
        if maxc <= P.base_contracts:
            return P.base_contracts, {}, None
        red_today = self.broker.realized - self.day_start_realized < 0
        tag = ("revenge" if origin == "revenge" else "overconfidence" if psy.overconfident
               else "risk_escalation" if (psy.stress > 0.6 and red_today) else None)
        if tag is None or getattr(B, tag) <= 0:
            return P.base_contracts, {}, None
        oc = max(0.0, psy.confidence - 0.5) * 2
        mood = lc.mood * (0.6 * oc + 0.3 * psy.stress + (0.3 * psy.tilt if origin == "revenge" else 0.0))
        if self.learn.choose(self.rng, [("double", "size", mood)]) == "double":
            return P.base_contracts + 1, {tag: 1}, ("size", "size", True)
        return P.base_contracts, {}, ("size", "size", False)

    def _enter(self, i, side, stop_pts, origin, target=None, **ctx):
        psy = self.psy
        qty, size_tags, size_dec = self._size(origin)
        fill = market_fill(self.m, self.m.bar_i0[i], side)
        stop_pts = self._bracket(stop_pts)                     # Serac rule: every initial stop is 7-12 points
        tgt_pts = self._bracket(abs(target - fill)) if target is not None else self._target_pts(stop_pts)
        target = fill + side * tgt_pts                         # ... and so is every initial target
        stop = self._tick(fill - side * stop_pts)
        pos = Position(side=side, fills=[Fill(self.t_close(i), qty, fill)], stop=stop, origin=origin,
                       plan_stop=stop, plan_risk_pts=stop_pts, entry_bar=i, entry_tdate=self.td[i],
                       size_tags=size_tags)
        pos.entry_si = self.m.bar_i0[i]
        pos.target = target
        pos.plan_target = target
        pos.decisions = [size_dec] if size_dec else []         # choices to learn from when the trade is closed
        pos.watches = []                                       # 'what ifs' waiting for this trade's result
        pos.add_level = 0
        pos.push_seen = None
        pos.peak_net = None                                    # best profit it could have grabbed (hindsight)
        # how much pain this trader can take on this trade before dumping it (in multiples of the planned risk)
        P = self.cfg.plan
        # fear pulls it toward double the planned loss, never below (Serac: "double, triple, or much more than planned")
        pos.pain_r = P.pain_min_r + (self.rng.uniform(P.pain_min_r, P.pain_max_r) - P.pain_min_r) * (1 - P.pain_fear_pull * psy.fear)
        tags = set(size_tags)
        bias_of_origin = {"fomo": "fomo", "revenge": "revenge", "overconfidence": "overconfidence"}.get(origin)
        if origin.startswith("mode:"):
            bias_of_origin = "strategy_hopping"
        if bias_of_origin:
            tags.add(bias_of_origin)
        pos.tags = tags
        for t in tags:
            self.fire(t)
        self.broker.open(pos)
        self.trades_today += 1
        if origin in ("plan", "overconfidence"):
            self.plan_trades_today += 1
        if origin.startswith("mode:"):
            self.mode_trades_today += 1
        conf = {"plan": psy.confidence, "fomo": psy.confidence + 0.15, "revenge": psy.confidence + 0.25,
                "overconfidence": psy.confidence + 0.2}.get(origin, psy.confidence + 0.05)
        word = dict(side_word="BUY" if side > 0 else "SELL", dir_word="up" if side > 0 else "down",
                    qty=qty, price=self.real(fill, i), stop=self.real(stop, i), target=self.real(target, i), streak=psy.win_streak)
        self.emit("entry", i, side=side, qty=qty, price=self.real(fill, i), stop=self.real(stop, i),
                  target=self.real(target, i), origin=origin, tags=sorted(tags))
        kind = "mode_entry" if origin.startswith("mode:") else f"{origin}_entry"
        if origin == "revenge" and self.last_panic:
            kind = "flip_entry" if side != self.last_side else "revenge_entry"
        self.think(kind, i, conf=conf, tags=sorted(tags), mode=origin.split(":")[-1], **word, **ctx)
        if qty > P.base_contracts:
            why = []
            if "overconfidence" in size_tags: why.append("I'm on fire, time to press my edge.")
            if "risk_escalation" in size_tags: why.append(f"I'm down {fmt_money(self.peak - self.broker.equity())} from my high, 1 lot will take forever to make it back.")
            if "revenge" in size_tags: why.append("Double or nothing.")
            self.think("size_up", i, conf=conf, tags=sorted(size_tags), qty=qty, why=" ".join(why))

    def _skipped_plan(self, i, side, silent=False):
        """The plan said trade, the trader didn't (fear or a different 'system'). Score what was missed."""
        self.plan_trades_today += 1
        stop_pts = self._plan_stop_pts(i)
        entry = market_fill(self.m, self.m.bar_i0[i], side)
        shadow = self._plan_outcome(i, self.m.bar_i0[i], side, entry, entry - side * stop_pts, entry + side * self._target_pts(stop_pts))
        self.damage["strategy_hopping"] -= shadow
        self.fire("strategy_hopping")
        self.emit("skipped", i, side=side, price=self.real(entry, i), missed=round(float(shadow), 2), reason="fear" if not silent else self.psy.mode,
                  damage={k: round(float(v)) for k, v in self.damage.items()})
        if not silent:
            self.think("skip_fear", i, conf=self.psy.confidence * 0.6, tags=["strategy_hopping"], dir_word="up" if side > 0 else "down")

    # ------------------------------------------------------------------ exits & bookkeeping
    def _plan_outcome(self, entry_bar, entry_si, side, entry_px, stop, target=None):
        """Net $ for ONE contract managed exactly by the plan (fixed 7-12 pt stop and target, flat at 15:55).
        Used only to score the habits after the fact (the damage ledger); the trader never sees it."""
        j = entry_bar
        d = self.td[entry_bar]
        while j + 1 < self.n and self.td[j + 1] == d and not (self.rth[j] and self.bod[j] >= self.flat_at[j]):
            j += 1
        end_si = self.m.bar_i0[j]
        hit = walk(self.m, entry_si, end_si, side, stop, target)
        px = hit[1] if hit else market_fill(self.m, end_si, -side)
        return side * (px - entry_px) * POINT_VALUE - COMMISSION_RT

    def _close(self, i, price, reason, t=None, say=True, k=None):
        pos = self.broker.pos
        k = self.m.bar_i0[i] if k is None else k               # second at which the result is known
        rec = self.broker.close(t or self.t_close(i), price, reason, i)
        net, r = rec["net"], rec["r"]
        self._learn_from_trade(pos, net, price, reason, k)
        # --- attribution ------------------------------------------------------------------------
        first_pc = pos.side * (price - pos.first_price) * POINT_VALUE - COMMISSION_RT
        origin = pos.origin
        if origin == "plan":
            shadow = self._plan_outcome(pos.entry_bar, pos.entry_si, pos.side, pos.first_price, pos.plan_stop, pos.plan_target)
            exit_dmg = first_pc - shadow
            xt = sorted(set(pos.exit_tags))
            if xt:
                for b in xt:
                    self.damage[b] += exit_dmg / len(xt)
            else:
                self.damage["other"] += exit_dmg
            rec["shadow"] = shadow
        else:
            key = {"fomo": "fomo", "revenge": "revenge", "overconfidence": "overconfidence"}.get(origin, "strategy_hopping")
            self.damage[key] += first_pc
            rec["shadow"] = 0.0
        size_dmg = net - first_pc
        n_extra = sum(pos.size_tags.values())
        if n_extra:
            for b, kq in pos.size_tags.items():
                self.damage[b] += size_dmg * kq / n_extra
        rec["damage_snapshot"] = {kk: round(v, 2) for kk, v in self.damage.items()}
        # --- psychology -------------------------------------------------------------------------
        came_back = "loss_aversion" in pos.tags and net > 0
        if net > 0:
            self.psy.on_win(r, net)
        else:
            self.psy.on_loss(r, net)
        self.last_close_bar, self.last_side = i, pos.side
        self.last_loss = net if net < 0 else 0.0
        if net < 0:
            self.revenge_decided = False          # a fresh loss: it will ask itself whether to jump back in
        if reason != "panic":
            self.last_panic = False
        self.emit("exit", i, t=t, side=pos.side, qty=int(rec["qty"]), price=self.real(price, i), entry=self.real(pos.first_price, i),
                  net=round(float(net), 2), reason=reason, origin=origin, tags=rec["tags"], r=round(float(r), 2),
                  shadow=round(float(rec["shadow"]), 2), damage={kk: round(float(v)) for kk, v in self.damage.items()})
        if say:
            kind = {"stop": "stopped", "risk_desk": "risk_desk", "panic": "panic_exit", "target": "plan_exit_win",
                    "end_of_data": "plan_exit_win"}.get(reason, "plan_exit_win" if net > 0 else "plan_exit_loss")
            if reason == "target" and net <= 0:
                kind = "plan_exit_loss"
            if came_back:
                kind = "came_back"
            day_pnl = self.broker.realized - self.day_start_realized
            template = "target_hit" if (kind == "plan_exit_win" and reason == "target") else None   # not "closing bell" on a target fill
            self.think(kind, i, conf=self.psy.confidence, tags=rec["tags"], template=template,
                       pnl=fmt_money(net if kind != "risk_desk" else day_pnl))
        if reason == "risk_desk":
            self.day_locked = True
        self._after_trade(i, net)
        return rec

    def _after_trade(self, i, net):
        psy, B, rng = self.psy, self.B, self.rng
        R = self.cfg.risk
        eq = self.broker.equity()
        trigger = max(R.restricted_equity_frac * R.start_equity, self.peak - R.trailing_dd)
        if R.drawdown_restriction and eq < trigger and not self.restricted:
            self.restricted_left = R.restricted_days
            self.emit("risk", i, text="Account restricted to 1 contract", equity=round(float(eq), 2))
            self.think("restricted", i, conf=0.2, dd=fmt_money(-(self.peak - eq)))
        # strategy hopping after a losing streak (off by default: Serac wants one consistent entry)
        if B.strategy_hopping > 0:
            if psy.mode == "plan" and psy.loss_streak >= 4 and rng.random() < B.strategy_hopping * 0.6:
                self._switch_mode(i, rng.choice(ALT_MODES))
            elif psy.mode != "plan" and psy.mode_losses >= 3:
                nxt = "plan" if rng.random() < 0.6 else rng.choice([m for m in ALT_MODES if m != psy.mode])
                self._switch_mode(i, nxt)

    def _maybe_return_to_plan(self, i):
        psy = self.psy
        if psy.mode != "plan" and psy.mode_since is not None:
            days = (pd.Timestamp(self.td[i]) - pd.Timestamp(psy.mode_since)).days
            if days > 4 and self.rng.random() < 0.5:
                self._switch_mode(i, "plan")
        elif self.B.strategy_hopping > 0 and psy.mode == "plan" and psy.stress > 0.6 and self.rng.random() < self.B.strategy_hopping * 0.15:
            self._switch_mode(i, self.rng.choice(ALT_MODES))

    def _switch_mode(self, i, new):
        old = self.psy.mode
        if new == old:
            return
        self.psy.mode, self.psy.mode_since = new, self.td[i]
        self.psy.mode_losses = self.psy.mode_wins = 0
        if new != "plan":
            self.fire("strategy_hopping")
        self.emit("mode", i, old=old, new=new)
        self.think("mode_switch", i, conf=0.6, tags=["strategy_hopping"] if new != "plan" else [],
                   mode=new, old=MODE_DESC.get(old, old), losses=self.psy.loss_streak)

    def _record_bar(self, i):
        pos = self.broker.pos
        px = self.c[i]
        s = self.psy
        self.bars_out.append(dict(
            t=self.idx[i].isoformat(), o=self.real(self.o[i], i), h=self.real(self.h[i], i), l=self.real(self.l[i], i),
            c=self.real(px, i), rth=bool(self.rth[i]),
            eq=round(self.broker.equity(px), 2), upnl=round(pos.upnl(px), 2) if pos else 0.0,
            pos=(pos.side * pos.qty) if pos else 0, stop=self.real(pos.stop, i) if (pos and pos.stop is not None) else None,
            conf=round(s.confidence, 3), fear=round(s.fear, 3), greed=round(s.greed, 3), tilt=round(s.tilt, 3),
            hope=round(s.hope, 3), stress=round(s.stress, 3), mode=s.mode,
            vwap=self.real(self.vwap[i], i) if not np.isnan(self.vwap[i]) else None))
