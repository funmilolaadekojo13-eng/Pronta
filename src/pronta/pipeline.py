"""End-to-end pipeline: simulate, train, backtest, recommend, export.

Run:  python scripts/run_pipeline.py
Outputs go to data/raw, data/processed and app/data.js.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

from . import config as C
from . import engine as E
from . import sim


def label(m):
    return sim.month_label(m)


def pretty_month(m):
    y, mo = sim.month_label(m).split("-")
    return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(mo) - 1] + " " + y


def naira(x):
    return f"₦{x:,.0f}"


def simulate():
    fac, items, dist = sim.build_master()
    world = sim.build_world(fac, items)
    st = sim.initial_state(world, fac, items)
    log_a, _, proc_a = sim.run(st, world, items, range(C.BACKTEST_START))
    snap = sim.snapshot(st)
    log_b, _, proc_b = sim.run(st, world, items, range(C.BACKTEST_START, C.N_MONTHS))
    base = pd.concat([log_a, log_b], ignore_index=True)
    proc = {**proc_a, **proc_b}
    return dict(fac=fac, items=items, dist=dist, world=world, base=base, proc=proc,
                snap=snap, final_state=st)


def lmis_table(log, fac, items):
    out = log.copy()
    out.insert(0, "facility_id", fac.facility_id.values[out.f])
    out.insert(1, "item_id", items.item_id.values[out.i])
    out.insert(2, "month", [label(m) for m in out.m])
    return out


def summarise(log, proc, items, months, tr=None):
    c = items.unit_cost_ngn.values[log.i]; w = items.unit_weight_g.values[log.i]
    last = log[log.m == log.m.max()]
    d = dict(expired_value=float((log.expired * c).sum()),
             expired_kg=float((log.expired * w).sum() / 1000),
             stockout_days=float(log.stockout_days.sum()),
             stockout_share=float((log.stockout_days > 0).mean()),
             unmet_units=float((log.true_demand - log.dispensed).sum()),
             unmet_value=float(((log.true_demand - log.dispensed) * c).sum()),
             dispensed_units=float(log.dispensed.sum()),
             service_level=float(log.dispensed.sum() / log.true_demand.sum()),
             procured_value=float(sum(proc[m] for m in months)),
             closing_stock_value=float((last.closing_soh * items.unit_cost_ngn.values[last.i]).sum()))
    if tr is not None and len(tr):
        trips = tr.groupby(["month", "src", "dst"]).agg(km=("km", "first"), cost=("trip_cost_ngn", "sum"))
        d.update(transfers=int(len(tr)), trips=int(len(trips)), courier_cost=float(tr.trip_cost_ngn.sum()),
                 courier_km=float(trips.km.sum()), transferred_value=float(tr.value_ngn.sum()))
    else:
        d.update(transfers=0, trips=0, courier_cost=0.0, courier_km=0.0, transferred_value=0.0)
    return d


def monthly(log, proc, items):
    c = items.unit_cost_ngn.values[log.i]
    g = log.assign(ev=log.expired * c, uv=(log.true_demand - log.dispensed) * c,
                   inv=log.closing_soh * c, un=log.true_demand - log.dispensed)
    out = g.groupby("m").agg(expired_value=("ev", "sum"), stockout_days=("stockout_days", "sum"),
                             unmet_units=("un", "sum"), unmet_value=("uv", "sum"), inventory_value=("inv", "sum"))
    out["procured_value"] = [proc[m] for m in out.index]
    return out


def insights(base, fac, items, dist):
    c = items.unit_cost_ngn.values[base.i]
    b = base.assign(ev=base.expired * c, epv=base.expired_push * c)
    ins = {}
    ins["expired_value_24m"] = float(b.ev.sum())
    ins["expired_push_share"] = float(b.epv.sum() / b.ev.sum())
    by_item = b.groupby("i").ev.sum().sort_values(ascending=False)
    ins["top_expired_items"] = [dict(item=items.name[i], value=float(v)) for i, v in by_item.head(5).items()]
    ins["stockout_share"] = float((base.stockout_days > 0).mean())
    ins["unmet_value_24m"] = float(((base.true_demand - base.dispensed) * c).sum())
    ins["unmet_units_24m"] = float((base.true_demand - base.dispensed).sum())
    # waste and shortage side by side: an item expires at one facility while a
    # facility within 15 km has run out of the same item in the same month
    near = dist <= 15
    exp_ = base[base.expired > 0][["f", "i", "m"]]
    so_ = base[base.stockout_days > 0][["f", "i", "m"]]
    so_set = {}
    for f, i, m in so_.itertuples(index=False):
        so_set.setdefault((i, m), []).append(f)
    hit = 0
    for f, i, m in exp_.itertuples(index=False):
        if any(near[f, g] and g != f for g in so_set.get((i, m), [])):
            hit += 1
    ins["expiry_events"] = int(len(exp_))
    ins["expiry_with_nearby_stockout_share"] = float(hit / max(1, len(exp_)))
    # same facility, same month: one medicine expiring while another runs out
    fm_exp = set(map(tuple, exp_[["f", "m"]].values)); fm_so = set(map(tuple, so_[["f", "m"]].values))
    ins["facility_months_with_expiry"] = len(fm_exp)
    ins["facility_months_expiry_and_stockout_share"] = float(len(fm_exp & fm_so) / max(1, len(fm_exp)))
    # censoring: dispensing records understate demand where shelves ran empty
    ins["dispensing_understates_demand_by"] = float(1 - base.dispensed.sum() / base.true_demand.sum())
    # seasonality for antimalarials
    act = items.index[items.item_id == "ACT"][0]
    a = base[base.i == act].copy(); a["moy"] = [sim.month_of_year(m) for m in a.m]
    rainy = a[a.moy.isin([6, 7, 8, 9])]; dry = a[a.moy.isin([12, 1, 2, 3])]
    ins["act_rainy_vs_dry_demand"] = float(rainy.true_demand.mean() / dry.true_demand.mean() - 1)
    ins["act_stockout_share_rainy"] = float((rainy.stockout_days > 0).mean())
    ins["act_stockout_share_dry"] = float((dry.stockout_days > 0).mean())
    return ins


PLURAL = {"ACT": "packs", "RDT": "test kits", "AMOX": "courses", "PARA": "cards", "ORS": "sachets",
          "ZINC": "cards", "OXY": "ampoules", "MGSO4": "ampoules", "MISO": "tablets", "FEFO": "packs",
          "AMLO": "packs", "METF": "packs", "CEFT": "vials", "DMPA": "vials", "CHLX": "tubes",
          "SALB": "inhalers", "INS": "vials", "GLOV": "boxes"}


def explain(t, fac, items):
    it = items.loc[t["item"]]; s = fac.loc[t["src"]]; d = fac.loc[t["dst"]]
    q = t["qty"]; unit = PLURAL[it.item_id]
    exp = pretty_month(t["expiry_month"] - 1)
    days = q / t["dst_daily_use"] if t["dst_daily_use"] > 0 else None
    cover = f"about {days:.0f} days of its use" if days and days < 400 else "its upcoming use"
    if t["reason"] == "expiry":
        return (f"{s['name']} holds {t['src_at_risk']:,.0f} {unit} of {it['name']} that will expire unused "
                f"by the end of {exp} at its current rate of use. {d['name']}, {t['km']:.0f} km away, is forecast "
                f"to run short this cycle. Moving {q:,.0f} saves {naira(t['value_ngn'])} of stock from the incinerator "
                f"and covers {cover}.")
    if t["reason"] == "use_first":
        return (f"{q:,.0f} {unit} of {it['name']} at {s['name']} will expire unused by the end of {exp}. "
                f"{d['name']} ({t['km']:.0f} km) can use them before then, so its next order can be smaller. "
                f"Saves {naira(t['value_ngn'])}.")
    return (f"{d['name']} is forecast to run out of {it['name']} before its next delivery. {s['name']}, "
            f"{t['km']:.0f} km away, holds more than five months of supply. Moving {q:,.0f} {unit} covers {cover} "
            f"and avoids an emergency purchase.")


def run_all(root="."):
    raw = os.path.join(root, "data", "raw"); proc_dir = os.path.join(root, "data", "processed")
    os.makedirs(raw, exist_ok=True); os.makedirs(proc_dir, exist_ok=True)
    S = simulate()
    fac, items, dist, world, base = S["fac"], S["items"], S["dist"], S["world"], S["base"]
    nF, nI, M = len(fac), len(items), C.N_MONTHS + 6

    # ---------------- raw data (what an LMIS would hold) + simulation truth
    fac.to_csv(os.path.join(raw, "facilities.csv"), index=False)
    items.to_csv(os.path.join(raw, "medicines.csv"), index=False)
    lm = lmis_table(base, fac, items)
    lm.drop(columns=["f", "i", "m", "true_demand"]).to_csv(os.path.join(raw, "lmis_monthly.csv"), index=False)
    lm[["facility_id", "item_id", "month", "true_demand"]].to_csv(os.path.join(raw, "simulation_truth_demand.csv"), index=False)
    rows = []
    for f in range(nF):
        for i in range(nI):
            for q, e, src in S["final_state"].batches[f][i]:
                if q > 0:
                    rows.append(dict(facility_id=fac.facility_id[f], item_id=items.item_id[i], qty=int(q),
                                     usable_until=pretty_month(e - 1), expiry_month_index=int(e), source=src))
    pd.DataFrame(rows).to_csv(os.path.join(raw, "stock_batches_end_nov2026.csv"), index=False)

    # ---------------- model: train on history before the backtest, evaluate on it
    disp, so = E.observed_arrays(base, nF, nI, M)
    adj = E.adjusted(disp, so)
    model_bt = E.train_model(adj, so, fac, items, 6, C.BACKTEST_START - 1)
    true = np.full((nF, nI, M), np.nan); true[base.f, base.i, base.m] = base.true_demand
    ev = []
    for t in range(C.BACKTEST_START, C.N_MONTHS):
        Fm = E.forecast(model_bt, adj, so, t, fac, items); Fn = E.naive_forecast(disp, t)
        for h in range(E.H):
            if t + h < C.N_MONTHS:
                for i in range(nI):
                    ev.append(dict(t=t, h=h, item=items.item_id[i], actual=np.nansum(true[:, i, t + h]),
                                   abs_err_ml=np.nansum(np.abs(true[:, i, t + h] - Fm[:, i, h])),
                                   abs_err_naive=np.nansum(np.abs(true[:, i, t + h] - Fn[:, i, h])),
                                   pred_ml=Fm[:, i, h].sum(), pred_naive=Fn[:, i, h].sum()))
    ev = pd.DataFrame(ev); ev.to_csv(os.path.join(proc_dir, "forecast_evaluation.csv"), index=False)
    acc = dict(wape_ml=float(ev.abs_err_ml.sum() / ev.actual.sum()),
               wape_naive=float(ev.abs_err_naive.sum() / ev.actual.sum()))
    acc["improvement"] = 1 - acc["wape_ml"] / acc["wape_naive"]
    acc_item = ev.groupby("item").apply(lambda d: pd.Series(dict(
        wape_ml=d.abs_err_ml.sum() / d.actual.sum(), wape_naive=d.abs_err_naive.sum() / d.actual.sum())),
        include_groups=False).reset_index()

    # ---------------- backtest: replay Jun-Nov 2026 with Pronta deciding
    hist_d = disp.copy(); hist_s = so.copy()
    hist_d[:, :, C.BACKTEST_START:] = np.nan; hist_s[:, :, C.BACKTEST_START:] = np.nan
    months = list(range(C.BACKTEST_START, C.N_MONTHS))
    base_bt = base[base.m >= C.BACKTEST_START]
    res = {"Current practice": summarise(base_bt, S["proc"], items, months)}
    runs = {}
    for name, kw in [("Pronta", {}), ("Pronta, orders only", dict(transfers=False)),
                     ("Pronta, forecasts 30% noisier", dict(forecast_noise=0.3))]:
        lg, tr, pc = E.run_pronta(sim.snapshot(S["snap"]), world, fac, items, dist, model_bt, hist_d, hist_s,
                                  months, **kw)
        res[name] = summarise(lg, pc, items, months, tr)
        runs[name] = (lg, tr, pc)
    scen = pd.DataFrame(res).T
    scen.to_csv(os.path.join(proc_dir, "backtest_scenarios.csv"))
    lg_p, tr_p, pc_p = runs["Pronta"]
    mb = monthly(base_bt, S["proc"], items); mp = monthly(lg_p, pc_p, items)
    bt_month = pd.concat({"current": mb, "pronta": mp}, axis=1)
    bt_month.index = [label(m) for m in bt_month.index]
    bt_month.to_csv(os.path.join(proc_dir, "backtest_monthly.csv"))
    tr_out = tr_p.copy()
    tr_out["item"] = items.item_id.values[tr_out["item"]]
    tr_out["src"] = fac.facility_id.values[tr_out.src]; tr_out["dst"] = fac.facility_id.values[tr_out.dst]
    tr_out["month"] = [label(m) for m in tr_out.month]
    tr_out.to_csv(os.path.join(proc_dir, "backtest_transfers.csv"), index=False)

    # ---------------- today: recommendations for Dec 2026 from the real end-of-Nov state
    model = E.train_model(adj, so, fac, items, 6, C.N_MONTHS - 1)
    m = C.DECISION_MONTH
    Fd = E.forecast(model, adj, so, m, fac, items)
    work = sim.snapshot(S["final_state"])
    status = []
    for f in range(nF):
        for i in range(nI):
            b = work.batches[f][i]
            short, _, _ = E.project(b, m, Fd[f, i], months=1, inflate=1.15)
            _, waste, _ = E.project(b, m, Fd[f, i], months=6)
            usable = sum(x[0] for x in b if x[1] > m)
            risk = sum(waste.values())
            first_exp = min([x[1] for x in b if x[0] > 0 and x[1] > m], default=None)
            status.append(dict(f=f, i=i, usable=usable, at_risk=risk, deficit=sum(short),
                               forecast=Fd[f, i].tolist(), cover=usable / max(Fd[f, i, 0], 0.1),
                               first_expiry=pretty_month(first_exp - 1) if first_exp else None))
    baseline_q = E.baseline_order_quantities(m, work, world)
    transfers = E.plan(m, work, Fd, fac, items, dist, execute=True)
    pronta_q = E.pronta_orders(m, work, Fd, items, execute=False)
    cost = items.unit_cost_ngn.values
    for k, t in enumerate(transfers):
        t["id"] = f"T-{k+1:03d}"; t["explanation"] = explain(t, fac, items)
    st_df = pd.DataFrame(status)

    def cat(r):
        if r.at_risk > 0:
            return "expiring"
        if r.deficit > 0:
            return "short"
        if r.cover > 6:
            return "overstocked"
        return "ok"
    st_df["status"] = st_df.apply(cat, axis=1)
    st_df["baseline_order"] = [baseline_q.get((r.f, r.i), 0) for r in st_df.itertuples()]
    st_df["pronta_order"] = [pronta_q.get((r.f, r.i), 0) for r in st_df.itertuples()]
    out = st_df.copy(); out.insert(0, "facility_id", fac.facility_id.values[out.f]); out.insert(1, "item_id", items.item_id.values[out.i])
    out.drop(columns=["f", "i"]).to_csv(os.path.join(proc_dir, "dec2026_status_and_orders.csv"), index=False)
    tdf = pd.DataFrame(transfers)
    if len(tdf):
        t2 = tdf.copy(); t2["item"] = items.item_id.values[t2["item"]]
        t2["src"] = fac.facility_id.values[t2.src]; t2["dst"] = fac.facility_id.values[t2.dst]
        t2.to_csv(os.path.join(proc_dir, "dec2026_transfers.csv"), index=False)

    ins = insights(base, fac, items, dist)
    real = None
    rp = os.path.join(root, "data", "real", "salesmonthly.csv")
    if os.path.exists(rp):
        from . import real_validation as RV
        rdf, rcols = RV.load(rp, os.path.join(root, "data", "real", "salesdaily.csv"))
        rres = RV.backtest(rdf, rcols)
        rsum, rby = RV.summary(rres)
        rres.to_csv(os.path.join(proc_dir, "real_data_forecast_backtest.csv"), index=False)
        real = dict(rsum, notes=rdf.attrs.get("notes", []),
                    by_group=[dict(code=k, name=r["name"], pronta=float(r.pronta), avg3=float(r.avg3),
                                   last_year=float(r.last_year)) for k, r in rby.iterrows()])
    meta = dict(accuracy=acc, insights=ins, real_validation=real)
    with open(os.path.join(proc_dir, "summary.json"), "w") as fh:
        json.dump(dict(meta, scenarios=res), fh, indent=2)

    # ---------------- app data
    app = dict(
        generated_for=pretty_month(m), history_months=[pretty_month(x) for x in range(C.N_MONTHS)],
        forecast_months=[pretty_month(m + h) for h in range(E.H)],
        facilities=[dict(id=r.facility_id, name=r["name"], lga=r.lga, type=r.ftype, lat=round(r.lat, 5),
                         lon=round(r.lon, 5)) for _, r in fac.iterrows()],
        items=[dict(id=r.item_id, name=r["name"], unit=r.unit, units=PLURAL[r.item_id], cost=int(r.unit_cost_ngn), shelf=int(r.shelf_life_m),
                    weight_g=int(r.unit_weight_g), cold=bool(r.cold_chain)) for _, r in items.iterrows()],
        status=[dict(f=int(r.f), i=int(r.i), usable=int(r.usable), at_risk=int(round(r.at_risk)),
                     deficit=int(round(r.deficit)), cover=round(float(r.cover), 1), status=r.status,
                     first_expiry=r.first_expiry, forecast=[round(x, 1) for x in r.forecast],
                     baseline_order=int(r.baseline_order), pronta_order=int(r.pronta_order))
                for r in st_df.itertuples()],
        history={f"{f}-{i}": dict(d=[int(x) for x in disp[f, i, :C.N_MONTHS]],
                                  s=[int(x) for x in so[f, i, :C.N_MONTHS]],
                                  e=[int(x) for x in base[(base.f == f) & (base.i == i)].sort_values("m").expired])
                 for f in range(nF) for i in range(nI)},
        transfers=[dict(id=t["id"], item=int(t["item"]), src=int(t["src"]), dst=int(t["dst"]), qty=int(t["qty"]),
                        km=t["km"], value=int(t["value_ngn"]), cost=int(t["trip_cost_ngn"]), reason=t["reason"],
                        expiry=pretty_month(t["expiry_month"] - 1), explanation=t["explanation"]) for t in transfers],
        backtest=dict(months=[pretty_month(x) for x in months],
                      current={k: [float(v) for v in mb[k].values] for k in mb.columns},
                      pronta={k: [float(v) for v in mp[k].values] for k in mp.columns},
                      scenarios=res),
        accuracy=dict(acc, by_item=acc_item.to_dict(orient="records")),
        insights=ins, real_validation=real,
        params=dict(max_km=C.TRANSFER_MAX_KM, trip_fixed=C.TRIP_FIXED_NGN, trip_per_km=C.TRIP_PER_KM_NGN,
                    min_ratio=C.MIN_VALUE_TO_COST, min_move=C.MIN_MOVE_VALUE_NGN))
    app_dir = os.path.join(root, "app"); os.makedirs(app_dir, exist_ok=True)
    with open(os.path.join(app_dir, "data.js"), "w") as fh:
        fh.write("// Generated by scripts/run_pipeline.py. Simulated data, see README.\n")
        fh.write("window.PRONTA = " + json.dumps(app, separators=(",", ":")) + ";\n")
    return dict(S=S, real=real, acc=acc, acc_item=acc_item, scen=scen, bt_month=bt_month, transfers=transfers,
                status=st_df, insights=ins, model=model, model_bt=model_bt, runs=runs)
