"""Simulated procurement saving per facility type, used to set and check the price.

Replays the Jun-Nov 2026 backtest (same seed and model as the pipeline), splits the
value of routine orders received by facility type, and writes
data/processed/saving_by_facility_type.csv (annualised: six months x 2).
Usage: python scripts/price_check.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
import pandas as pd
from pronta import config as C, sim, engine as E
from pronta.pipeline import simulate

S = simulate()
fac, items, dist, world, base = S["fac"], S["items"], S["dist"], S["world"], S["base"]
nF, nI, M = len(fac), len(items), C.N_MONTHS + 6
disp, so = E.observed_arrays(base, nF, nI, M)
adj = E.adjusted(disp, so)
model_bt = E.train_model(adj, so, fac, items, 6, C.BACKTEST_START - 1)
hist_d = disp.copy(); hist_s = so.copy()
hist_d[:, :, C.BACKTEST_START:] = np.nan; hist_s[:, :, C.BACKTEST_START:] = np.nan
months = list(range(C.BACKTEST_START, C.N_MONTHS))
lg, _, _ = E.run_pronta(sim.snapshot(S["snap"]), world, fac, items, dist, model_bt, hist_d, hist_s, months)
cost = items.unit_cost_ngn.values


def by_type(log):
    l = log.assign(ordered=log.received_routine * cost[log.i], expired_v=log.expired * cost[log.i],
                   ftype=fac.ftype.values[log.f])
    return l.groupby("ftype")[["ordered", "expired_v"]].sum()


b = by_type(base[base.m >= C.BACKTEST_START]); p = by_type(lg)
out = pd.DataFrame({"facilities": fac.groupby("ftype").size(),
                    "ordered_current": b.ordered, "ordered_pronta": p.ordered,
                    "expired_current": b.expired_v, "expired_pronta": p.expired_v})
out["saving_per_facility_year"] = (out.ordered_current - out.ordered_pronta) / out.facilities * 2
out.to_csv(os.path.join(ROOT, "data", "processed", "saving_by_facility_type.csv"))
print(out.round(0).to_string())
