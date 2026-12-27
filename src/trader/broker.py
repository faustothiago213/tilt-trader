"""Simulated futures broker + risk desk. P&L in dollars; prices are back-adjusted points."""
from __future__ import annotations
from dataclasses import dataclass, field
from .data import POINT_VALUE
from .execution import COMMISSION_RT


@dataclass
class Fill:
    t: object
    qty: int
    price: float


@dataclass
class Position:
    side: int
    fills: list
    stop: float | None
    origin: str                 # plan | fomo | revenge | overconfidence | mode:<name>
    plan_stop: float            # the stop the plan called for at entry
    plan_risk_pts: float        # points of risk per contract under the plan
    entry_bar: int
    entry_tdate: object
    tags: set = field(default_factory=set)
    size_tags: dict = field(default_factory=dict)   # bias -> extra contracts it caused
    exit_tags: list = field(default_factory=list)   # chronological exit-management biases
    adds: int = 0
    stop_moves: int = 0
    mfe: float = 0.0            # max favourable excursion, points
    mae: float = 0.0
    overnight: bool = False

    @property
    def qty(self):
        return sum(f.qty for f in self.fills)

    @property
    def avg(self):
        return sum(f.qty * f.price for f in self.fills) / self.qty

    @property
    def first_price(self):
        return self.fills[0].price

    def upnl(self, px):
        return self.side * (px - self.avg) * self.qty * POINT_VALUE

    def r_multiple(self, px):
        return self.side * (px - self.first_price) / self.plan_risk_pts


class Broker:
    def __init__(self, risk):
        self.risk = risk
        self.realized = 0.0
        self.commissions = 0.0
        self.pos: Position | None = None
        self.trades: list = []

    def equity(self, px=None):
        u = self.pos.upnl(px) if (self.pos and px is not None) else 0.0
        return self.risk.start_equity + self.realized + u

    def open(self, pos: Position):
        self.pos = pos

    def add(self, t, qty, price):
        self.pos.fills.append(Fill(t, qty, price))
        self.pos.adds += 1

    def close(self, t, price, reason, bar):
        p = self.pos
        gross = p.side * (price - p.avg) * p.qty * POINT_VALUE
        comm = COMMISSION_RT * p.qty
        net = gross - comm
        self.realized += net
        self.commissions += comm
        rec = dict(entry_time=p.fills[0].t, exit_time=t, side=p.side, qty=p.qty, entry=p.first_price, avg=p.avg,
                   exit=price, gross=gross, commission=comm, net=net, reason=reason, origin=p.origin,
                   tags=sorted(p.tags), adds=p.adds, stop_moves=p.stop_moves, overnight=p.overnight,
                   plan_stop=p.plan_stop, plan_risk_pts=p.plan_risk_pts, entry_bar=p.entry_bar, exit_bar=bar,
                   size_tags=dict(p.size_tags), exit_tags=list(p.exit_tags),
                   r=p.side * (price - p.first_price) / p.plan_risk_pts)
        self.trades.append(rec)
        self.pos = None
        return rec

    def max_contracts(self, equity, restricted):
        return 1 if restricted else self.risk.max_contracts
