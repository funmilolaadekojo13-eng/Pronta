"""Simulation of medicine supply at 40 Lagos facilities.

The simulation produces what a logistics information system (LMIS) would record
each month for every facility and medicine: stock received, dispensed, expired,
and stockout days. True patient demand is kept separately ("simulation truth")
because a real LMIS never observes it; the model only sees what an LMIS sees.

Both policies (current practice and Pronta) are run against the same random
draws (demand, supplier fill rates, unrequested programme deliveries), so any
difference in outcome comes from the decisions, not luck.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config as C


# ---------------------------------------------------------------- master data
def month_label(m: int) -> str:
    y = C.START_YEAR + (C.START_MONTH - 1 + m) // 12
    mo = (C.START_MONTH - 1 + m) % 12 + 1
    return f"{y}-{mo:02d}"


def month_of_year(m: int) -> int:
    return (C.START_MONTH - 1 + m) % 12 + 1


def build_master(seed: int = C.SEED):
    rng = np.random.default_rng(seed)
    rows = []
    for lga, lat, lon, growth in C.LGAS:
        for k in range(C.PHC_PER_LGA):
            rows.append(dict(facility_id=f"{lga[:3].upper()}-P{k+1}", name=f"{lga} PHC {k+1}",
                             lga=lga, ftype="PHC",
                             lat=lat + rng.uniform(-0.022, 0.022), lon=lon + rng.uniform(-0.022, 0.022),
                             size=float(np.clip(rng.lognormal(0, 0.45), 0.4, 2.5)),
                             growth=growth * rng.uniform(0.997, 1.003)))
        for k in range(C.SEC_PER_LGA):
            rows.append(dict(facility_id=f"{lga[:3].upper()}-S{k+1}", name=f"{lga} Secondary {k+1}",
                             lga=lga, ftype="Secondary",
                             lat=lat + rng.uniform(-0.012, 0.012), lon=lon + rng.uniform(-0.012, 0.012),
                             size=float(rng.uniform(0.8, 1.3)), growth=growth))
    fac = pd.DataFrame(rows)
    cols = ["item_id", "name", "unit", "unit_cost_ngn", "shelf_life_m", "phc_base", "sec_mult",
            "season", "programme_push", "unit_weight_g", "cold_chain"]
    items = pd.DataFrame(C.ITEMS, columns=cols)
    dist = distance_matrix(fac)
    return fac, items, dist


def distance_matrix(fac: pd.DataFrame) -> np.ndarray:
    lat = np.radians(fac.lat.values)[:, None]
    lon = np.radians(fac.lon.values)[:, None]
    dlat, dlon = lat - lat.T, lon - lon.T
    a = np.sin(dlat / 2) ** 2 + np.cos(lat) * np.cos(lat.T) * np.sin(dlon / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a)) * C.ROAD_FACTOR


# ---------------------------------------------------------------- random world
@dataclass
class World:
    demand: np.ndarray        # [F, I, M] true demand (units)
    lam: np.ndarray           # [F, I, M] expected demand
    fill_u: np.ndarray        # [F, I, M] supplier fill-rate draw
    fill_frac: np.ndarray     # [F, I, M] partial fill fraction
    rsl: np.ndarray           # [F, I, M] remaining shelf life of routine deliveries (months)
    push_qty: np.ndarray      # [F, I, M] unrequested programme deliveries (0 if none)
    push_rsl: np.ndarray      # [F, I, M]
    bias: np.ndarray          # [F, I] facility's misperception of its demand


def build_world(fac, items, seed: int = C.SEED, n_months: int = C.N_MONTHS + 6) -> World:
    rng = np.random.default_rng(seed + 1)
    F, I, M = len(fac), len(items), n_months
    lam = np.zeros((F, I, M))
    for f, fr in fac.iterrows():
        for i, it in items.iterrows():
            base = it.phc_base * fr["size"] * (it.sec_mult if fr.ftype == "Secondary" else 1.0)
            for m in range(M):
                s = C.SEASONS[it.season][month_of_year(m) - 1]
                lam[f, i, m] = base * s * (fr.growth ** m)
    shock = rng.gamma(8.0, 1 / 8.0, size=(F, I, M))
    # facility disruptions (strikes, outages, flooding): patient volume falls for 1-2 months
    disrupt = np.ones((F, 1, M))
    for f in range(F):
        for m in range(M):
            if rng.random() < C.DISRUPTION_PROB:
                disrupt[f, 0, m:m + int(rng.integers(1, 3))] = rng.uniform(0.25, 0.5)
    demand = rng.poisson(lam * shock * disrupt).astype(float)
    shelf = items.shelf_life_m.values[None, :, None]
    rsl = np.maximum(3, np.round(shelf * rng.uniform(C.RSL_MIN_SHARE, C.RSL_MAX_SHARE, size=(F, I, M))))
    push_mask = (rng.random((F, I, M)) < C.PUSH_PROB) & items.programme_push.values[None, :, None]
    sec = (fac.ftype.values == "Secondary")[:, None, None]
    base_i = items.phc_base.values[None, :, None]
    mult = np.where(sec, items.sec_mult.values[None, :, None] * rng.uniform(2, 4, (F, I, M)),
                    rng.uniform(3, 6, (F, I, M)))
    push_qty = np.where(push_mask, np.round(base_i * mult), 0)   # ignores facility size
    push_rsl = rng.integers(3, 8, size=(F, I, M))
    bias = rng.lognormal(0, C.PERCEPTION_BIAS_SIGMA, size=(F, I))
    return World(demand, lam, rng.random((F, I, M)), rng.uniform(0.3, 0.7, (F, I, M)),
                 rsl, push_qty, push_rsl, bias)


# ---------------------------------------------------------------- state
@dataclass
class State:
    batches: list                      # [f][i] -> list of [qty, exp_month, source]
    pipeline: dict = field(default_factory=dict)   # (f, i, deliver_month) -> qty ordered
    perceived: np.ndarray | None = None            # baseline demand estimates


def initial_state(world: World, fac, items, seed: int = C.SEED) -> State:
    rng = np.random.default_rng(seed + 2)
    F, I = world.bias.shape
    perceived = world.lam[:, :, :3].mean(axis=2) * world.bias
    batches = []
    for f in range(F):
        row = []
        for i in range(I):
            months = rng.uniform(1.5, 3.0)
            q = perceived[f, i] * months
            shelf = int(items.shelf_life_m[i])
            row.append([[round(q * 0.4), int(rng.integers(3, 8)), "opening"],
                        [round(q * 0.6), int(rng.integers(8, shelf)), "opening"]])
        batches.append(row)
    return State(batches=batches, perceived=perceived)


def soh(batch_list, m=None):
    """Stock on hand; if m is given, only stock still usable in month m."""
    return sum(b[0] for b in batch_list if m is None or b[1] > m)


# ---------------------------------------------------------------- one month
def step(m, state: State, world: World, items, policy, log, transfer_log, extra=None):
    """Advance the network by one month under `policy` ('baseline' or a callable)."""
    F, I = world.bias.shape
    received = np.zeros((F, I)); received_push = np.zeros((F, I))
    procured_value = 0.0
    opening = np.array([[soh(state.batches[f][i]) for i in range(I)] for f in range(F)], float)

    # 1. deliveries arrive (ordered last month) and unrequested programme pushes
    for (f, i, dm), q in list(state.pipeline.items()):
        if dm != m:
            continue
        u = world.fill_u[f, i, m]
        frac = 0.0 if u < C.P_NO_FILL else (world.fill_frac[f, i, m] if u < C.P_NO_FILL + C.P_PARTIAL else 1.0)
        qd = round(q * frac)
        if qd > 0:
            state.batches[f][i].append([qd, m + int(world.rsl[f, i, m]), "routine"])
            received[f, i] += qd
            procured_value += qd * items.unit_cost_ngn[i]
        del state.pipeline[(f, i, dm)]
    for f in range(F):
        for i in range(I):
            q = world.push_qty[f, i, m]
            if q > 0:
                state.batches[f][i].append([q, m + int(world.push_rsl[f, i, m]), "push"])
                received_push[f, i] += q

    # 2. decisions: transfers (Pronta only) and orders
    t_in = np.zeros((F, I)); t_out = np.zeros((F, I))
    if policy == "baseline":
        baseline_orders(m, state, world)
    else:
        policy(m, state, world, t_in, t_out, transfer_log, extra)

    # 3. patients arrive; dispense first-expiry-first-out from usable stock
    dispensed = np.zeros((F, I)); so_days = np.zeros((F, I))
    for f in range(F):
        for i in range(I):
            d = world.demand[f, i, m]
            bl = sorted([b for b in state.batches[f][i] if b[0] > 0 and b[1] > m], key=lambda b: b[1])
            avail = sum(b[0] for b in bl)
            give = min(d, avail)
            left = give
            for b in bl:
                take = min(b[0], left); b[0] -= take; left -= take
                if left <= 0:
                    break
            dispensed[f, i] = give
            if d > 0 and give < d:
                so_days[f, i] = round(30 * (1 - give / d))

    # 4. month end: write off anything that cannot be used next month
    expired = np.zeros((F, I)); expired_push = np.zeros((F, I))
    for f in range(F):
        for i in range(I):
            keep = []
            for b in state.batches[f][i]:
                if b[0] <= 0:
                    continue
                if b[1] <= m + 1:
                    expired[f, i] += b[0]
                    if b[2] == "push":
                        expired_push[f, i] += b[0]
                else:
                    keep.append(b)
            state.batches[f][i] = keep

    for f in range(F):
        for i in range(I):
            log.append((f, i, m, opening[f, i], received[f, i], received_push[f, i], t_in[f, i], t_out[f, i],
                        dispensed[f, i], so_days[f, i], expired[f, i], expired_push[f, i],
                        soh(state.batches[f][i]), world.demand[f, i, m]))
    return procured_value


def baseline_orders(m, state: State, world: World):
    """Current practice: every 2 months, order up to 4 months of a slowly-updated,
    biased demand estimate, counting all stock on the shelf (even near-expiry)."""
    if m % C.ORDER_EVERY != 0:
        return
    F, I = world.bias.shape
    hist = state._recent if hasattr(state, "_recent") else None
    for f in range(F):
        for i in range(I):
            if hist is not None and len(hist[f][i]):
                recent = np.mean(hist[f][i][-2:]) * world.bias[f, i]   # ordering habit persists
                state.perceived[f, i] = (1 - C.PERCEPTION_SMOOTHING) * state.perceived[f, i] + C.PERCEPTION_SMOOTHING * recent
            target = C.BASELINE_MAX_MONTHS * state.perceived[f, i]
            q = target - soh(state.batches[f][i])
            if q > 0:
                state.pipeline[(f, i, m + 1)] = carton_round(q, i)


_CARTONS = [C.CARTON[it[0]] for it in C.ITEMS]


def carton_round(q, i):
    """Suppliers issue whole cartons, so small orders are rounded up."""
    c = _CARTONS[i]
    return int(math.ceil(q / c) * c)


LOG_COLS = ["f", "i", "m", "opening_soh", "received_routine", "received_push", "transfer_in", "transfer_out",
            "dispensed", "stockout_days", "expired", "expired_push", "closing_soh", "true_demand"]


def run(state: State, world: World, items, months, policy="baseline", extra=None):
    log, tlog = [], []
    procured = {}
    if not hasattr(state, "_recent"):
        F, I = world.bias.shape
        state._recent = [[[] for _ in range(I)] for _ in range(F)]
    for m in months:
        procured[m] = step(m, state, world, items, policy, log, tlog, extra)
        # dispensing record feeds the baseline's slow estimate update
        for row in log[-len(items) * len(state.batches):]:
            state._recent[row[0]][row[1]].append(row[8])
    return pd.DataFrame(log, columns=LOG_COLS), pd.DataFrame(tlog), procured


def snapshot(state: State) -> State:
    return copy.deepcopy(state)
