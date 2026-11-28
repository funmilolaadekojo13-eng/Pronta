"""Build docs/Pronta_pitch_deck.pdf: 12 slides, 16:9, following the
"How to Pitch" masterclass structure (Cover/Hook, Problem, Insight/Why now,
Solution, Product, Market, Business model, Competition, Traction,
Go-to-market, Team, Ask) and its visual language (dark ground, lime accent).

Usage: python scripts/build_deck.py   (needs Playwright + Chrome for the PDF step)
Numbers come from data/processed/summary.json; team details from docs/team.json.
"""
import base64
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
S = json.load(open(os.path.join(ROOT, "data", "processed", "summary.json")))
TEAM = json.load(open(os.path.join(DOCS, "team.json")))
SC = S["scenarios"]; C0 = SC["Current practice"]; P = SC["Pronta"]
INS = S["insights"]; RV = S["real_validation"]
FAC = list(csv.DictReader(open(os.path.join(ROOT, "data", "raw", "facilities.csv"))))
TR = sorted(csv.DictReader(open(os.path.join(ROOT, "data", "processed", "dec2026_transfers.csv"))),
            key=lambda r: -float(r["value_ngn"]))

LIME = "#CDF564"
N = "&#8358;"

# simulated per-facility annual procurement saving (six-month replay, 40 facilities, doubled)
SAVE_PER_FAC_YR = (C0["procured_value"] - P["procured_value"]) / 40 * 2
PRICE_PER_FAC_MO = 15000          # proposed subscription
LAGOS_FACILITIES = 325 + 34       # PHCs + secondary/tertiary public facilities


def m(x, d=1):
    return f"{N}{x/1e6:,.{d}f}m"


def pc(x):
    return f"{round(x*100)}%"


def img(name):
    with open(os.path.join(DOCS, "deck_assets", name), "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def network_svg(w=760, h=600, lines=40):
    lats = [float(f["lat"]) for f in FAC]; lons = [float(f["lon"]) for f in FAC]
    x0, x1, y0, y1 = min(lons), max(lons), min(lats), max(lats)
    pad = 40
    s_ = min((w - 2 * pad) / (x1 - x0), (h - 2 * pad) / (y1 - y0))
    px = lambda lo: pad + (lo - x0) * s_ + ((w - 2 * pad) - (x1 - x0) * s_) / 2
    py = lambda la: h - pad - (la - y0) * s_ - ((h - 2 * pad) - (y1 - y0) * s_) / 2
    idx = {f["facility_id"]: f for f in FAC}
    out = f'<svg viewBox="0 0 {w} {h}" width="100%">'
    for t in TR[:lines]:
        a, b = idx[t["src"]], idx[t["dst"]]
        out += (f'<line x1="{px(float(a["lon"])):.1f}" y1="{py(float(a["lat"])):.1f}" x2="{px(float(b["lon"])):.1f}" '
                f'y2="{py(float(b["lat"])):.1f}" stroke="{LIME}" stroke-width="2.2" stroke-dasharray="7 6" stroke-opacity=".8"/>')
    for f in FAC:
        r = 10 if f["ftype"] == "Secondary" else 6.5
        out += f'<circle cx="{px(float(f["lon"])):.1f}" cy="{py(float(f["lat"])):.1f}" r="{r}" fill="#fff"/>'
    out += "</svg>"
    return out


CSS = f"""
@page{{size:1920px 1080px;margin:0}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:"DM Sans",Inter,system-ui,sans-serif;color:#fff;-webkit-font-smoothing:antialiased}}
.slide{{width:1920px;height:1080px;padding:84px 112px 100px;position:relative;overflow:hidden;page-break-after:always;background:#0E0E0E}}
.slide:last-child{{page-break-after:auto}}
.k{{font-size:21px;font-weight:600;letter-spacing:.2em;text-transform:uppercase;color:{LIME};margin-bottom:24px}}
h1{{font-size:74px;line-height:1.05;letter-spacing:-.025em;margin:0 0 20px;font-weight:600;max-width:1650px}}
h2{{font-size:32px;margin:0 0 10px;font-weight:600;letter-spacing:-.01em}}
p{{font-size:27px;line-height:1.42;color:#C9C9C9;margin:0}}
.lead{{font-size:31px;color:#E8E8E8;max-width:1500px}}
.sq{{position:absolute;left:112px;bottom:52px;width:26px;height:26px;background:{LIME}}}
.pg{{position:absolute;right:112px;bottom:52px;font-size:18px;color:#8C8C8C;letter-spacing:.12em}}
.src{{position:absolute;left:166px;right:330px;bottom:50px;font-size:16px;color:#7A7A7A;line-height:1.35}}
.lime{{color:{LIME}}}
.row{{display:flex;gap:28px}}.col{{flex:1;min-width:0}}
.card{{border-radius:6px;padding:30px 32px}}
.c-lime{{background:{LIME};color:#0E0E0E}}.c-lime p{{color:#1E1E1E}}
.c-white{{background:#fff;color:#0E0E0E}}.c-white p{{color:#2A2A2A}}
.c-grey{{background:#BDBDBD;color:#0E0E0E}}.c-grey p{{color:#1E1E1E}}
.c-dark{{background:#1A1A1A;border:1px solid #2C2C2C}}
.big{{font-size:82px;font-weight:600;letter-spacing:-.03em;line-height:1}}
.mid{{font-size:54px;font-weight:600;letter-spacing:-.02em;line-height:1}}
.lbl{{font-size:20px;font-weight:600;letter-spacing:.12em;text-transform:uppercase}}
.cap{{font-size:24px;line-height:1.35;margin-top:12px}}
.dash{{flex:0 0 60px;border-top:3px dashed {LIME};margin-top:46px;opacity:.85}}
table{{border-collapse:collapse;width:100%;font-size:25px;border:1px solid #2C2C2C}}
th{{text-align:left;color:{LIME};font-weight:500;font-size:25px;padding:16px 22px;border-bottom:1px solid #2C2C2C;background:#151515}}
td{{padding:16px 22px;border-bottom:1px solid #2C2C2C;color:#DADADA}}
td:first-child{{color:#fff}}
.quote{{font-style:italic}}
.shot{{border-radius:10px;width:100%;display:block;box-shadow:0 0 0 1px #2C2C2C,0 30px 80px rgba(0,0,0,.6)}}
.circle{{border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}}
.tag{{display:inline-block;border:1px solid #3A3A3A;border-radius:999px;padding:8px 18px;font-size:20px;color:#CFCFCF}}
.note{{font-size:19px;color:#8C8C8C}}
.bar{{height:64px;display:flex;align-items:center;justify-content:space-between;padding:0 26px;font-size:25px;color:#0E0E0E;font-weight:600;border-radius:4px}}
"""


def frame(n, body, src=""):
    s = f'<div class="src">{src}</div>' if src else ""
    return f'<section class="slide">{body}{s}<div class="sq"></div><div class="pg">PRONTA &middot; {n:02d} / 12</div></section>'


def slides():
    out = []
    members = "".join(f'<div style="margin-right:60px"><div style="font-size:28px;font-weight:600">{n}</div>'
                      f'<div class="note" style="margin-top:3px">{r}</div></div>'
                      for n, r in zip(TEAM["members"], TEAM["roles"]))

    # 01 cover / hook
    out.append(frame(1, f"""
<div class="row" style="height:100%;gap:40px">
<div class="col" style="flex:1.3;display:flex;flex-direction:column">
<div class="k">10Alytics Global Hackathon 2026 &middot; SDG 12 &middot; Health track</div>
<div style="font-size:196px;font-weight:600;letter-spacing:-.05em;line-height:.95;margin:6px 0 34px">Pronta</div>
<p style="font-size:42px;line-height:1.28;color:#fff;max-width:1020px">In Nigerian public clinics, medicine <span class="lime">expires on one shelf</span> while the clinic down the road <span class="lime">has run out</span>.</p>
<p style="margin-top:24px;font-size:29px;max-width:960px">Pronta moves it before it expires, and stops the buying that caused it.</p>
<div style="margin-top:auto;margin-bottom:20px"><div class="lbl lime" style="margin-bottom:14px">{TEAM['team_name']}</div><div style="display:flex">{members}</div></div>
</div>
<div class="col" style="display:flex;align-items:center">{network_svg()}</div></div>"""))

    # 02 problem
    out.append(frame(2, f"""
<div class="k">The problem</div>
<h1>The medicine exists. It&rsquo;s on the wrong shelf.</h1>
<div class="row" style="margin-top:30px">
<div class="col card c-white" style="flex:1.3"><div class="lbl" style="color:#6A6A6A">A Monday in Alimosho &middot; illustrative</div>
<p class="quote" style="font-size:31px;line-height:1.4;margin-top:16px;color:#111">&ldquo;A PHC pharmacist counts 450 packs of antimalarials that expire in February. Three kilometres away, the hospital ran out on Saturday. Its patients are sent to buy them at <b>{N}3,000 to {N}8,500 a pack</b>. Neither facility knows about the other.&rdquo;</p></div>
<div class="col" style="display:grid;grid-template-columns:1fr 1fr;gap:18px">
<div class="card c-dark"><div class="lbl lime">Who</div><p class="cap">Pharmacists and store officers in 325 Lagos PHCs and 34 public hospitals</p></div>
<div class="card c-dark"><div class="lbl lime">What</div><p class="cap">Stock expires in one place and runs out in another</p></div>
<div class="card c-dark"><div class="lbl lime">Why it matters</div><p class="cap">Money burned, patients turned away, waste to incinerate</p></div>
<div class="card c-dark"><div class="lbl lime">How today</div><p class="cap">Phone calls, WhatsApp, stock cards, paper requisitions</p></div></div></div>
<div class="row" style="margin-top:30px;gap:70px;align-items:baseline">
<div style="display:flex;align-items:baseline;gap:16px"><span class="mid lime">85%</span><p>of medicines had a stockout and 50% were overstocked,<br>in the same 8 public facilities</p></div>
<div style="display:flex;align-items:baseline;gap:16px"><span class="mid lime">60%</span><p>of Nigerian facilities surveyed had<br>no inventory control system</p></div></div>""",
        "Sources: BusinessDay, Nov 2026 (antimalarial pack prices); Lagos Commissioner for Health, 2026 (facility counts); BMC Health Services Research 2023, South Africa (85%, 50%); University of Jos survey, J. Pharmacy and Bioresources (60%)."))

    # 03 insight / why now
    out.append(frame(3, f"""
<div class="k">Insight &middot; Why now</div>
<h1>It&rsquo;s a distribution problem, not a supply problem.</h1>
<div class="row" style="margin-top:28px">
<div class="col card c-lime" style="min-height:300px"><div class="big" style="font-size:110px">{pc(INS['expiry_with_nearby_stockout_share'])}</div><p class="cap" style="font-size:27px">of expiries happened while a facility <b>within 15 km had run out</b> of the same medicine.</p><p class="note" style="color:#3A3A3A;margin-top:10px">Our simulated test network: 40 facilities, 24 months</p></div>
<div class="col card c-white" style="min-height:300px"><div class="big" style="font-size:110px">$1.27m</div><p class="cap" style="font-size:27px">of medicines were <b>retrieved or redistributed</b> once Nigeria reviewed stock reports regularly.</p><p class="note" style="color:#5A5A5A;margin-top:10px">Nigeria HIV programme, Journal of Global Health Reports</p></div></div>
<div class="row" style="margin-top:64px;align-items:flex-start">
<div class="col"><div class="lbl" style="color:#8C8C8C">Before</div><p class="cap" style="color:#fff;font-size:29px">Paper stock cards. No shared view of who holds what.</p></div><div class="dash"></div>
<div class="col" style="flex:1.3"><div class="lbl" style="color:#8C8C8C">Change</div><p class="cap" style="color:#fff;font-size:29px">Lagos is digitalising its general and teaching hospitals and 300+ PHCs. Government is sending more essential medicines to PHCs.</p></div><div class="dash"></div>
<div class="col" style="flex:1.2"><div class="lbl lime">Now</div><p class="cap" style="color:#fff;font-size:29px">An antimalarial pack went from {N}1,200&ndash;3,800 (2024) to <b class="lime">{N}3,000&ndash;8,500</b> (2026). Every expired pack costs more.</p></div></div>""",
        "Sources: Nairametrics, Mar 2026 (Lagos digitalisation); NPHCDA Q1 2026 briefing via allAfrica (medicines to PHCs); BusinessDay, Nov 2026 (prices)."))

    # 04 solution
    out.append(frame(4, f"""
<div class="k">The solution</div>
<h1>Move the medicine before it expires. Buy only what will be used.</h1>
<div class="row" style="margin-top:28px">
<div class="col card c-white"><div class="lbl" style="color:#6A6A6A">Problem</div><p class="cap" style="font-size:27px;color:#111">Stock expires here and runs out there. Orders are guesses.</p></div>
<div class="col card c-lime" style="flex:1.45"><div class="lbl">Pronta</div><p class="cap" style="font-size:27px">Forecasts each clinic&rsquo;s use, flags stock that will expire unused, and matches it to a clinic within 30 km that needs it. A pharmacist approves every move.</p></div>
<div class="col card c-grey"><div class="lbl">Outcome</div><p class="cap" style="font-size:27px">Less stock burned. Fewer stockouts. Smaller orders.</p></div></div>
<table style="margin-top:32px"><tr><th style="width:40%">Feature</th><th>Value</th></tr>
<tr><td>Demand forecast per clinic and medicine</td><td>Know what each clinic will really use, including the rainy-season rise</td></tr>
<tr><td>Expiry radar</td><td>See which batches will expire unused, months before they do</td></tr>
<tr><td>Transfer matching with a cost check</td><td>Move stock only when it is worth 5x the courier cost</td></tr>
<tr><td>Right-sized orders</td><td>Stop buying what will sit on the shelf</td></tr></table>"""))

    # 05 product
    out.append(frame(5, f"""
<div class="k">The product</div>
<h1 style="font-size:64px">One screen a pharmacist can act on in minutes.</h1>
<div class="row" style="margin-top:22px;gap:44px;align-items:flex-start">
<div class="col" style="flex:2.2"><img class="shot" src="{img('transfers_crop.png')}"></div>
<div class="col">
<div class="card c-lime" style="margin-bottom:16px"><div class="lbl">Ranked moves</div><p class="cap">Highest value first, each worth well above its courier cost</p></div>
<div class="card c-white" style="margin-bottom:16px"><div class="lbl">A reason for each</div><p class="cap">What expires when, who needs it, how far, what it saves</p></div>
<div class="card c-dark"><div class="lbl lime">Approve, then send</div><p class="cap">One tap to WhatsApp, or download transfer notes</p></div>
<p class="note" style="margin-top:24px">Live now</p><div class="lime" style="font-size:26px;font-weight:600">{TEAM['live_link']}</div></div></div>"""))

    # 06 market
    lagos_value = SAVE_PER_FAC_YR * LAGOS_FACILITIES
    out.append(frame(6, f"""
<div class="k">The market</div>
<h1>Start with Lagos. Built for every state.</h1>
<div class="row" style="margin-top:14px;align-items:center;gap:80px">
<div style="position:relative;width:640px;height:640px;flex:0 0 640px">
<div class="circle" style="position:absolute;inset:0;background:#1A1A1A;border:1px solid #2C2C2C;justify-content:flex-start;padding-top:54px"><div class="lbl lime">TAM</div><div class="mid" style="margin-top:6px">30,000+</div></div>
<div class="circle" style="position:absolute;left:110px;top:190px;width:420px;height:420px;background:#fff;color:#0E0E0E;justify-content:flex-start;padding-top:52px"><div class="lbl">SAM</div><div class="mid" style="margin-top:6px">359</div></div>
<div class="circle c-lime" style="position:absolute;left:220px;top:392px;width:200px;height:200px"><div class="lbl" style="font-size:18px">SOM</div><div class="mid" style="font-size:58px;margin-top:4px">12</div></div></div>
<div class="col">
<div style="margin-bottom:30px"><div class="lbl lime">TAM &middot; 30,000+</div><p class="cap" style="color:#fff">public primary health centres in Nigeria</p></div>
<div style="margin-bottom:30px"><div class="lbl">SAM &middot; 359</div><p class="cap" style="color:#fff">public facilities in Lagos: 325 PHCs and 34 secondary and tertiary hospitals</p></div>
<div style="margin-bottom:36px"><div class="lbl lime">SOM &middot; 12</div><p class="cap" style="color:#fff">facilities in a 3-month pilot (Alimosho, Ikeja, Oshodi-Isolo), then all 359</p></div>
<div class="card c-dark"><p style="font-size:25px;color:#fff">If our simulated results held across Lagos: about <b class="lime">{N}{lagos_value/1e9:.1f}bn a year</b> in procurement avoided.</p><p class="note" style="margin-top:8px">{N}{SAVE_PER_FAC_YR/1e6:,.1f}m per facility per year in the simulated replay, &times; 359 facilities</p></div></div></div>""",
        "Sources: NPHCDA Executive Director, Premium Times 2026 (30,000+ PHCs); Lagos Commissioner for Health via The Guardian and Vanguard, 2026 (325 PHCs, 34 hospitals)."))

    # 07 business model
    ratio = SAVE_PER_FAC_YR / (PRICE_PER_FAC_MO * 12)
    out.append(frame(7, f"""
<div class="k">Business model</div>
<h1>The state pays a little. It saves a lot.</h1>
<div class="row" style="margin-top:34px">
<div class="col card c-lime" style="min-height:300px"><div class="lbl">Who pays</div><p class="cap" style="font-size:26px">State Ministry of Health and PHC Board logistics unit; programme partners funding commodities</p></div>
<div style="min-height:300px" class="col card c-white"><div class="lbl" style="color:#6A6A6A">What for</div><p class="cap" style="font-size:26px">Monthly transfer and order plans, the dashboard, WhatsApp notes and support</p></div>
<div style="min-height:300px" class="col card c-white"><div class="lbl" style="color:#6A6A6A">How much</div><p class="cap" style="font-size:26px"><b>{N}{PRICE_PER_FAC_MO:,}</b> per facility per month (proposed)</p></div>
<div style="min-height:300px" class="col card c-lime"><div class="lbl">How often</div><p class="cap" style="font-size:26px">Annual contract after a free 3-month pilot</p></div></div>
<div class="row" style="margin-top:28px;align-items:stretch">
<div class="col card c-dark" style="min-height:280px"><div class="big lime" style="font-size:110px">{ratio:.0f}&times;</div><p class="cap" style="color:#fff">simulated saving per facility ({N}{SAVE_PER_FAC_YR/1e6:,.1f}m a year) against its cost ({N}{PRICE_PER_FAC_MO*12/1e3:,.0f}k a year)</p></div>
<div class="col card c-dark" style="min-height:280px"><div class="big" style="font-size:110px">{N}{PRICE_PER_FAC_MO*12*LAGOS_FACILITIES/1e6:,.0f}m</div><p class="cap" style="color:#fff">a year if all 359 Lagos public facilities subscribe</p></div>
<div class="col card c-dark" style="min-height:280px"><div class="big" style="font-size:110px">{N}0</div><p class="cap" style="color:#fff">per-use AI cost: the forecast runs inside Pronta, not on a paid API</p></div></div>""",
        "Saving per facility comes from the simulated six-month replay, doubled to a year. The price is our proposal, to be tested in the pilot."))

    # 08 competition
    def dot(x, y, label, hl=False, anchor="start", dx=22):
        c = LIME if hl else "#FFFFFF"
        r = 18 if hl else 12
        return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
                f'<text x="{x + (dx if anchor == "start" else -dx)}" y="{y + 9}" font-size="{30 if hl else 25}" font-weight="{700 if hl else 500}" fill="{c}" text-anchor="{anchor}">{label}</text>')
    quad = (f'<svg viewBox="0 0 820 640" width="100%"><rect x="60" y="20" width="740" height="560" fill="#141414" stroke="#2C2C2C"/>'
            f'<line x1="430" y1="20" x2="430" y2="580" stroke="#2C2C2C" stroke-dasharray="6 6"/><line x1="60" y1="300" x2="800" y2="300" stroke="#2C2C2C" stroke-dasharray="6 6"/>'
            f'<text x="430" y="625" font-size="22" fill="#8C8C8C" text-anchor="middle">looks back &#8594; looks ahead</text>'
            f'<text x="24" y="300" font-size="22" fill="#8C8C8C" text-anchor="middle" transform="rotate(-90 24 300)">reports &#8594; recommends action</text>'
            + dot(150, 470, "Stock dashboards") + dot(240, 250, "Periodic reviews") + dot(120, 380, "Calls, WhatsApp")
            + dot(660, 110, "Pronta", True, "end") + "</svg>")
    out.append(frame(8, f"""
<div class="k">Competition</div>
<h1>We are never competing with nothing.</h1>
<div class="row" style="margin-top:22px;gap:50px;align-items:flex-start">
<div class="col" style="display:flex;flex-direction:column;gap:16px">
<div class="card c-lime"><div class="lbl">Direct</div><h2 style="margin-top:10px;color:#0E0E0E">Stock-reporting dashboards</h2><p class="cap" style="margin-top:4px">Logistics systems and DHIS2 reports show what is on the shelf today.</p></div>
<div class="card c-white"><div class="lbl" style="color:#6A6A6A">Indirect</div><h2 style="margin-top:10px;color:#0E0E0E">Periodic stock reviews</h2><p class="cap" style="margin-top:4px">Programme meetings that redistribute stock every few months, by hand.</p></div>
<div class="card c-grey"><div class="lbl">Status quo</div><h2 style="margin-top:10px;color:#0E0E0E">Calls, WhatsApp, stock cards</h2><p class="cap" style="margin-top:4px">Someone remembers who might have extra, and phones around.</p></div></div>
<div class="col" style="flex:1.05">{quad}</div></div>"""))

    # 09 traction
    out.append(frame(9, f"""
<div class="k">Traction</div>
<h1>Evidence, not potential.</h1>
<p class="lead" style="margin-bottom:28px">No paying users yet. Here is what we actually have after 48 hours.</p>
<div class="row" style="gap:36px;align-items:stretch">
<div class="col" style="flex:1.45"><div class="card c-dark" style="padding:24px 26px"><div class="lbl lime">Real pharmacy sales &middot; paracetamol-type analgesics</div>
<img src="{img('real_forecast_dark.png')}" style="width:100%;display:block;margin-top:10px">
<p class="cap" style="color:#fff;margin-top:6px">Pronta follows the seasonal swing; the 3-month average lags a step behind. Error <b class="lime">{pc(RV['wape_pronta'])}</b> vs {pc(RV['wape_avg3'])} across all 8 groups, {RV['n_forecasts']} forecasts.</p></div></div>
<div class="col" style="display:grid;grid-template-columns:1fr 1fr;gap:18px">
<div class="card c-lime"><div class="lbl">Real data</div><div class="big" style="margin-top:12px">&minus;{pc(RV['improvement_vs_avg3'])}</div><p class="cap">forecast error vs the 3-month average</p></div>
<div class="card c-white"><div class="lbl" style="color:#6A6A6A">Simulated</div><div class="big" style="margin-top:12px">&minus;{pc(1-P['expired_value']/C0['expired_value'])}</div><p class="cap">expired stock, 6 months, 40 facilities</p></div>
<div class="card c-white"><div class="lbl" style="color:#6A6A6A">Simulated</div><div class="big" style="margin-top:12px">&minus;{pc(1-P['stockout_days']/C0['stockout_days'])}</div><p class="cap">stockout days; demand met {pc(C0['service_level'])} &rarr; {pc(P['service_level'])}</p></div>
<div class="card c-dark"><div class="lbl lime">Built</div><div class="big" style="margin-top:12px">Live</div><p class="cap" style="color:#fff">dashboard, model, notebook, open code</p></div></div></div>""",
        "Real data: &ldquo;Pharma sales data&rdquo;, M. Zdravkovi&#263;, Kaggle (CC BY-NC 4.0). Simulated: our test network of 40 fictional facilities in 10 Lagos LGAs, used because facility stock data is not public. The pilot measures it on real Lagos data."))

    # 10 go-to-market
    def bub(cls, t, d):
        return (f'<div class="circle {cls}" style="width:310px;height:310px;flex:0 0 310px;padding:34px">'
                f'<div style="font-size:36px;font-weight:600">{t}</div><p style="font-size:22px;margin-top:10px">{d}</p></div>')
    out.append(frame(10, f"""
<div class="k">Go-to-market</div>
<h1>Through the people who already move the stock.</h1>
<div class="row" style="margin-top:60px;align-items:center;gap:0">
{bub('c-lime', 'Acquire', 'Lagos PHC Board and Ministry of Health logistics unit')}<div class="dash" style="margin-top:0;flex:1"></div>
{bub('c-white', 'Convert', 'Free 3-month pilot: 12 facilities, existing stock reports')}<div class="dash" style="margin-top:0;flex:1"></div>
{bub('c-lime', 'Retain', 'A monthly &ldquo;naira saved&rdquo; report, and WhatsApp notes staff already use')}<div class="dash" style="margin-top:0;flex:1"></div>
{bub('c-white', 'Grow', 'All 359 Lagos facilities, then other states with programme partners')}</div>
<div class="row" style="margin-top:64px;gap:22px">
<div class="col card c-dark" style="border-top:4px solid {LIME}"><div class="lbl lime">Months 1 to 3</div><h2 style="margin-top:10px">Pilot</h2><p class="cap">12 facilities, existing stock reports, monthly plans</p></div>
<div class="col card c-dark" style="border-top:4px solid #fff"><div class="lbl">Months 4 to 9</div><h2 style="margin-top:10px">Integrate</h2><p class="cap">Read the state logistics system or DHIS2 automatically; USSD and WhatsApp prompts</p></div>
<div class="col card c-dark" style="border-top:4px solid #BDBDBD"><div class="lbl" style="color:#BDBDBD">Year 2</div><h2 style="margin-top:10px">Scale</h2><p class="cap">Statewide, then other states; cold-chain routing and programme rules</p></div></div>"""))

    # 11 team
    out.append(frame(11, f"""
<div class="k">The team</div>
<h1>Why we can build this.</h1>
<div class="row" style="margin-top:32px">
<div class="col card c-lime" style="flex:1.3;min-height:430px"><div class="lbl">Team lead and researcher</div><h2 style="margin-top:14px;color:#0E0E0E;font-size:40px">Adekojo Oluwafunmilola</h2><p class="cap">Biomedical Engineering, University of Lagos. Has built and deployed health software before: a digital records system for a medical practice, and a medical advocacy tool built at a UNILAG hackathon.</p><p class="cap" style="margin-top:18px"><b>On Pronta:</b> research, data, model and product.</p></div>
<div class="col card c-white" style="min-height:430px"><div class="lbl" style="color:#6A6A6A">Head of operations</div><h2 style="margin-top:14px;color:#0E0E0E;font-size:40px">Olatoye Alfred</h2><p class="cap" style="font-size:27px">Runs delivery: the pilot plan, facility onboarding and the monthly cycle with the state logistics unit.</p></div>
<div class="col card c-white" style="min-height:430px"><div class="lbl" style="color:#6A6A6A">Logistics</div><h2 style="margin-top:14px;color:#0E0E0E;font-size:40px">Mariam Micheal</h2><p class="cap" style="font-size:27px">Owns the transfer side: courier routes, cold-chain handling and the rules for moving programme stock.</p></div></div>
<div style="margin-top:48px"><div class="lbl lime" style="margin-bottom:16px">Evidence</div>
<div style="display:flex;gap:16px;flex-wrap:wrap"><span class="tag">Data, model, engine and dashboard built in 48 hours</span><span class="tag">Forecast validated on real data</span><span class="tag">Based in Lagos</span></div></div>"""))

    # 12 ask
    out.append(frame(12, f"""
<div class="k">The ask</div>
<h1>A 3-month pilot with Lagos State.</h1>
<p class="lead">12 facilities in Alimosho, Ikeja and Oshodi-Isolo. Access to the stock reports they already send. One logistics officer&rsquo;s time each month.</p>
<div style="margin-top:44px;max-width:1500px">
<div class="lbl" style="color:#8C8C8C;margin-bottom:14px">What the pilot will measure</div>
<div class="bar c-lime" style="width:100%"><span>Expired stock value</span><span>&minus;50%</span></div>
<div class="bar c-white" style="width:72%;margin-top:12px"><span>Stockout days</span><span>&minus;30%</span></div>
<div class="bar c-grey" style="width:52%;margin-top:12px"><span>Share of demand met</span><span>+5 points</span></div></div>
<div class="row" style="margin-top:56px;gap:70px">
<div><div class="note">Live dashboard</div><div style="font-size:30px;font-weight:600;white-space:nowrap" class="lime">{TEAM['live_link']}</div></div>
<div><div class="note">Code, data and notebook</div><div style="font-size:30px;font-weight:600;white-space:nowrap">{TEAM['repo_link']}</div></div></div>
<div style="margin-top:34px"><div class="note">{TEAM['team_name']}</div><div style="font-size:26px;font-weight:500;margin-top:4px">{' &middot; '.join(TEAM['members'])}</div></div>"""))
    return out


def build():
    html = f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{''.join(slides())}</body></html>"
    path = os.path.join(DOCS, "deck.html")
    open(path, "w").write(html)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto("file://" + path); pg.wait_for_timeout(600)
        pg.pdf(path=os.path.join(DOCS, "Pronta_pitch_deck.pdf"), width="1920px", height="1080px", print_background=True)
        b.close()
    print("deck written")


if __name__ == "__main__":
    build()
