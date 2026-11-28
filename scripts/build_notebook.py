"""Build notebooks/pronta_analysis.ipynb and execute it, embedding outputs.

Usage: python scripts/build_notebook.py
(The notebook can also be opened and re-run in Jupyter or Google Colab.)
"""
import ast
import base64
import contextlib
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_DIR = os.path.join(ROOT, "notebooks")

CELLS = [
("md", """# Pronta: the right medicine, ready where it's needed

**10Alytics Global Hackathon 2026 · SDG 12 Responsible Consumption and Production · Health track**

> *How can healthcare providers increase patient capacity and improve the availability of essential medical supplies while reducing resource wastage, unnecessary procurement, and the environmental impact of healthcare operations?*

In Nigerian public facilities the same medicine often expires on one shelf while a clinic a few kilometres away has run out. Orders are based on habit rather than consumption, programme deliveries arrive unrequested and short-dated, and dispensing records hide demand whenever shelves are empty.

Pronta is a decision tool for a state or LGA logistics unit. Each month it:

1. **Finds** where stock will expire unused and where it will run out, using a demand forecast per facility and medicine.
2. **Ranks** transfers of at-risk or excess stock to nearby facilities that can use it, keeping only moves worth at least 5x their courier cost.
3. **Explains** each move in plain language, so a pharmacist can approve it in seconds.
4. **Right-sizes orders** so facilities stop buying what they will not use.

**About the data.** Facility-level stock data for Lagos is not public. This notebook therefore uses a **simulated logistics information system (LMIS)** for 40 fictional facilities placed in 10 real Lagos LGAs, 18 essential medicines and 24 months (Dec 2024 to Nov 2026). The simulation reproduces the mechanisms reported in the literature: habit-based ordering, unrequested short-dated programme deliveries, whole-carton supply, supplier shortfalls, seasonality and service disruptions. The model only sees what a real LMIS records; true patient demand is kept separately and used only to score results. Every number below is from this simulation and should be read as an estimate to be validated on real LMIS data."""),
("code", """import sys, os
sys.path.insert(0, os.path.join('..', 'src'))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from pronta import config as C, sim, engine as E
from pronta.pipeline import simulate, insights, summarise, monthly, run_all

plt.rcParams.update({'figure.dpi': 110, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.alpha': 0.25, 'font.size': 10})
GREY, TEAL, RED, AMBER = '#9aa0a6', '#0f766e', '#c2410c', '#b45309'
pd.set_option('display.width', 140); pd.set_option('display.max_columns', 20)

S = simulate()
fac, items, base = S['fac'], S['items'], S['base']
print(f"{len(fac)} facilities, {len(items)} medicines, {base.m.nunique()} months, {len(base):,} facility-medicine-months")"""),
("md", "## 1. The data\n\nEach row is one facility, one medicine, one month, as a logistics information system would record it."),
("code", """lmis = pd.read_csv('../data/raw/lmis_monthly.csv')
lmis.head()"""),
("code", """items[['item_id', 'name', 'unit', 'unit_cost_ngn', 'shelf_life_m', 'season', 'programme_push']]"""),
("md", "## 2. Exploratory analysis: where the waste and the shortages are"),
("code", """cost = items.unit_cost_ngn.values
b = base.assign(expired_value=base.expired * cost[base.i], push_value=base.expired_push * cost[base.i],
                unmet_value=(base.true_demand - base.dispensed) * cost[base.i])
by_item = b.groupby('i')[['expired_value', 'push_value']].sum()
by_item.index = items.item_id.values[by_item.index]
by_item = by_item.sort_values('expired_value')
fig, ax = plt.subplots(figsize=(8, 5))
ax.barh(by_item.index, by_item.push_value / 1e6, color=RED, label='Unrequested programme deliveries')
ax.barh(by_item.index, (by_item.expired_value - by_item.push_value) / 1e6, left=by_item.push_value / 1e6,
        color=GREY, label='Routine orders')
ax.set_xlabel('Expired stock, N million (24 months, 40 facilities)')
ax.set_title('Antimalarials and test kits dominate expiry, mostly from unrequested deliveries')
ax.legend(frameon=False); plt.tight_layout(); plt.show()
print(f"Expired stock: N{b.expired_value.sum()/1e6:,.1f}m; {b.push_value.sum()/b.expired_value.sum():.0%} from unrequested deliveries")
print(f"Demand that went unmet because shelves were empty: N{b.unmet_value.sum()/1e6:,.0f}m")"""),
("code", """mon = b.groupby('m').agg(expired=('expired_value', 'sum'), so=('stockout_days', 'sum'))
lbl = [sim.month_label(m) for m in mon.index]
fig, ax1 = plt.subplots(figsize=(9, 3.6))
ax1.bar(range(len(mon)), mon.expired / 1e6, color=RED, alpha=0.7, label='Expired stock (N m)')
ax2 = ax1.twinx(); ax2.plot(range(len(mon)), mon.so, color=TEAL, lw=2, label='Stockout days')
ax1.set_xticks(range(0, len(mon), 3)); ax1.set_xticklabels(lbl[::3], rotation=0)
ax1.set_ylabel('Expired stock, N m'); ax2.set_ylabel('Stockout days (all facilities)'); ax2.grid(False)
ax1.set_title('Waste and shortages happen at the same time, every month')
fig.legend(loc='upper left', bbox_to_anchor=(0.08, 0.92), frameon=False); plt.tight_layout(); plt.show()"""),
("md", "### The key insight: it is a distribution problem, not only a money problem"),
("code", """ins = insights(base, fac, items, S['dist'])
print(f"{ins['expiry_with_nearby_stockout_share']:.0%} of expiry events happened in a month when a facility within 15 km had run out of the same medicine.")
print(f"{ins['facility_months_expiry_and_stockout_share']:.0%} of facility-months with an expiry also had a stockout of another medicine.")
print(f"Dispensing records understate true demand by {ins['dispensing_understates_demand_by']:.0%}, because nothing is recorded while shelves are empty.")
print(f"Antimalarial demand is {ins['act_rainy_vs_dry_demand']:.0%} higher in the rainy season (Jun-Sep) than the dry season (Dec-Mar);")
print(f"   stockouts hit {ins['act_stockout_share_rainy']:.0%} of facility-months in the rains vs {ins['act_stockout_share_dry']:.0%} in the dry season.")
print()
print("Caveat: the first two figures emerge from how the network behaves. The seasonal rise and the share of expiry from")
print("unrequested deliveries largely reflect the simulation's settings, so read them as illustrations, not measurements.")"""),
("code", """fe = b.groupby('f').agg(expired=('expired_value', 'sum'), so=('stockout_days', 'sum'))
fig, ax = plt.subplots(figsize=(7.5, 5))
sc = ax.scatter(fac.lon, fac.lat, s=20 + fe.expired / 2e4, c=fe.so, cmap='YlOrRd', edgecolor='k', linewidth=0.4)
for _, r in fac[fac.ftype == 'Secondary'].iterrows():
    ax.annotate(r.lga, (r.lon, r.lat), fontsize=8, xytext=(4, 4), textcoords='offset points')
plt.colorbar(sc, label='Stockout days (24 months)')
ax.set_title('Every LGA has both: big bubbles (expiry) next to dark ones (stockouts)')
ax.set_xlabel('Longitude'); ax.set_ylabel('Latitude'); plt.tight_layout(); plt.show()"""),
("md", """## 3. Forecasting demand

A store-keeper typically orders from the average of the last few months' dispensing. That has two flaws: it misses seasonality, and it treats months when the shelf was empty as low-demand months.

Pronta's forecast corrects dispensing for days out of stock, then uses gradient-boosted trees (Poisson loss) with lags, rolling means, a learned seasonal index, facility type and medicine as features. One model forecasts 0 to 3 months ahead. It is trained only on data before June 2026 and tested on June to November 2026 against true demand."""),
("code", """nF, nI, M = len(fac), len(items), C.N_MONTHS + 6
disp, so = E.observed_arrays(base, nF, nI, M)
adj = E.adjusted(disp, so)
model_bt = E.train_model(adj, so, fac, items, 6, C.BACKTEST_START - 1)
true = np.full((nF, nI, M), np.nan); true[base.f, base.i, base.m] = base.true_demand
rows = []
for t in range(C.BACKTEST_START, C.N_MONTHS):
    Fm, Fn = E.forecast(model_bt, adj, so, t, fac, items), E.naive_forecast(disp, t)
    for h in range(E.H):
        if t + h < C.N_MONTHS:
            a = true[:, :, t + h]
            rows.append(dict(h=h, actual=np.nansum(a), err_ml=np.nansum(np.abs(a - Fm[:, :, h])),
                             err_naive=np.nansum(np.abs(a - Fn[:, :, h]))))
ev = pd.DataFrame(rows).groupby('h').sum()
ev['WAPE Pronta'] = ev.err_ml / ev.actual; ev['WAPE 3-month average'] = ev.err_naive / ev.actual
ev.index = [f'{h} month(s) ahead' for h in ev.index]
overall = 1 - ev.err_ml.sum() / ev.err_naive.sum()
print(f"Pronta's forecast error is {overall:.0%} lower than the 3-month average (weighted absolute % error).")
ev[['WAPE Pronta', 'WAPE 3-month average']].round(3)"""),
("code", """i0 = int(items.index[items.item_id == 'ACT'][0])
# pick the facility whose antimalarial shelves were empty most often, to show the hidden demand
f0 = int(base[(base.i == i0)].groupby('f').stockout_days.sum().idxmax())
pred = [E.forecast(model_bt, adj, so, t, fac, items)[f0, i0, 0] for t in range(C.BACKTEST_START, C.N_MONTHS)]
naive = [E.naive_forecast(disp, t)[f0, i0, 0] for t in range(C.BACKTEST_START, C.N_MONTHS)]
x = range(C.N_MONTHS)
fig, ax = plt.subplots(figsize=(9, 3.6))
ax.plot(x, disp[f0, i0, :C.N_MONTHS], color=GREY, lw=2.5, label='Recorded dispensing')
ax.plot(x, true[f0, i0, :C.N_MONTHS], ':', color='k', lw=1.5, zorder=5, label='True demand (hidden from model)')
bt = list(range(C.BACKTEST_START, C.N_MONTHS))
ax.plot(bt, naive, '--', color=AMBER, label='3-month average'); ax.plot(bt, pred, color=TEAL, lw=2.5, label='Pronta forecast')
ax.axvline(C.BACKTEST_START - 0.5, color='k', alpha=0.3); ax.set_xticks(range(0, C.N_MONTHS, 3))
ax.set_xticklabels([sim.month_label(m) for m in range(0, C.N_MONTHS, 3)])
ax.set_title(f"{fac.name[f0]}: artemether-lumefantrine packs per month"); ax.legend(frameon=False, fontsize=8, ncol=2)
plt.tight_layout(); plt.show()"""),
("md", """### 3b. Does the forecasting approach work on real data?

The simulated test can only show the model learns what the simulation contains. So we also tested the same approach on **real dispensing data**: monthly sales of 8 medicine groups (ATC classes) from one pharmacy's point-of-sale system, 2014 to 2019 ("Pharma sales data", Milan Zdravkovic, Kaggle, CC BY-NC 4.0; see `data/real/README.md`).

The test mirrors live use: at the start of each month from October 2017 to September 2019, retrain on the past only, forecast 0 to 3 months ahead, and compare with what was actually sold. Comparators: the average of the last 3 months (what store-keepers typically use) and "same month last year"."""),
("code", """from pronta import real_validation as RV
rdf, rcols = RV.load('../data/real/salesmonthly.csv', '../data/real/salesdaily.csv')
print('Cleaning:', '; '.join(rdf.attrs['notes']))
rres = RV.backtest(rdf, rcols)
rsum, rby = RV.summary(rres)
print(f"{rsum['n_forecasts']} real forecasts, {rsum['test_from']} to {rsum['test_to']}")
print(f"Weighted error: Pronta {rsum['wape_pronta']:.0%} | 3-month average {rsum['wape_avg3']:.0%} | same month last year {rsum['wape_last_year']:.0%}")
print(f"Pronta's error is {rsum['improvement_vs_avg3']:.0%} lower than the 3-month average and {rsum['improvement_vs_last_year']:.0%} lower than last year's figure.")
rby[['name', 'pronta', 'avg3', 'last_year']].rename(columns={'pronta': 'Pronta', 'avg3': '3-month average', 'last_year': 'Same month last year'}).round(3)"""),
("code", """fig, axs = plt.subplots(1, 2, figsize=(12, 3.8), gridspec_kw={'width_ratios': [1.6, 1]})
g = 'N02BE'; one = rres[(rres.series == g) & (rres.h == 0)]
hist = rdf[['datum', g]]
axs[0].plot(hist.datum, hist[g], color='k', lw=1.2, label='Actual sales')
axs[0].plot(pd.to_datetime(one.target), one.avg3, '--', color=AMBER, label='3-month average')
axs[0].plot(pd.to_datetime(one.target), one.pronta, color=TEAL, lw=2.5, label='Pronta forecast')
axs[0].set_title('Real pharmacy: paracetamol-type analgesics, units per month'); axs[0].legend(frameon=False, fontsize=8)
b = rby.sort_values('avg3')
y = np.arange(len(b))
axs[1].barh(y + 0.2, b.avg3, 0.4, color=GREY, label='3-month average'); axs[1].barh(y - 0.2, b.pronta, 0.4, color=TEAL, label='Pronta')
axs[1].set_yticks(y); axs[1].set_yticklabels(b.index); axs[1].set_xlabel('Forecast error (WAPE)'); axs[1].legend(frameon=False, fontsize=8)
axs[1].set_title('Error by medicine group')
plt.tight_layout(); plt.show()"""),
("md", """**What the real data says.** Pronta's approach cuts error by about a third overall, and the gains come where they matter most for waste and stockouts: medicines whose demand swings with the seasons (paracetamol-type analgesics, antihistamines, airway drugs), where a 3-month average is always a step behind. For four steady groups the simple average was as good or better. That is a useful lesson for deployment: for steady medicines, Pronta can keep the simple rule and save its model for the seasonal ones."""),
("md", """## 4. The engine: finding at-risk stock and planning transfers

For every facility and medicine, Pronta projects stock forward month by month, first-expiry-first-out, against the forecast. Batches that would expire before they are used are **at risk**; months where the projection runs dry are **deficits**. Transfers are matched within 30 km, at-risk stock first, and a move is kept only if it is worth at least 5x the courier cost (N2,000 + N200 per km) and at least N30,000.

Below: the plan for **December 2026**, computed from the end-of-November stock."""),
("code", """out = run_all('..')
tr = pd.DataFrame(out['transfers'])
print(f"{len(tr)} moves recommended for December 2026: N{tr.value_ngn.sum()/1e6:,.1f}m of medicine for N{tr.trip_cost_ngn.sum()/1e6:,.2f}m of courier cost")
print(tr.reason.map({'expiry': 'At-risk stock to a facility running short', 'use_first': 'At-risk stock used first elsewhere',
                     'stockout': 'Excess stock to a facility running short'}).value_counts().to_string())
for t in tr.sort_values('value_ngn', ascending=False).head(3).explanation:
    print('\\n- ' + t)"""),
("code", """st = out['status']
o = st.assign(cost=cost[st.i])
spend_now = (o.baseline_order * o.cost).sum(); spend_pronta = (o.pronta_order * o.cost).sum()
print(f"December orders: current practice would spend N{spend_now/1e6:,.0f}m; Pronta's quantities cost N{spend_pronta/1e6:,.0f}m ({1-spend_pronta/spend_now:.0%} less).")
st.status.value_counts().rename({'ok': 'OK', 'short': 'Will run short', 'overstocked': 'Over 6 months of stock', 'expiring': 'Will expire unused'})"""),
("md", """## 5. Impact: replaying June to November 2026

We replay the last six months twice from the same starting stock, with the same patients, the same supplier shortfalls and the same unrequested deliveries. The only difference is who decides: current practice, or Pronta. Two extra runs separate the two levers (better orders vs transfers) and stress-test the result with deliberately worse forecasts."""),
("code", """scen = out['scen'][['expired_value', 'expired_kg', 'stockout_days', 'unmet_units', 'service_level', 'procured_value',
                     'closing_stock_value', 'trips', 'courier_cost', 'courier_km']].copy()
for c in ['expired_value', 'procured_value', 'closing_stock_value', 'courier_cost']:
    scen[c] = (scen[c] / 1e6).round(2)
scen = scen.rename(columns={'expired_value': 'Expired (N m)', 'expired_kg': 'Waste (kg)', 'stockout_days': 'Stockout days',
                            'unmet_units': 'Unmet requests', 'service_level': 'Demand met', 'procured_value': 'Procurement (N m)',
                            'closing_stock_value': 'Stock held (N m)', 'trips': 'Courier trips', 'courier_cost': 'Courier (N m)',
                            'courier_km': 'Courier km'})
scen.round(3)"""),
("code", """bm = out['bt_month']
fig, axs = plt.subplots(1, 3, figsize=(12, 3.4))
for ax, k, ttl, sc in [(axs[0], 'expired_value', 'Expired stock (N m)', 1e6), (axs[1], 'stockout_days', 'Stockout days', 1),
                       (axs[2], 'procured_value', 'Procurement spend (N m)', 1e6)]:
    ax.plot(bm.index, bm[('current', k)] / sc, color=GREY, lw=2.5, marker='o', label='Current practice')
    ax.plot(bm.index, bm[('pronta', k)] / sc, color=TEAL, lw=2.5, marker='o', label='Pronta')
    ax.set_title(ttl); ax.tick_params(axis='x', rotation=45)
axs[0].legend(frameon=False); plt.tight_layout(); plt.show()
r = out['scen']; c0, p = r.loc['Current practice'], r.loc['Pronta']
print(f"Expired stock {1-p.expired_value/c0.expired_value:.0%} lower; stockout days {1-p.stockout_days/c0.stockout_days:.0%} lower;")
print(f"{c0.unmet_units-p.unmet_units:,.0f} more patient requests met; procurement {1-p.procured_value/c0.procured_value:.0%} lower;")
print(f"{c0.expired_kg-p.expired_kg:,.0f} kg less pharmaceutical waste to incinerate; courier cost N{p.courier_cost/1e6:.2f}m over {p.trips:.0f} trips.")"""),
("md", """**Reading the levers.** Better orders alone cut procurement by about a fifth but barely touch expiry, because most expired stock arrives unrequested. Transfers are what rescue that stock. With forecasts made 30% noisier on purpose, the results hold, so the gain does not depend on a perfect model.

## 6. Recommendations

1. **Pilot in one LGA cluster** (for example Alimosho, Ikeja and Oshodi-Isolo, 12 facilities) with the State Logistics Management Coordination Unit, using their existing LMIS reports. Success measures: expired value, stockout days, share of demand met, procurement spend.
2. **Flag unrequested programme deliveries** at receipt and redistribute them in the same week. In this simulation they caused about seven in ten naira of expiry.
3. **Order from corrected consumption, not habit.** Adjust dispensing for days out of stock and plan for the rainy-season rise in antimalarials and test kits.
4. **Keep a pharmacist in the loop.** Pronta recommends and explains; people approve every move.

**Limitations.** Results come from a simulation calibrated to published patterns, not from real Lagos LMIS data. Prices are illustrative. Courier logistics, cold-chain handling for oxytocin and insulin, and approval rules for inter-facility transfers need confirming with the state before a pilot."""),
]


def run_cells(cells):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ns = {"__name__": "__main__"}
    nb_cells = []
    count = 0
    for kind, src in cells:
        if kind == "md":
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": src.splitlines(True)})
            continue
        count += 1
        outputs = []
        buf = io.StringIO()
        tree = ast.parse(src)
        last = None
        if tree.body and isinstance(tree.body[-1], ast.Expr):
            last = ast.Expression(tree.body.pop().value)
        with contextlib.redirect_stdout(buf):
            exec(compile(tree, "<cell>", "exec"), ns)
            result = eval(compile(last, "<cell>", "eval"), ns) if last is not None else None
        text = buf.getvalue()
        if text:
            outputs.append({"output_type": "stream", "name": "stdout", "text": text.splitlines(True)})
        for num in plt.get_fignums():
            fig = plt.figure(num); b = io.BytesIO(); fig.savefig(b, format="png", bbox_inches="tight"); plt.close(fig)
            outputs.append({"output_type": "display_data", "metadata": {},
                            "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
        if result is not None:
            data = {"text/plain": repr(result).splitlines(True)}
            if hasattr(result, "_repr_html_") and result._repr_html_():
                data["text/html"] = result._repr_html_().splitlines(True)
            outputs.append({"output_type": "execute_result", "execution_count": count, "metadata": {}, "data": data})
        nb_cells.append({"cell_type": "code", "execution_count": count, "metadata": {}, "outputs": outputs,
                         "source": src.splitlines(True)})
    return nb_cells


if __name__ == "__main__":
    os.chdir(NB_DIR)
    cells = run_cells(CELLS)
    nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                       "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    with open(os.path.join(NB_DIR, "pronta_analysis.ipynb"), "w") as fh:
        json.dump(nb, fh, indent=1)
    print("notebook written with", sum(1 for c in cells if c["cell_type"] == "code"), "code cells")
