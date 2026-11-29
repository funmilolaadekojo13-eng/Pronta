"""Write the Health Track case-data report from scripts/case_analysis.py's outputs.

Inputs:  data/processed/case_findings.json, docs/case_report_assets/*.png, data/processed/summary.json (Pronta's
         own simulation, quoted once and labelled as such), docs/team.json
Outputs: app/report.html (served at /report on the live site) and docs/Pronta_case_data_report.pdf
Usage:   python scripts/case_analysis.py && python scripts/case_report.py
"""
import base64
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "docs", "case_report_assets")
R = json.load(open(os.path.join(ROOT, "data", "processed", "case_findings.json")))
S = json.load(open(os.path.join(ROOT, "data", "processed", "summary.json")))
TEAM = json.load(open(os.path.join(ROOT, "docs", "team.json")))
P0, P1 = S["scenarios"]["Current practice"], S["scenarios"]["Pronta"]

ed, icu, resp, el, nd, uk, sp = R["ed"], R["icu"], R["resp"], R["elective"], R["nordic"], R["uk_elective"], R["spend"]
beds, flat, wf, sf, ng, dz = R["beds"], R["flat"], R["workforce"], R["spend_flow"], R["nigeria"], R["disease"]
rob = R["robustness_plain_mean"]
ratios = list(sp["ratio"].values())
gap_lo, gap_hi = round((1 - max(ratios)) * 100), round((1 - min(ratios)) * 100)
period_gap = round((1 - sp["period_uk"] / sp["period_eu"]) * 100)
vac_r = list(wf["uk_vac_ratio"].values())
nordic_last = max(nd["back_within10"].values())
beds_lo = min(-v for v in beds["by_income"].values()) * 100
beds_hi = max(-v for v in beds["by_income"].values()) * 100
cancer = dz["cancer"]
cvd = dz["cardiovascular_prevalence_pct"]; dia = dz["diabetes_prevalence_pct"]
cvd_rise = [v["y2024"] - v["y2018"] for v in cvd.values()]
dia_rise = [v["y2024"] - v["y2018"] for v in dia.values()]


def img(name, alt, width=100):
    b = base64.b64encode(open(os.path.join(A, name), "rb").read()).decode()
    return f'<figure><img src="data:image/png;base64,{b}" alt="{alt}" style="width:{width}%;margin:0 auto"></figure>'


def f1(x):
    return f"{x:.1f}"


FIND = [
    ("The emergency department is the one part of acute care that has not recovered.",
     f"Patients seen within 4 hours fell from {f1(ed['pre'])}% before the pandemic to a low of {f1(ed['low'])}% in {ed['low_q']}, "
     f"and were still at {f1(ed['last'])}% in {ed['last_q']}: {f1(ed['pre'] - ed['last'])} points short. ICU occupancy "
     f"({f1(icu['pre'])}% before, {f1(icu['acute'])}% in the acute phase, {f1(icu['post'])}% after) and respiratory illness "
     f"(back to its pre-pandemic level by {resp['back_q']}) both returned to normal."),
    ("The elective backlog nearly doubled, and the UK has not cleared it.",
     f"Median waits rose from {f1(el['y2019'])} to {f1(el['y2021'])} weeks between 2019 and 2021, in all 32 countries; "
     f"{el['n_similar']} of 32 rose by {f1(el['similar_lo'])} to {f1(el['similar_hi'])} weeks, within 3 weeks of the median rise of {f1(el['change_median'])}. "
     f"The Nordic countries and Germany were back within 10% of their 2019 waits by {nordic_last}. The UK was at {f1(uk['uk']['2024'])} weeks in 2024, "
     f"{uk['uk_vs_2019_2024']:.1f} times its 2019 level, while the EU average fell to {f1(uk['eu']['2024'])}."),
    ("Beds are shrinking while the things that use them stand still.",
     f"Beds per 1,000 fell every year, from {beds['y2018']:.2f} to {beds['y2024']:.2f}, and in every income group (falls of {beds_lo:.1f}% to {beds_hi:.1f}%). "
     f"Average length of stay ({flat['alos_min']:.2f} to {flat['alos_max']:.2f} days) and emergency readmissions within 30 days "
     f"({flat['readm_min']:.1f}% to {flat['readm_max']:.1f}%) did not move in any year: more than one discharge in eight comes back within a month."),
    ("Staff are the supply under most strain, and the UK is recovering slowest.",
     f"Burnout peaked at {f1(wf['peak'])} (out of 100) in {wf['peak_year']}. Vacancies rise with burnout: r = {wf['r']:.2f} across {wf['n']:,} region-years "
     f"and {wf['r_within']:.2f} within countries, about {wf['slope_per10']:.1f} vacancy points per 10 burnout points. UK vacancies ran at "
     f"{min(vac_r):.1f} to {max(vac_r):.1f} times the EU average every year, and UK burnout fell {abs(wf['uk_burn_drop']):.1f} points after 2022 "
     f"against {abs(wf['hi_burn_drop']):.1f} for the other high-income countries, the smallest fall of any of them."),
    ("Spending does not buy flow, and the data cannot see medicines at all.",
     f"Among the 19 high-income countries, 2024 health spending per person and emergency 4-hour performance are unrelated (r = {sf['r_ed_hi']:.2f}). "
     f"The UK spent {gap_lo} to {gap_hi}% less per person than the EU average in every year (${sp['period_uk']:,.0f} against ${sp['period_eu']:,.0f} across the period). "
     f"The dataset has no fields for medicine stock, expiry, procurement volumes, waste or emissions."),
]
HEADLINE = ("Release capacity before buying it, and start measuring supplies. Put the next pound or naira into emergency-department flow, "
            "the one-in-eight readmissions and staff retention, not more beds alone; and add facility-level stock, expiry and procurement "
            "data so the board can see supply availability and waste, which this dataset cannot.")

METHOD = [
    ("Country value (all measures)", "Population-weighted mean of the country's regions (weight: population_thousands).", "All", "Each quarter or survey year"),
    ("Group value (all 32, EU, income group, WHO region)", "Plain mean of the country values, so each country counts once.", "EU = 10 member countries; other high income = 18 excluding the UK", "As stated"),
    ("Emergency 4-hour: pre-pandemic, low, latest", "ed_4hr_pct, mean of 32 countries per quarter. Pre-pandemic = mean of 2018 Q1 to 2020 Q1; low = lowest quarter.", "All countries", "2018 Q1 to 2024 Q4"),
    ("ICU rise", "icu_occupancy_pct: country mean over acute quarters minus mean over pre-pandemic quarters; then mean of 32.", "All countries", "Pre 2018 Q1 to 2020 Q1; acute 2020 Q2 to 2021 Q3"),
    ("Respiratory illness back to normal", "First quarter after the peak at or below the pre-pandemic mean (respiratory_illness_pct).", "All countries", "2018 Q1 to 2024 Q4"),
    ("Elective waits 2019 vs 2021", "elective_wait_weeks: yearly mean of quarterly country values; change = 2021 minus 2019. Similar = within 3 weeks of the median change.", "All countries", "2019, 2021"),
    ("Nordic and German recovery", "First quarter at or below 110% of the country's own 2019 mean.", "Sweden, Norway, Denmark, Finland, Germany", "2021 Q1 to 2024 Q4"),
    ("UK against the EU", "Yearly means; EU = plain mean of the 10 EU members.", "UK; EU members", "2018 to 2024"),
    ("Spending gap", "health_spend_per_capita_usd (annualised): yearly ratio UK / EU; period average = mean of 28 quarters.", "UK; EU members", "2018 to 2024"),
    ("Beds change", "beds_per_1000: income-group mean in 2024 divided by 2018, minus 1.", "World Bank income groups", "2018, 2024"),
    ("Stays and readmissions", "avg_length_of_stay_days, readmission_30d_pct: yearly mean of 32 countries; range across years.", "All countries", "2018 to 2024"),
    ("Burnout peak; vacancy link", "burnout_index, vacancy_rate_pct (survey, Q4). r = Pearson over all region-years, unweighted; within-country r after subtracting each country's mean; slope from a straight-line fit of vacancy on burnout.", "All 212 regions", "2018 to 2024"),
    ("Burnout after 2022", "2024 minus 2022, country values.", "UK; 18 other high-income countries", "2022, 2024"),
    ("Spending and flow", "Pearson r between 2024 health_spend_per_capita_usd and ed_4hr_pct (country yearly means).", "19 high-income countries", "2024"),
    ("Nigeria share", "Nigeria's 2024 value divided by the mean of 32 countries.", "Nigeria; all countries", "2024"),
    ("Disease trends", "Yearly mean of countries in each WHO region or income group.", "WHO regions; high and low income", "2018 to 2024"),
]

INSIGHTS = [
    ("Fix the front door first.", "Emergency 4-hour performance is the only acute measure still below its pre-pandemic level. Review discharge, triage and staffing at the emergency department before adding beds.",
     "The data shows when performance fell and that it has not recovered, not why. Staffing, delayed discharges and case mix are all possible causes; none is measured here."),
    ("Learn from the fastest recoveries.", f"Sweden, Norway, Denmark, Finland and Germany were back near their 2019 elective waits by {nordic_last}; the UK was still at about twice its 2019 wait in 2024. Their approach is the first place to look.",
     "The dataset does not record what these countries did (funding, theatre capacity, use of private providers)."),
    ("Treat readmissions as capacity you already own.", f"About {flat['readm_max']:.0f}% of discharges return within 30 days in every year, while beds per 1,000 fall about 1% a year. Every readmission avoided frees a bed that would otherwise have to be bought.",
     "There are no admission counts in the data, so avoided readmissions cannot be converted exactly into beds or money."),
    ("Retain staff before recruiting more.", f"Vacancies are higher where burnout is higher (r = {wf['r']:.2f}). Target retention money at the regions where both are rising, starting with the UK, whose burnout is falling slowest.",
     "This is a correlation. Burnout may drive vacancies, vacancies may drive burnout, or both may follow workload."),
    ("Spend on flow, not just on more.", f"Higher spending per person does not come with better emergency flow among high-income countries (r = {sf['r_ed_hi']:.2f}). Tie new money to measured flow and waiting-time targets.",
     "One year (2024) and 19 countries; spending can matter for other outcomes."),
    ("Plan for more chronic disease.", f"Recorded cardiovascular disease rose in every WHO region ({min(cvd_rise):.1f} to {max(cvd_rise):.1f} points, 2018 to 2024) and diabetes rose everywhere ({min(dia_rise):.1f} to {max(dia_rise):.1f} points). Demand for long-term medicines will keep growing.",
     f"Recorded cancer rose {cancer['High income']['change']*100:.1f}% in high-income countries and fell {abs(cancer['Low income']['change'])*100:.1f}% in low-income ones. \"Recorded\" depends on diagnosis and registration, so a fall can mean fewer diagnoses, not less cancer. The data cannot separate the two."),
    ("Add the missing supply-chain layer.", "Capacity, supply availability and waste cannot be fully judged without facility-level stock, expiry, procurement and waste data. Collect it, starting with essential medicines.",
     f"This is what our prototype, Pronta, is built to measure. In our own separate simulation of 40 Lagos facilities (not the case data), it cut expired stock by {round((1 - P1['expired_value'] / P0['expired_value']) * 100)}% and pharmaceutical waste from {P0['expired_kg']:.0f} kg to {P1['expired_kg']:.0f} kg in six months."),
]

CSS = """
@font-face{font-family:"Caladea";src:url(fonts/Caladea-Regular.woff) format("woff");font-weight:400}
@font-face{font-family:"Caladea";src:url(fonts/Caladea-Bold.woff) format("woff");font-weight:700}
@font-face{font-family:"DM Sans";src:url(fonts/DMSans.woff) format("woff");font-weight:100 1000}
@page{size:A4;margin:16mm 15mm 18mm}
*{box-sizing:border-box}
body{margin:0;font-family:Caladea,Cambria,Georgia,serif;color:#0F2B3D;font-size:11.5pt;line-height:1.5;background:#fff}
.wrap{max-width:980px;margin:0 auto;padding:34px 30px 60px}
.k{font-family:"DM Sans",Arial,sans-serif;font-size:9pt;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:#1F6F78}
h1{font-size:28pt;line-height:1.1;margin:8px 0 6px}
h2{font-size:17pt;margin:30px 0 8px;padding-top:6px;border-top:2px solid #DCEFEC}
h3{font-size:12.5pt;margin:18px 0 4px}
p{margin:6px 0}
.meta{font-family:"DM Sans",Arial,sans-serif;font-size:9.5pt;color:#55707D}
.note{background:#F3F7F8;border-left:5px solid #1F6F78;padding:10px 14px;margin:14px 0;font-size:10.5pt}
.find{counter-reset:f;margin:8px 0}
.find li{list-style:none;margin:10px 0;padding-left:34px;position:relative}
.find li:before{counter-increment:f;content:counter(f);position:absolute;left:0;top:1px;width:24px;height:24px;border-radius:50%;background:#13394F;color:#fff;font-family:"DM Sans",Arial,sans-serif;font-size:10pt;font-weight:700;text-align:center;line-height:24px}
.head{background:#13394F;color:#fff;border-radius:12px;padding:14px 18px;margin:16px 0}
.head b{color:#9ADBD0}
figure{margin:12px 0 6px;break-inside:avoid}
figure img{width:100%;display:block}
table{border-collapse:collapse;width:100%;font-size:9.5pt;margin:8px 0}
th{font-family:"DM Sans",Arial,sans-serif;text-align:left;background:#DCEFEC;color:#1F6F78;font-size:8.5pt;letter-spacing:.06em;text-transform:uppercase;padding:7px 8px}
td{border-top:1px solid #E2EBEF;padding:7px 8px;vertical-align:top}
tr{break-inside:avoid}
.ins{margin:10px 0;break-inside:avoid}
.cav{font-size:10pt;color:#55707D;margin-top:2px}
.cav b{color:#0F2B3D}
a{color:#1F6F78}
.pb{break-before:page}
@media print{.noprint{display:none}}
.foot{font-family:"DM Sans",Arial,sans-serif;font-size:8.5pt;color:#55707D;margin-top:30px;border-top:1px solid #E2EBEF;padding-top:10px}
"""

body = f"""
<div class="wrap">
<p class="meta noprint" style="margin:0 0 14px"><a href="/">&larr; Back to the Pronta dashboard</a></p>
<div class="k">10Alytics Global Hackathon 2026 &middot; Health track &middot; Case data report</div>
<h1>Capacity, supplies and waste: what the Health Track data shows</h1>
<p class="meta">An evidence review for the regional health authority board &middot; Team {TEAM['team_name']} &middot; {', '.join(TEAM['members'])} &middot; November 2026</p>
<div class="note"><b>Synthetic data.</b> Every figure in this report comes from the Health Track dataset supplied for the hackathon: 212 fictional regions in 32 countries,
quarterly from 2018 to 2024. Country names and reference attributes are real; every performance, workforce and spending figure is simulated. These are not real-world findings.</div>

<h2>Executive summary</h2>
<ol class="find">{''.join(f'<li><b>{t}</b> {d}</li>' for t, d in FIND)}</ol>
<div class="head"><b>Headline recommendation.</b> {HEADLINE}</div>

<h2>1. Capacity: the pandemic shock in acute care</h2>
<p>ICU occupancy rose by {f1(icu['change_mean'])} points on average between the pre-pandemic and acute phases, from {f1(icu['change_min'][1])} in {icu['change_min'][0]} to {f1(icu['change_max'][1])} in {icu['change_max'][0]}; Nigeria rose {f1(icu['nigeria'])}. It was back to {f1(icu['post'])}% after the pandemic. Emergency 4-hour performance behaved differently: it held up in 2020, then fell through 2021 and 2022 to its low in {ed['low_q']}, after the acute phase had ended, and has recovered only part of the way.</p>
{img('02_acute_care.png', 'Emergency 4-hour performance, ICU occupancy and respiratory illness by quarter')}
{img('01_icu_change.png', 'ICU occupancy change by country', 74)}

<h2>2. Capacity: the elective backlog and who recovered</h2>
<p>Every country's elective wait rose between 2019 and 2021, by {f1(el['change_mean'])} weeks on average ({round(el['rel_mean']*100)}%). Most moved by a similar amount: {el['n_similar']} of 32 within 3 weeks of the median. The outliers were {el['max'][0]} (+{f1(el['max'][1])} weeks) and {el['min'][0]} (+{f1(el['min'][1])}).</p>
{img('03_elective_2019_2021.png', 'Elective waits 2019 and 2021 by country', 74)}
<p>From 2021, the Nordic countries and Germany brought waits down quarter by quarter and were within 10% of their 2019 levels by {nordic_last}. The UK started from a shorter wait than the EU average, matched it in 2022 and has been above it since: {f1(uk['uk']['2024'])} weeks against {f1(uk['eu']['2024'])} in 2024.</p>
{img('04_nordic_germany.png', 'Elective waits after 2021 in Sweden, Norway, Denmark, Finland and Germany')}
{img('05_uk_eu.png', 'UK and EU elective waits and health spending')}

<h2>3. Capacity: beds, stays and readmissions</h2>
<p>Beds per 1,000 fell in every year and every income group. Average length of stay and 30-day readmissions show no pandemic pattern at all; we tested by phase and by year and found none (readmissions {', '.join(f"{k.lower()} {v:.1f}%" for k, v in flat['readm_phase'].items())}). A flat line is still a finding: more than one discharge in eight returns within a month, every year.</p>
{img('06_beds_stays_readmissions.png', 'Beds, length of stay and readmissions')}

<h2>4. Supply availability: the workforce</h2>
<p>The dataset's measure of supply is people. Burnout climbed every year to {wf['peak_year']} and has eased since. Across all regions and years, vacancy rates rise with burnout; the link is stronger within countries than between them. The UK's vacancy rate has been well above the EU average every year, and its burnout is falling slowest of all high-income countries.</p>
{img('07_workforce.png', 'Burnout, vacancy against burnout, and UK and EU vacancy rates')}
<p>Nigeria, where our prototype is aimed, has {round(ng['Hospital beds']['share']*100)}% of the average beds, {round(ng['Doctors']['share']*100)}% of the doctors, {round(ng['Nurses and midwives']['share']*100)}% of the nurses and {round(ng['Health spending']['share']*100)}% of the spending per person. With so little, every unit of stock that expires unused is capacity lost.</p>
{img('09_nigeria.png', 'Nigeria as a share of the 32-country average', 80)}

<h2>5. Wastage and procurement</h2>
<p>The dataset has no procurement or stock fields, so we looked at what spending buys. Across all 32 countries, richer systems have better emergency flow (r = {sf['r_ed_all']:.2f}), but that is mostly the gap between income groups. Among the 19 high-income countries the link disappears (r = {sf['r_ed_hi']:.2f}): {sf['ed_hi_max'][0]} sees {f1(sf['ed_hi_max'][1])}% within 4 hours and {sf['ed_hi_min'][0]} {f1(sf['ed_hi_min'][1])}%, with similar spending. Waste in this data is best seen as avoidable activity: readmissions that recur every year at the same rate, and bed-days that do not shrink while beds do.</p>
{img('08_spend_vs_ed.png', 'Health spending against emergency 4-hour performance, high-income countries', 80)}

<h2>6. Environmental impact</h2>
<p>The dataset contains no environmental measures: no energy use, emissions, clinical or pharmaceutical waste. We do not estimate them from other fields, because any conversion would rest on assumptions the data cannot check. What the data does show is the direction: avoidable readmissions and stays that do not shorten are hospital activity, and hospital activity carries an environmental cost. Measuring it needs facility-level data on waste and energy, which is our final recommendation.</p>

<h2>7. Long-running disease trends</h2>
<p>Recorded cardiovascular disease and diabetes rose steadily in every WHO region, with no visible pandemic break. Recorded cancer incidence rose in high-income countries and fell in low-income ones. "Recorded" matters: a new case counts only once it is diagnosed and registered, so a falling rate in low-income countries can reflect fewer diagnoses rather than less cancer. The data cannot tell these apart.</p>
{img('10_disease_trends.png', 'Cardiovascular disease, diabetes and cancer trends')}

<h2 class="pb">Actionable insights</h2>
{''.join(f'<div class="ins"><b>{i+1}. {t}</b> {d}<p class="cav"><b>Caveat:</b> {c}</p></div>' for i, (t, d, c) in enumerate(INSIGHTS))}

<h2>Method notes</h2>
<table><tr><th style="width:22%">Headline number</th><th style="width:44%">Measure and formula</th><th>Filter</th><th>Period</th></tr>
{''.join(f'<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{d}</td></tr>' for a, b, c, d in METHOD)}</table>
<p><b>Robustness.</b> Using a plain mean of each country's regions instead of a population-weighted one moves the headline numbers by at most
{max(rob.values()):.2f} (emergency low {rob['ED low (points)']:.2f} points; ICU rise {rob['ICU rise (points)']:.2f} points; 2021 elective mean {rob['Elective 2021 mean (weeks)']:.2f} weeks; UK 2024 elective {rob['UK elective 2024 (weeks)']:.2f} weeks). No finding changes.</p>
<p><b>Phases</b> follow date.pandemic_phase: pre-pandemic 2018 Q1 to 2020 Q1, acute 2020 Q2 to 2021 Q3, recovery 2021 Q4 to 2022 Q4, post-pandemic 2023 Q1 to 2024 Q4. The quarterly series have no seasonal pattern by design.</p>
<p><b>Reproduce:</b> place the five Health Track CSVs in <code>data/case/</code>, then run <code>python scripts/case_analysis.py</code> and <code>python scripts/case_report.py</code>. Every number above is in <code>data/processed/case_findings.json</code>.</p>
<div class="foot">Synthetic data: 10Alytics Global Hackathon 2026, Health Track. Not real-world evidence. &middot; Team {TEAM['team_name']} &middot; Prototype: <a href="https://{TEAM['live_link']}">{TEAM['live_link']}</a> &middot; Code: <a href="https://{TEAM['repo_link']}">{TEAM['repo_link']}</a></div>
</div>"""

html = f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Health Track case data report: Team {TEAM['team_name']}</title><style>{CSS}</style></head><body>{body}</body></html>"
out_html = os.path.join(ROOT, "app", "report.html")
open(out_html, "w").write(html)

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page()
    pg.goto("file://" + out_html); pg.wait_for_timeout(500)
    pg.pdf(path=os.path.join(ROOT, "docs", "Pronta_case_data_report.pdf"), format="A4", print_background=True,
           display_header_footer=True, header_template="<span></span>",
           footer_template="<div style='font-size:7pt;color:#6E8794;width:100%;padding:0 15mm;display:flex;justify-content:space-between;font-family:Arial'><span>Synthetic data: 10Alytics Global Hackathon 2026, Health Track. Not real-world evidence.</span><span><span class='pageNumber'></span> / <span class='totalPages'></span></span></div>",
           margin={"top": "16mm", "bottom": "18mm", "left": "15mm", "right": "15mm"})
    b.close()
print("report written:", out_html)
