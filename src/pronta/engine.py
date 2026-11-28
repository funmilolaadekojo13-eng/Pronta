"""Pronta engine: demand forecasting, expiry-risk detection, transfers and orders.

Find   -> forecast each facility's use of each medicine and project which batches
          will expire unused and where stock will run out.
Rank   -> match at-risk or excess stock to nearby facilities that need it,
          keeping only moves worth well above the courier cost.
Explain-> every move carries a plain-language reason.
Act    -> a pharmacist approves; approved moves become transfer notes.
Log    -> every decision is recorded and feeds the next forecast.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from . import config as C
from . import sim

H = C.FORECAST_HORIZON
FEATURES = ["lag1", "lag2", "lag3", "ma3", "ma6", "ma12", "lag12_target", "so_rate3", "size",
            "trend", "season_target", "season_ratio", "moy_sin", "moy_cos", "h", "item", "ftype", "season_grp"]
CATEGORICAL = ["item", "ftype", "season_grp"]


# ---------------------------------------------------------------- observed data
def observed_arrays(log: pd.DataFrame, F: int, I: int, M: int):
    disp = np.full((F, I, M), np.nan)
    so = np.full((F, I, M), np.nan)
    disp[log.f.values, log.i.values, log.m.values] = log.dispensed.values
    so[log.f.values, log.i.values, log.m.values] = log.stockout_days.values
    return disp, so


def adjusted(disp, so):
    """Dispensing understates demand when shelves were empty; scale up by the
    share of the month the item was in stock (capped)."""
    return disp / np.maximum(0.25, 1 - so / 30.0)


def season_index(adj, items, upto):
    """Item x month-of-year index learned from history before `upto`."""
    I = adj.shape[1]
    idx = np.ones((I, 12))
    for i in range(I):
        series = np.nanmean(adj[:, i, :upto], axis=0)
        overall = np.nanmean(series)
        for moy in range(1, 13):
            ms = [m for m in range(upto) if sim.month_of_year(m) == moy]
            if ms and overall > 0:
                idx[i, moy - 1] = np.nanmean(series[ms]) / overall
    return idx


def features_at(adj, so, t, fac, items, sidx, horizons=range(H)):
    """Feature rows for every facility-item, forecasting month t+h with data up to t-1."""
    F, I, _ = adj.shape
    seas_code = {s: k for k, s in enumerate(C.SEASONS)}
    rows = []
    hist = adj[:, :, :t]
    for h in horizons:
        tm = t + h
        moy_t = sim.month_of_year(tm)
        for f in range(F):
            ft = 1 if fac.ftype[f] == "Secondary" else 0
            for i in range(I):
                x = hist[f, i]
                n = x.shape[0]
                lag = lambda k: x[n - k] if n - k >= 0 else np.nan
                ma = lambda k: np.nanmean(x[max(0, n - k):]) if n else np.nan
                l12 = tm - 12
                rows.append([lag(1), lag(2), lag(3), ma(3), ma(6), ma(12),
                             adj[f, i, l12] if 0 <= l12 < t else np.nan,
                             np.nanmean(so[f, i, max(0, t - 3):t]) / 30.0,
                             np.nanmean(x), ma(3) / ma(6) if ma(6) > 0 else 1.0,
                             sidx[i, moy_t - 1], sidx[i, moy_t - 1] / sidx[i, sim.month_of_year(t - 1) - 1],
                             math.sin(2 * math.pi * moy_t / 12), math.cos(2 * math.pi * moy_t / 12),
                             h, i, ft, seas_code[items.season[i]]])
    return pd.DataFrame(rows, columns=FEATURES)


def train_model(adj, so, fac, items, t_from, t_to):
    """Train on targets in months [t_from, t_to] (inclusive) using only earlier data."""
    sidx = season_index(adj, items, t_to + 1)
    X, y = [], []
    F, I, _ = adj.shape
    for t in range(t_from, t_to + 1):
        for h in range(H):
            if t + h > t_to:
                continue
            X.append(features_at(adj, so, t, fac, items, sidx, horizons=[h]))
            y.append(adj[:, :, t + h].reshape(-1))
    X = pd.concat(X, ignore_index=True); y = np.concatenate(y)
    ok = ~np.isnan(y)
    model = HistGradientBoostingRegressor(loss="poisson", max_iter=300, learning_rate=0.06,
                                          max_leaf_nodes=31, min_samples_leaf=30,
                                          categorical_features=[FEATURES.index(c) for c in CATEGORICAL],
                                          random_state=0)
    model.fit(X[ok], y[ok])
    model.sidx_ = sidx
    return model


def forecast(model, adj, so, t, fac, items):
    """Return [F, I, H] forecasts for months t..t+H-1."""
    F, I, _ = adj.shape
    X = features_at(adj, so, t, fac, items, model.sidx_)
    p = model.predict(X).reshape(H, F, I)
    return np.clip(np.transpose(p, (1, 2, 0)), 0, None)


def naive_forecast(disp, t):
    """What a store-keeper would do: average of the last 3 months' dispensing."""
    f = np.nanmean(disp[:, :, max(0, t - 3):t], axis=2)
    return np.repeat(f[:, :, None], H, axis=2)


def wape(actual, pred):
    return float(np.nansum(np.abs(actual - pred)) / np.nansum(actual))


# ---------------------------------------------------------------- projection
def project(batches, m, fseq, months=6, inflate=1.0):
    """First-expiry-first-out projection of a facility's stock of one item.
    Returns (shortfall per month, at-risk qty per batch, leftover at the start of each month)."""
    bl = [[b[0], b[1], k] for k, b in enumerate(batches) if b[0] > 0 and b[1] > m]
    bl.sort(key=lambda b: b[1])
    waste = {}
    short = []
    left_start = []
    for k in range(months):
        mm = m + k
        left_start.append(sum(b[0] for b in bl))
        need = (fseq[k] if k < len(fseq) else fseq[-1]) * inflate
        for b in bl:
            if need <= 0:
                break
            if b[1] > mm and b[0] > 0:
                take = min(b[0], need); b[0] -= take; need -= take
        short.append(max(0.0, need))
        for b in bl:
            if b[0] > 0 and b[1] <= mm + 1:
                waste[b[2]] = waste.get(b[2], 0) + b[0]; b[0] = 0
        bl = [b for b in bl if b[0] > 0]
    left_start.append(sum(b[0] for b in bl))
    return short, waste, left_start


# ---------------------------------------------------------------- decisions
def trip_cost(km):
    return C.TRIP_FIXED_NGN + C.TRIP_PER_KM_NGN * km


def plan(m, state, F_, fac, items, dist, execute=True):
    """Plan this month's transfers (and execute them on `state` if execute=True).
    Returns a list of transfer dicts."""
    nF, nI = F_.shape[:2]
    cover = 1 if m % C.ORDER_EVERY == 0 else 2   # months until the next delivery arrives
    transfers = []
    trips = set()
    cost = items.unit_cost_ngn.values

    # --- Find: deficits and surpluses per facility-item
    deficit = np.zeros((nF, nI)); at_risk = {}; excess = np.zeros((nF, nI))
    for f in range(nF):
        for i in range(nI):
            b = state.batches[f][i]
            short, _, _ = project(b, m, F_[f, i], months=cover, inflate=1.15)
            deficit[f, i] = sum(short)
            _, waste, left = project(b, m, F_[f, i], months=6)
            if waste:
                at_risk[(f, i)] = waste          # batch index -> qty projected to expire unused
            usable = sum(x[0] for x in b if x[1] > m)
            excess[f, i] = max(0.0, usable - sum(waste.values()) - 5 * F_[f, i].mean())

    def capacity(r, i, exp):
        """How much more of a batch expiring at `exp` facility r could use in time."""
        months = max(0, exp - m)
        use = sum(F_[r, i, min(k, H - 1)] for k in range(months))
        own = sum(x[0] for x in state.batches[r][i] if x[1] > m)
        return max(0.0, use - own)

    def move(src, dst, i, qty, reason, prefer_batches=None):
        qty = int(math.floor(qty))
        if qty <= 0:
            return 0
        km = float(dist[src, dst]); key = (src, dst)
        marginal = 0.0 if key in trips else trip_cost(km)
        value = qty * cost[i]
        if km > C.TRANSFER_MAX_KM or value < C.MIN_MOVE_VALUE_NGN or value < C.MIN_VALUE_TO_COST * max(marginal, 1):
            return 0
        # pick batches: at-risk ones first (earliest expiry), else first-expiry-first-out
        src_b = sorted([x for x in state.batches[src][i] if x[0] > 0 and x[1] > m], key=lambda x: x[1])
        if prefer_batches is not None:
            src_b = [x for x in src_b if id(x) in prefer_batches] + [x for x in src_b if id(x) not in prefer_batches]
        left = qty; moved = []
        for x in src_b:
            if left <= 0:
                break
            t = min(x[0], left)
            moved.append((t, x[1])); left -= t
            if execute:
                x[0] -= t
        got = qty - left
        if got <= 0:
            return 0
        if execute:
            for t, e in moved:
                state.batches[dst][i].append([t, e, "transfer"])
        trips.add(key)
        transfers.append(dict(month=m, item=i, src=src, dst=dst, qty=got, km=round(km, 1),
                              value_ngn=got * cost[i], trip_cost_ngn=round(marginal),
                              expiry_month=min(e for _, e in moved), reason=reason,
                              src_at_risk=float(sum(at_risk.get((src, i), {}).values())),
                              dst_deficit=float(deficit[dst, i]),
                              dst_daily_use=float(F_[dst, i, 0] / 30.0)))
        return got

    # --- Rank: (1) at-risk stock to facilities that will run short; (2) at-risk stock to
    # facilities that can use it before expiry ("use first"); (3) excess stock to deficits.
    order_items = np.argsort(-cost)
    for i in order_items:
        risk_src = [(f, w) for (f, ii), w in at_risk.items() if ii == i]
        for src, waste in sorted(risk_src, key=lambda s: -sum(s[1].values())):
            remaining = sum(waste.values())
            batch_ids = {id(state.batches[src][i][k]) for k in waste}
            exp_min = min(state.batches[src][i][k][1] for k in waste)
            # pass 1 and 2
            for pass_no in (1, 2):
                receivers = [r for r in np.argsort(dist[src]) if r != src and dist[src, r] <= C.TRANSFER_MAX_KM]
                if pass_no == 1:
                    receivers = [r for r in receivers if deficit[r, i] > 0]
                for r in receivers:
                    if remaining <= 0:
                        break
                    cap = capacity(r, i, exp_min)
                    want = min(remaining, cap)
                    got = move(src, r, i, want, "expiry" if pass_no == 1 else "use_first", batch_ids)
                    if got:
                        remaining -= got
                        deficit[r, i] = max(0, deficit[r, i] - got)
        # pass 3: excess (not at risk) to remaining deficits
        for r in np.argsort(-deficit[:, i] * cost[i]):
            if deficit[r, i] <= 0:
                break
            for src in np.argsort(dist[r]):
                if src == r or excess[src, i] <= 0 or deficit[r, i] <= 0:
                    continue
                got = move(src, r, i, min(excess[src, i], deficit[r, i]), "stockout")
                if got:
                    excess[src, i] -= got; deficit[r, i] -= got
    return transfers


def pronta_orders(m, state, F_, items, execute=True):
    """Order enough to cover use until the following delivery, with a 25% buffer,
    counting only stock that will still be usable."""
    orders = {}
    if m % C.ORDER_EVERY != 0:
        return orders
    nF, nI = F_.shape[:2]
    for f in range(nF):
        for i in range(nI):
            _, _, left = project(state.batches[f][i], m, F_[f, i], months=1)
            target = (F_[f, i, 1] + F_[f, i, 2]) * C.PRONTA_COVER_MULT
            q = target - left[1]
            if q > 0:
                orders[(f, i)] = sim.carton_round(q, i)
                if execute:
                    state.pipeline[(f, i, m + 1)] = orders[(f, i)]
    return orders


def baseline_order_quantities(m, state, world):
    """What current practice would order this month (without changing state)."""
    out = {}
    if m % C.ORDER_EVERY != 0:
        return out
    nF, nI = world.bias.shape
    for f in range(nF):
        for i in range(nI):
            per = state.perceived[f, i]
            if state._recent[f][i]:
                per = (1 - C.PERCEPTION_SMOOTHING) * per + C.PERCEPTION_SMOOTHING * np.mean(state._recent[f][i][-2:]) * world.bias[f, i]
            q = C.BASELINE_MAX_MONTHS * per - sim.soh(state.batches[f][i])
            if q > 0:
                out[(f, i)] = sim.carton_round(q, i)
    return out


# ---------------------------------------------------------------- backtest
def run_pronta(state, world, fac, items, dist, model, disp, so, months, transfers=True, forecast_noise=0.0, seed=0):
    """Replay `months` with Pronta making the decisions. disp/so are the observed
    arrays (history before months[0]); they are extended with Pronta's own records."""
    disp = disp.copy(); so = so.copy()
    tlog = []
    rng = np.random.default_rng(seed)

    def policy(m, st, w, t_in, t_out, _tl, extra):
        adj = adjusted(disp, so)
        F_ = forecast(model, adj, so, m, fac, items)
        if forecast_noise:   # stress test: make forecasts deliberately worse
            F_ = F_ * rng.lognormal(0, forecast_noise, size=F_.shape)
        tr = plan(m, st, F_, fac, items, dist, execute=True) if transfers else []
        for t in tr:
            t_out[t["src"], t["item"]] += t["qty"]; t_in[t["dst"], t["item"]] += t["qty"]
        tlog.extend(tr)
        pronta_orders(m, st, F_, items, execute=True)

    logs = []; procured = {}
    for m in months:
        log = []
        procured[m] = sim.step(m, state, world, items, policy, log, [], None)
        for row in log:
            disp[row[0], row[1], m] = row[8]; so[row[0], row[1], m] = row[9]
        logs.extend(log)
    return pd.DataFrame(logs, columns=sim.LOG_COLS), pd.DataFrame(tlog), procured
