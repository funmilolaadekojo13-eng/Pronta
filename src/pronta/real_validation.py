"""Validate Pronta's forecasting approach on REAL dispensing data.

Data: "Pharma sales data" (Kaggle, Milan Zdravkovic): monthly sales of 8 medicine
groups (ATC classes) from one pharmacy, Jan 2014 to Oct 2019. File: data/real/salesmonthly.csv

The test mirrors how Pronta is used: at the start of each month, forecast the next
0 to 3 months from history only, then compare against what was actually sold.
Comparators are what store-keepers typically use: the average of the last 3 months,
and "same month last year".
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

H = 4
ATC = {"M01AB": "Anti-inflammatories (acetic acid derivatives)", "M01AE": "Anti-inflammatories (propionic acid derivatives)",
       "N02BA": "Analgesics (salicylic acid)", "N02BE": "Analgesics and antipyretics (anilides, e.g. paracetamol)",
       "N05B": "Anxiolytics", "N05C": "Hypnotics and sedatives", "R03": "Drugs for obstructive airway diseases",
       "R06": "Antihistamines for systemic use"}


def load(path, daily_path=None):
    """Load the monthly file. Two cleaning steps, both documented in the notebook:
    1. January 2017 is all zeros in the monthly file (a missing record, not zero sales);
       it is replaced by the month's total from the daily file when that is given.
    2. October 2019 is dropped: sales stop on 8 October, so the month is incomplete."""
    df = pd.read_csv(path)
    df["datum"] = pd.to_datetime(df["datum"])
    df = df.sort_values("datum").reset_index(drop=True)
    cols = [c for c in ATC if c in df.columns]
    notes = []
    zero = df[cols].sum(axis=1) <= 1
    if zero.any() and daily_path:
        d = pd.read_csv(daily_path); d["datum"] = pd.to_datetime(d["datum"])
        dm = d.set_index("datum")[cols].resample("ME").sum()
        for k in df.index[zero]:
            df.loc[k, cols] = dm.loc[df.loc[k, "datum"], cols].values
            notes.append(f"{df.loc[k, 'datum'].date()}: all-zero record replaced with the daily file's monthly total")
    last = df["datum"].iloc[-1]
    if last.year == 2019 and last.month == 10:
        df = df.iloc[:-1]
        notes.append("2019-10: dropped (incomplete month)")
    df.attrs["notes"] = notes
    return df, cols


def _features(Y, t, sidx, moys):
    """Rows for every series, forecasting t+h from data before t."""
    S = Y.shape[0]
    rows = []
    for h in range(H):
        tm = t + h
        for s in range(S):
            x = Y[s, :t]
            n = len(x)
            lag = lambda k: x[n - k] if n - k >= 0 else np.nan
            ma = lambda k: x[max(0, n - k):].mean() if n else np.nan
            l12 = tm - 12
            rows.append([lag(1), lag(2), lag(3), ma(3), ma(6), ma(12), Y[s, l12] if 0 <= l12 < t else np.nan,
                         x.mean(), ma(3) / ma(6) if ma(6) > 0 else 1.0,
                         sidx[s, moys[tm] - 1], sidx[s, moys[tm] - 1] / sidx[s, moys[t - 1] - 1],
                         math.sin(2 * math.pi * moys[tm] / 12), math.cos(2 * math.pi * moys[tm] / 12), h, s])
    return np.array(rows, float)


def _season_index(Y, upto, moys):
    S = Y.shape[0]
    idx = np.ones((S, 12))
    for s in range(S):
        overall = Y[s, :upto].mean()
        for moy in range(1, 13):
            ms = [m for m in range(upto) if moys[m] == moy]
            if ms and overall > 0:
                idx[s, moy - 1] = Y[s, ms].mean() / overall
    return idx


def backtest(df, cols, test_months=24, min_train=24):
    Y = df[cols].values.T.astype(float)          # [series, months]
    moys = list(df["datum"].dt.month.values)
    moys += [((moys[-1] + k - 1) % 12) + 1 for k in range(1, H + 1)]   # months beyond the data
    M = Y.shape[1]
    start = M - test_months
    rows = []
    for t in range(start, M):
        # retrain each month on everything known so far (as Pronta would)
        sidx = _season_index(Y, t, moys)
        X, y = [], []
        for tt in range(min_train // 2, t):
            for h in range(H):
                if tt + h < t:
                    X.append(_features(Y, tt, sidx, moys)[h * Y.shape[0]:(h + 1) * Y.shape[0]])
                    y.append(Y[:, tt + h])
        X = np.vstack(X); y = np.concatenate(y)
        model = HistGradientBoostingRegressor(loss="poisson", max_iter=200, learning_rate=0.05,
                                              max_leaf_nodes=15, min_samples_leaf=10,
                                              categorical_features=[X.shape[1] - 1], random_state=0)
        model.fit(X, y)
        P = np.clip(model.predict(_features(Y, t, sidx, moys)), 0, None).reshape(H, Y.shape[0])
        for h in range(H):
            if t + h >= M:
                continue
            for s in range(Y.shape[0]):
                actual = Y[s, t + h]
                naive3 = Y[s, t - 3:t].mean()
                snaive = Y[s, t + h - 12] if t + h - 12 >= 0 else naive3
                rows.append(dict(origin=str(df["datum"].iloc[t].date()), target=str(df["datum"].iloc[t + h].date()),
                                 h=h, series=cols[s], actual=actual, pronta=P[h, s], avg3=naive3, last_year=snaive))
    return pd.DataFrame(rows)


def summary(res):
    def w(col, d=res):
        return float(np.abs(d.actual - d[col]).sum() / d.actual.sum())
    out = dict(wape_pronta=w("pronta"), wape_avg3=w("avg3"), wape_last_year=w("last_year"),
               n_forecasts=int(len(res)), test_from=res.target.min(), test_to=res.target.max())
    out["improvement_vs_avg3"] = 1 - out["wape_pronta"] / out["wape_avg3"]
    out["improvement_vs_last_year"] = 1 - out["wape_pronta"] / out["wape_last_year"]
    by = res.groupby("series").apply(lambda d: pd.Series(dict(pronta=w("pronta", d), avg3=w("avg3", d),
                                                               last_year=w("last_year", d))), include_groups=False)
    by["name"] = [ATC[s] for s in by.index]
    return out, by

