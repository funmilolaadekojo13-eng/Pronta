"""Health Track case data: an evidence review for the board (capacity, supplies, waste).

Reads the 10Alytics Global Hackathon 2026 Health Track dataset (synthetic) from data/case/
(country.csv, date.csv, health_system.csv, fact_health_performance.csv, workforce.csv; download
them from the Health Track folder) and writes:
  data/processed/case_findings.json   every headline number, with its method
  docs/case_report_assets/*.png        the charts (each carries the synthetic-data footer)
  app/report.html                      the report, served at /report on the live site
  docs/Pronta_case_data_report.pdf     the same report as a PDF

Method, in one line: a country's value is the population-weighted mean of its regions
(weights: health_system.population_thousands); a group's value (EU, high income, WHO region,
"all 32 countries") is the plain mean of its countries, so every country counts once.
Usage: python scripts/case_analysis.py
"""
import base64
import json
import os

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASE = os.path.join(ROOT, "data", "case")
ASSETS = os.path.join(ROOT, "docs", "case_report_assets")
os.makedirs(ASSETS, exist_ok=True)

# ------------------------------------------------------------------ style
FONT_DIR = "/usr/share/fonts/truetype/google-fonts/ofl/dmsans"
if os.path.isdir(FONT_DIR):
    for f in os.listdir(FONT_DIR):
        if f.endswith(".ttf"):
            font_manager.fontManager.addfont(os.path.join(FONT_DIR, f))
    plt.rcParams["font.family"] = "DM Sans"
NAVY, TEAL, VIOLET, GREY, LIGHT = "#0F2B3D", "#00A383", "#6A4CE2", "#9DB0BA", "#E6F1F1"
INK2 = "#55707D"
FOOTER = "Synthetic data: 10Alytics Global Hackathon 2026, Health Track. Not real-world evidence."
PHASE_COL = {"Pre-Pandemic": "#FFFFFF", "Acute Pandemic": "#F1EEFC", "Recovery": "#EAF6F3", "Post-Pandemic": "#FFFFFF"}
plt.rcParams["text.parse_math"] = False     # "$80 vs $4,146" is money, not maths
plt.rcParams.update({"axes.edgecolor": "#CBD7DD", "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "axes.titlecolor": NAVY, "font.size": 10.5})


def style(ax, grid="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    if grid:
        ax.grid(axis=grid, color="#EDF2F4", lw=1)
        ax.set_axisbelow(True)


def save(fig, name):
    fig.text(0.01, -0.34 / fig.get_figheight(), FOOTER, fontsize=8, color=INK2, ha="left", va="top")
    path = os.path.join(ASSETS, name + ".png")
    fig.savefig(path, dpi=180, facecolor="white", bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return name + ".png"


# ------------------------------------------------------------------ data
def rd(name):
    return pd.read_csv(os.path.join(CASE, name + ".csv"), encoding="utf-8-sig")


C, D, H, W, F = rd("country"), rd("date"), rd("health_system"), rd("workforce"), rd("fact_health_performance")
F = F.merge(H[["system_id", "population_thousands"]], on="system_id")
W = W.merge(H[["system_id", "population_thousands"]], on="system_id")
PERF = [c for c in F.select_dtypes("number").columns if c not in ("perf_id", "system_id", "country_id", "date_id", "population_thousands")]
WF = ["doctors_per_1000", "nurses_per_1000", "vacancy_rate_pct", "burnout_index", "international_recruit_pct"]


def wmean(df, keys, cols):
    g = df.assign(**{c: df[c] * df.population_thousands for c in cols}).groupby(keys)
    return g[cols].sum().div(g["population_thousands"].sum(), axis=0).reset_index()


CQ = wmean(F, ["country_id", "date_id"], PERF).merge(D, on="date_id").merge(C, on="country_id")      # country x quarter
CY = CQ.groupby(["country_id", "year"])[PERF].mean().reset_index().merge(C, on="country_id")          # country x year
CW = wmean(W, ["country_id", "survey_year"], WF).merge(C, on="country_id")                            # country x survey year
EU = C[C.is_eu_member].country_name.tolist()
HI_X_UK = C[(C.income_group == "High income") & (C.country_name != "United Kingdom")].country_name.tolist()
QORDER = D.sort_values("date_id").year_quarter.tolist()
PHASES = D.sort_values("date_id")[["year_quarter", "pandemic_phase"]].values.tolist()
R = {}   # every headline number


def phase_bands(ax):
    """Shade the acute and recovery quarters on a quarterly x-axis (0..27)."""
    for i, (_, ph) in enumerate(PHASES):
        if ph in ("Acute Pandemic", "Recovery"):
            ax.axvspan(i - .5, i + .5, color=PHASE_COL[ph], lw=0, zorder=0)
    ax.set_xticks(range(0, 28, 4)); ax.set_xticklabels([QORDER[i] for i in range(0, 28, 4)])
    ax.set_xlim(-.5, 27.5)


def qseries(col, frame=CQ):
    return frame.groupby("year_quarter")[col].mean().reindex(QORDER)


charts = {}

# ------------------------------------------------------------------ 1 capacity: the pandemic shock
icu = CQ.groupby(["country_name", "pandemic_phase"]).icu_occupancy_pct.mean().unstack()
icu_ch = (icu["Acute Pandemic"] - icu["Pre-Pandemic"]).sort_values()
R["icu"] = dict(pre=icu["Pre-Pandemic"].mean(), acute=icu["Acute Pandemic"].mean(), post=icu["Post-Pandemic"].mean(),
                change_mean=icu_ch.mean(), change_min=(icu_ch.idxmin(), icu_ch.min()), change_max=(icu_ch.idxmax(), icu_ch.max()),
                nigeria=icu_ch["Nigeria"])
fig, ax = plt.subplots(figsize=(8.6, 8.2))
cols = [VIOLET if n == "Nigeria" else TEAL for n in icu_ch.index]
ax.barh(range(len(icu_ch)), icu_ch.values, color=cols, height=.62)
ax.set_yticks(range(len(icu_ch))); ax.set_yticklabels(icu_ch.index, fontsize=9.5)
ax.axvline(icu_ch.mean(), color=NAVY, lw=1.2, ls=(0, (4, 3)))
ax.text(icu_ch.mean() + .3, -1.4, f"average +{icu_ch.mean():.1f} points", color=NAVY, fontsize=9.5)
ax.set_ylim(-2, len(icu_ch) - .4)
for i, v in enumerate(icu_ch.values):
    ax.text(v + .25, i, f"+{v:.1f}", va="center", fontsize=8.5, color=INK2, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
ax.set_xlabel("ICU occupancy, acute pandemic minus pre-pandemic (percentage points)")
ax.set_title(f"ICU occupancy rose in every country; most in {icu_ch.index[-1]} and {icu_ch.index[-2]}", loc="left")
style(ax, "x")
charts["icu"] = save(fig, "01_icu_change")

ed = qseries("ed_4hr_pct"); ed_pre = CQ[CQ.pandemic_phase == "Pre-Pandemic"].ed_4hr_pct.mean()
R["ed"] = dict(pre=ed_pre, low_q=ed.idxmin(), low=ed.min(), last_q=QORDER[-1], last=ed.iloc[-1])
resp = qseries("respiratory_illness_pct"); resp_pre = CQ[CQ.pandemic_phase == "Pre-Pandemic"].respiratory_illness_pct.mean()
after_peak = resp.loc[resp.idxmax():]
back = next(q for q, v in after_peak.items() if v <= resp_pre)
R["resp"] = dict(pre=resp_pre, peak_q=resp.idxmax(), peak=resp.max(), back_q=back, back=resp[back],
                 by_phase=CQ.groupby("pandemic_phase").respiratory_illness_pct.mean().to_dict())
icu_q = qseries("icu_occupancy_pct")
fig, axs = plt.subplots(1, 3, figsize=(13.2, 3.9))
for ax, s, ttl, unit, pre in [(axs[0], ed, "Emergency patients seen within 4 hours", "%", ed_pre),
                              (axs[1], icu_q, "ICU occupancy", "%", R["icu"]["pre"]),
                              (axs[2], resp, "Respiratory illness consultations", "% of population", resp_pre)]:
    phase_bands(ax); style(ax)
    ax.plot(range(28), s.values, color=TEAL, lw=2.2)
    ax.axhline(pre, color=GREY, lw=1, ls=(0, (4, 3)))
    ax.set_title(ttl, loc="left", fontsize=11.5); ax.set_ylabel(unit)
    ax.tick_params(axis="x", labelsize=8.5)
i = QORDER.index(R["ed"]["low_q"]); axs[0].annotate(f"low {R['ed']['low']:.1f}%\n{R['ed']['low_q']}", (i, R["ed"]["low"]), (i - 9, R["ed"]["low"] + 2), fontsize=9, color=NAVY, arrowprops=dict(arrowstyle="-", color=NAVY, lw=.8))
axs[0].text(27, ed.iloc[-1] + 1, f"{ed.iloc[-1]:.1f}%", ha="right", fontsize=9, color=NAVY)
axs[0].text(0, ed_pre + .8, f"pre-pandemic {ed_pre:.1f}%", fontsize=8.5, color=INK2)
i = QORDER.index(R["resp"]["peak_q"]); axs[2].annotate(f"peak {R['resp']['peak']:.1f}%\n{R['resp']['peak_q']}", (i, R["resp"]["peak"]), (i + 3, R["resp"]["peak"] - .2), fontsize=9, color=NAVY, arrowprops=dict(arrowstyle="-", color=NAVY, lw=.8))
i = QORDER.index(back); axs[2].annotate(f"back to normal\n{back}", (i, resp[back]), (i + 1, resp[back] + .9), fontsize=9, color=NAVY, arrowprops=dict(arrowstyle="-", color=NAVY, lw=.8))
fig.suptitle("The ICU and respiratory illness returned to normal. The emergency department did not.", x=.01, ha="left", fontsize=13, fontweight="bold", color=NAVY)
fig.text(.01, .9, "Mean of 32 countries by quarter. Shaded: acute pandemic (violet) and recovery (green). Dashed: pre-pandemic average.", fontsize=9, color=INK2)
fig.tight_layout(rect=(0, .03, 1, .9))
charts["acute"] = save(fig, "02_acute_care")

# ------------------------------------------------------------------ 2 capacity: the elective backlog
ev = CY.pivot(index="country_name", columns="year", values="elective_wait_weeks")
e_ch = (ev[2021] - ev[2019]); med = e_ch.median()
similar = e_ch[(e_ch - med).abs() <= 3]
R["elective"] = dict(y2019=ev[2019].mean(), y2021=ev[2021].mean(), change_mean=e_ch.mean(), change_median=med,
                     rel_mean=(ev[2021] / ev[2019] - 1).mean(), n_similar=len(similar), similar_lo=similar.min(), similar_hi=similar.max(),
                     min=(e_ch.idxmin(), e_ch.min()), max=(e_ch.idxmax(), e_ch.max()), rising=int((e_ch > 0).sum()))
order = e_ch.sort_values().index
fig, ax = plt.subplots(figsize=(8.6, 8.4))
for i, n in enumerate(order):
    ax.plot([ev.loc[n, 2019], ev.loc[n, 2021]], [i, i], color="#CBD7DD", lw=2, zorder=1)
ax.scatter(ev.loc[order, 2019], range(len(order)), s=38, color=GREY, zorder=2, label="2019")
ax.scatter(ev.loc[order, 2021], range(len(order)), s=42, color=TEAL, zorder=3, label="2021")
for i, n in enumerate(order):
    ax.text(ev.loc[n, 2021] + .5, i, f"+{e_ch[n]:.1f}", va="center", fontsize=8.5, color=INK2)
ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=9.5)
ax.set_xlabel("Median wait for planned hospital treatment (weeks, yearly mean)")
ax.legend(frameon=False, loc="lower right")
ax.set_title(f"Elective waits rose in all {R['elective']['rising']} countries, 2019 to 2021", loc="left")
style(ax, "x")
charts["elective"] = save(fig, "03_elective_2019_2021")

NORD = ["Sweden", "Norway", "Denmark", "Finland", "Germany"]
eq = CQ[CQ.country_name.isin(NORD) & (CQ.year >= 2021)].pivot(index="year_quarter", columns="country_name", values="elective_wait_weeks")
back_q = {}
for n in NORD:
    lvl = ev.loc[n, 2019]
    back_q[n] = next((q for q, v in eq[n].items() if v <= lvl * 1.10), None)
R["nordic"] = dict(base2019={n: ev.loc[n, 2019] for n in NORD}, q2024=eq.loc["2024 Q4"].to_dict(), back_within10=back_q)
fig, axs = plt.subplots(1, 5, figsize=(13.2, 3.2), sharey=True)
for ax, n in zip(axs, NORD):
    ax.plot(range(len(eq)), eq[n].values, color=TEAL, lw=2.2)
    ax.axhline(ev.loc[n, 2019], color=GREY, lw=1, ls=(0, (4, 3)))
    ax.set_title(n, loc="left", fontsize=11.5); style(ax)
    ax.set_xticks([0, 4, 8, 12]); ax.set_xticklabels(["2021", "2022", "2023", "2024"], fontsize=8.5)
    ax.text(len(eq) - 1, eq[n].iloc[-1] + 1.2, f"{eq[n].iloc[-1]:.1f}", ha="right", fontsize=9, color=NAVY)
axs[0].set_ylabel("weeks")
fig.suptitle("Nordic countries and Germany were back near their 2019 waits by late 2022", x=.01, ha="left", fontsize=13, fontweight="bold", color=NAVY)
fig.text(.01, .86, "Elective wait by quarter, 2021 to 2024. Dashed: the country's 2019 average.", fontsize=9, color=INK2)
fig.tight_layout(rect=(0, .04, 1, .86))
charts["nordic"] = save(fig, "04_nordic_germany")

uk_eu = pd.DataFrame({"UK": ev.loc["United Kingdom"], "EU": ev.loc[EU].mean()})
R["uk_elective"] = dict(uk=uk_eu.UK.to_dict(), eu=uk_eu.EU.to_dict(), uk_vs_2019_2024=uk_eu.UK[2024] / uk_eu.UK[2019])
sp = CY.pivot(index="country_name", columns="year", values="health_spend_per_capita_usd")
uk_sp = pd.DataFrame({"UK": sp.loc["United Kingdom"], "EU": sp.loc[EU].mean()})
per_uk = CQ[CQ.country_name == "United Kingdom"].health_spend_per_capita_usd.mean()
per_eu = CQ[CQ.country_name.isin(EU)].groupby("country_name").health_spend_per_capita_usd.mean().mean()
R["spend"] = dict(uk=uk_sp.UK.to_dict(), eu=uk_sp.EU.to_dict(), ratio=(uk_sp.UK / uk_sp.EU).to_dict(), period_uk=per_uk, period_eu=per_eu)
fig, axs = plt.subplots(1, 2, figsize=(13.2, 3.9))
yrs = list(range(2018, 2025))
for ax, dfp, ttl, unit, fmt in [(axs[0], uk_eu, "Elective wait: UK and the EU average", "weeks", "{:.1f}"),
                               (axs[1], uk_sp, "Health spending per person: UK and the EU average", "US$ a year", "${:,.0f}")]:
    ax.plot(yrs, dfp.UK.values, color=TEAL, lw=2.4, marker="o", ms=5)
    ax.plot(yrs, dfp.EU.values, color=VIOLET, lw=2.4, marker="o", ms=5)
    ax.text(2024.15, dfp.UK[2024], "UK " + fmt.format(dfp.UK[2024]), va="center", fontsize=9.5, color=NAVY)
    ax.text(2024.15, dfp.EU[2024], "EU " + fmt.format(dfp.EU[2024]), va="center", fontsize=9.5, color=NAVY)
    ax.set_xlim(2017.7, 2025.4); ax.set_xticks(yrs); ax.set_title(ttl, loc="left", fontsize=11.5); ax.set_ylabel(unit); style(ax)
axs[1].set_ylim(0, None)
fig.suptitle("The UK's backlog kept growing after the EU's cleared, on about 14% less spending per person", x=.01, ha="left", fontsize=13, fontweight="bold", color=NAVY)
fig.text(.01, .88, "Yearly means. EU = mean of the 10 EU member countries in the dataset, each counted once.", fontsize=9, color=INK2)
fig.tight_layout(rect=(0, .04, 1, .88))
charts["uk"] = save(fig, "05_uk_eu")

# ------------------------------------------------------------------ 3 capacity: beds, stays, readmissions
beds = CY.groupby(["income_group", "year"]).beds_per_1000.mean().unstack()
beds_ch = (beds[2024] / beds[2018] - 1).reindex(["High income", "Upper middle income", "Lower middle income", "Low income"])
yr = CY.groupby("year")[["beds_per_1000", "avg_length_of_stay_days", "readmission_30d_pct"]].mean()
R["beds"] = dict(y2018=yr.beds_per_1000[2018], y2024=yr.beds_per_1000[2024], by_income=beds_ch.to_dict(),
                 by_income_2024=beds[2024].to_dict(), falling_every_year=bool((yr.beds_per_1000.diff().dropna() < 0).all()))
R["flat"] = dict(alos_min=yr.avg_length_of_stay_days.min(), alos_max=yr.avg_length_of_stay_days.max(),
                 readm_min=yr.readmission_30d_pct.min(), readm_max=yr.readmission_30d_pct.max(),
                 readm_phase=CQ.groupby("pandemic_phase").readmission_30d_pct.mean().to_dict(),
                 alos_phase=CQ.groupby("pandemic_phase").avg_length_of_stay_days.mean().to_dict())
fig, axs = plt.subplots(1, 3, figsize=(13.2, 3.9))
ax = axs[0]
ax.bar(range(4), beds_ch.values * 100, color=TEAL, width=.6)
ax.set_xticks(range(4)); ax.set_xticklabels(["High", "Upper\nmiddle", "Lower\nmiddle", "Low"])
for i, v in enumerate(beds_ch.values * 100):
    ax.text(i, v + .3, f"{v:.1f}%", ha="center", va="bottom", fontsize=10, color="white", fontweight="bold")
ax.axhline(0, color="#CBD7DD", lw=1)
ax.set_title("Hospital beds per 1,000: change 2018 to 2024", loc="left", fontsize=11.5); ax.set_ylabel("% change, by income group"); style(ax)
for ax, col, ttl, unit in [(axs[1], "avg_length_of_stay_days", "Average length of stay", "days"),
                           (axs[2], "readmission_30d_pct", "Emergency readmission within 30 days", "% of discharges")]:
    ax.plot(yrs, yr[col].values, color=TEAL, lw=2.4, marker="o", ms=5)
    lo, hi = yr[col].min(), yr[col].max()
    ax.set_ylim(0, hi * 1.25); style(ax)
    ax.set_title(ttl, loc="left", fontsize=11.5); ax.set_ylabel(unit)
    ax.text(2018, hi * 1.08, f"{lo:.2f} to {hi:.2f} across 2018 to 2024", fontsize=9.5, color=NAVY)
fig.suptitle("Beds are shrinking in every income group while stays and readmissions never moved", x=.01, ha="left", fontsize=13, fontweight="bold", color=NAVY)
fig.text(.01, .88, "Mean of countries. Beds: change in the group mean. Stays and readmissions: yearly mean of 32 countries.", fontsize=9, color=INK2)
fig.tight_layout(rect=(0, .04, 1, .88))
charts["beds"] = save(fig, "06_beds_stays_readmissions")

# ------------------------------------------------------------------ 4 supply: the workforce
bo = CW.groupby("survey_year").burnout_index.mean()
r_all = np.corrcoef(W.vacancy_rate_pct, W.burnout_index)[0, 1]
Wd = W.copy()
for c in ("vacancy_rate_pct", "burnout_index"):
    Wd[c] = Wd[c] - Wd.groupby("country_id")[c].transform("mean")
r_within = np.corrcoef(Wd.vacancy_rate_pct, Wd.burnout_index)[0, 1]
slope = np.polyfit(W.burnout_index, W.vacancy_rate_pct, 1)
vac = CW.pivot(index="country_name", columns="survey_year", values="vacancy_rate_pct")
bb = CW.pivot(index="country_name", columns="survey_year", values="burnout_index")
uk_vac = pd.DataFrame({"UK": vac.loc["United Kingdom"], "EU": vac.loc[EU].mean()})
hi_drop = (bb.loc[HI_X_UK, 2024] - bb.loc[HI_X_UK, 2022])
R["workforce"] = dict(burnout=bo.to_dict(), peak_year=int(bo.idxmax()), peak=bo.max(), r=r_all, r_within=r_within, n=len(W),
                      slope_per10=slope[0] * 10, uk_vac=uk_vac.UK.to_dict(), eu_vac=uk_vac.EU.to_dict(),
                      uk_vac_ratio=(uk_vac.UK / uk_vac.EU).to_dict(),
                      uk_burn_drop=bb.loc["United Kingdom", 2024] - bb.loc["United Kingdom", 2022], hi_burn_drop=hi_drop.mean(),
                      uk_smallest_drop=bool((bb.loc["United Kingdom", 2024] - bb.loc["United Kingdom", 2022]) > hi_drop.max()))
fig, axs = plt.subplots(1, 3, figsize=(13.2, 4.0))
ax = axs[0]
ax.plot(bo.index, bo.values, color=TEAL, lw=2.4, marker="o", ms=5)
ax.annotate(f"peak {bo.max():.1f} in {bo.idxmax()}", (bo.idxmax(), bo.max()), (bo.idxmax() - 3.6, bo.max() + .4), fontsize=9.5, color=NAVY)
ax.set_title("Staff burnout index (0 to 100)", loc="left", fontsize=11.5); ax.set_ylim(50, 76); style(ax)
ax = axs[1]
other = W[W.country_id != 1]; ukw = W[W.country_id == 1]
ax.scatter(other.burnout_index, other.vacancy_rate_pct, s=9, color=GREY, alpha=.55, lw=0, label="all other regions")
ax.scatter(ukw.burnout_index, ukw.vacancy_rate_pct, s=16, color=VIOLET, alpha=.9, lw=0, label="UK regions")
xx = np.linspace(W.burnout_index.min(), W.burnout_index.max(), 50)
ax.plot(xx, np.polyval(slope, xx), color=NAVY, lw=1.4)
ax.text(.03, .95, f"r = {r_all:.2f} ({len(W):,} region-years)\nr = {r_within:.2f} within countries", transform=ax.transAxes, va="top", fontsize=9.5, color=NAVY)
ax.set_xlabel("burnout index"); ax.set_ylabel("vacancy rate (%)"); ax.legend(frameon=False, loc="lower right", fontsize=8.5)
ax.set_title("Vacancies rise with burnout", loc="left", fontsize=11.5); style(ax, "both")
ax = axs[2]
ax.plot(yrs, uk_vac.UK.values, color=TEAL, lw=2.4, marker="o", ms=5)
ax.plot(yrs, uk_vac.EU.values, color=VIOLET, lw=2.4, marker="o", ms=5)
ax.text(2024.15, uk_vac.UK[2024], f"UK {uk_vac.UK[2024]:.1f}%", va="center", fontsize=9.5, color=NAVY)
ax.text(2024.15, uk_vac.EU[2024], f"EU {uk_vac.EU[2024]:.1f}%", va="center", fontsize=9.5, color=NAVY)
ax.set_xlim(2017.7, 2025.5); ax.set_xticks(yrs); ax.set_ylim(0, None)
ax.set_title("Vacancy rate: UK and the EU average", loc="left", fontsize=11.5); style(ax)
fig.suptitle(f"Burnout peaked in {bo.idxmax()}, and vacancies track it", x=.01, ha="left", fontsize=13, fontweight="bold", color=NAVY)
fig.text(.01, .88, "Annual staff survey (Q4). Left and right: mean of countries. Middle: every region and survey year.", fontsize=9, color=INK2)
fig.tight_layout(rect=(0, .04, 1, .88))
charts["workforce"] = save(fig, "07_workforce")

# ------------------------------------------------------------------ 5 procurement: does spending buy flow?
y24 = CY[CY.year == 2024].set_index("country_name")
hi24 = y24[y24.income_group == "High income"]
R["spend_flow"] = dict(r_ed_all=np.corrcoef(y24.health_spend_per_capita_usd, y24.ed_4hr_pct)[0, 1],
                       r_ed_hi=np.corrcoef(hi24.health_spend_per_capita_usd, hi24.ed_4hr_pct)[0, 1],
                       r_el_hi=np.corrcoef(hi24.health_spend_per_capita_usd, hi24.elective_wait_weeks)[0, 1],
                       ed_hi_min=(hi24.ed_4hr_pct.idxmin(), hi24.ed_4hr_pct.min()), ed_hi_max=(hi24.ed_4hr_pct.idxmax(), hi24.ed_4hr_pct.max()))
fig, ax = plt.subplots(figsize=(8.6, 4.6))
ax.scatter(hi24.health_spend_per_capita_usd, hi24.ed_4hr_pct, s=46, color=TEAL, zorder=3)
for n, row in hi24.iterrows():
    left = n in ("Austria", "Netherlands")
    ax.text(row.health_spend_per_capita_usd + (-90 if left else 90), row.ed_4hr_pct, n, fontsize=8, color=INK2, va="center", ha="right" if left else "left")
ax.set_xlabel("health spending per person, 2024 (US$)"); ax.set_ylabel("seen within 4 hours, 2024 (%)")
ax.text(.02, .05, f"19 high-income countries: r = {R['spend_flow']['r_ed_hi']:.2f}", transform=ax.transAxes, fontsize=10, color=NAVY)
ax.set_title("Among high-income countries, spending does not predict emergency flow", loc="left"); style(ax, "both")
charts["spend_flow"] = save(fig, "08_spend_vs_ed")

# ------------------------------------------------------------------ 6 Nigeria: supply of beds, staff, money
cw24 = CW[CW.survey_year == 2024].set_index("country_name")
ng = {"Hospital beds": (y24.loc["Nigeria", "beds_per_1000"], y24.beds_per_1000.mean(), "per 1,000"),
      "Doctors": (cw24.loc["Nigeria", "doctors_per_1000"], cw24.doctors_per_1000.mean(), "per 1,000"),
      "Nurses and midwives": (cw24.loc["Nigeria", "nurses_per_1000"], cw24.nurses_per_1000.mean(), "per 1,000"),
      "Health spending": (y24.loc["Nigeria", "health_spend_per_capita_usd"], y24.health_spend_per_capita_usd.mean(), "US$ per person")}
R["nigeria"] = {k: dict(nigeria=v[0], avg32=v[1], share=v[0] / v[1]) for k, v in ng.items()}
fig, ax = plt.subplots(figsize=(8.6, 3.4))
labels = list(ng)
shares = [ng[k][0] / ng[k][1] * 100 for k in labels]
ax.barh(range(4), [100] * 4, color="#EDF2F4", height=.55)
ax.barh(range(4), shares, color=TEAL, height=.55)
for i, k in enumerate(labels):
    nv, av, u = ng[k]
    fmt = (lambda x: f"${x:,.0f}") if k == "Health spending" else (lambda x: f"{x:.2f}")
    unit = "per person" if k == "Health spending" else u
    ax.text(shares[i] + 1.5, i, f"{shares[i]:.0f}% of the average  ({fmt(nv)} vs {fmt(av)} {unit})", va="center", fontsize=9.5, color=NAVY)
ax.set_yticks(range(4)); ax.set_yticklabels(labels); ax.invert_yaxis(); ax.set_xlim(0, 100)
ax.set_xlabel("Nigeria as a share of the 32-country average, 2024")
ax.set_title("Nigeria runs on a fraction of the beds, staff and money", loc="left"); style(ax, None)
charts["nigeria"] = save(fig, "09_nigeria")

# ------------------------------------------------------------------ 7 long-running disease trends
fig, axs = plt.subplots(1, 3, figsize=(13.2, 4.6))
short = {"African Region": "Africa", "Eastern Mediterranean Region": "E. Mediterranean", "European Region": "Europe",
         "Region of the Americas": "Americas", "South-East Asia Region": "SE Asia", "Western Pacific Region": "W. Pacific"}
R["disease"] = {}
for ax, col, ttl in [(axs[0], "cardiovascular_prevalence_pct", "Recorded cardiovascular disease (%)"),
                     (axs[1], "diabetes_prevalence_pct", "Diabetes, adults 20 to 79 (%)")]:
    t = CY.groupby(["who_region", "year"])[col].mean().unstack()
    R["disease"][col] = {r_: dict(y2018=t.loc[r_, 2018], y2024=t.loc[r_, 2024]) for r_ in t.index}
    for r_ in t.index:
        ax.plot(yrs, t.loc[r_].values, color=TEAL, lw=1.8)
        ax.text(2024.15, t.loc[r_, 2024], f"{short[r_]} {t.loc[r_, 2024]:.1f}", va="center", fontsize=8.5, color=NAVY)
    ax.set_xlim(2017.7, 2026.6); ax.set_xticks([2018, 2020, 2022, 2024]); ax.set_title(ttl, loc="left", fontsize=11.5); style(ax)
ci = CY.groupby(["income_group", "year"]).cancer_incidence_per_100k.mean().unstack()
idx = ci.div(ci[2018], axis=0) * 100
R["disease"]["cancer"] = {g: dict(y2018=ci.loc[g, 2018], y2024=ci.loc[g, 2024], change=ci.loc[g, 2024] / ci.loc[g, 2018] - 1) for g in ci.index}
ax = axs[2]
for g, c in (("High income", TEAL), ("Low income", VIOLET)):
    ax.plot(yrs, idx.loc[g].values, color=c, lw=2.4, marker="o", ms=4.5)
    ax.text(2024.15, idx.loc[g, 2024], f"{g.split()[0]}: {ci.loc[g, 2018]:.0f} to {ci.loc[g, 2024]:.0f}\nper 100,000", va="center", fontsize=8.5, color=NAVY)
ax.axhline(100, color=GREY, lw=1, ls=(0, (4, 3)))
ax.set_xlim(2017.7, 2026.9); ax.set_xticks([2018, 2020, 2022, 2024]); ax.set_title("Recorded cancer incidence (2018 = 100)", loc="left", fontsize=11.5); style(ax)
fig.suptitle("Chronic disease rises in every region; recorded cancer rises in rich countries and falls in poor ones", x=.01, ha="left", fontsize=13, fontweight="bold", color=NAVY)
fig.text(.01, .88, "Mean of countries in each WHO region or World Bank income group. Crude rates except diabetes (age-adjusted).", fontsize=9, color=INK2)
fig.tight_layout(rect=(0, .04, 1, .88))
charts["disease"] = save(fig, "10_disease_trends")

# ------------------------------------------------------------------ findings file
def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return round(float(o), 4)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


json.dump(clean(R), open(os.path.join(ROOT, "data", "processed", "case_findings.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(clean({k: R[k] for k in ("icu", "ed", "resp", "elective", "beds", "workforce", "spend_flow")}), indent=1)[:3500])


# ------------------------------------------------------------------ robustness: plain mean of regions instead of population-weighted
CQs = F.groupby(["country_id", "date_id"])[PERF].mean().reset_index().merge(D, on="date_id").merge(C, on="country_id")
CYs = CQs.groupby(["country_id", "year"])[PERF].mean().reset_index().merge(C, on="country_id")
alt_ed = CQs.groupby("year_quarter").ed_4hr_pct.mean()
alt_icu = CQs.groupby(["country_name", "pandemic_phase"]).icu_occupancy_pct.mean().unstack()
alt_ev = CYs.pivot(index="country_name", columns="year", values="elective_wait_weeks")
ROB = {"ED low (points)": abs(alt_ed.min() - R["ed"]["low"]),
       "ICU rise (points)": abs((alt_icu["Acute Pandemic"] - alt_icu["Pre-Pandemic"]).mean() - R["icu"]["change_mean"]),
       "Elective 2021 mean (weeks)": abs(alt_ev[2021].mean() - R["elective"]["y2021"]),
       "UK elective 2024 (weeks)": abs(alt_ev.loc["United Kingdom", 2024] - R["uk_elective"]["uk"][2024])}
R["robustness_plain_mean"] = ROB
json.dump(clean(R), open(os.path.join(ROOT, "data", "processed", "case_findings.json"), "w"), indent=1, ensure_ascii=False)
