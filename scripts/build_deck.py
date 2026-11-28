"""Build docs/Pronta_pitch_deck.pdf (12 slides, 16:9) from the pipeline outputs.

Usage: python scripts/build_deck.py   (needs Playwright + Chrome for the PDF step)
Team details come from docs/team.json.
"""
import base64
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
S = json.load(open(os.path.join(ROOT, "data", "processed", "summary.json")))
TEAM = json.load(open(os.path.join(DOCS, "team.json")))
SC = S["scenarios"]; C0 = SC["Current practice"]; P = SC["Pronta"]; OO = SC["Pronta, orders only"]; NZ = SC["Pronta, forecasts 30% noisier"]
INS = S["insights"]; ACC = S["accuracy"]
import csv as _csv
_tr = sorted(_csv.DictReader(open(os.path.join(ROOT, "data", "processed", "dec2026_transfers.csv"))), key=lambda r: -float(r["value_ngn"]))
EXAMPLE = _tr[0]["explanation"]
MEMBERS_HTML = "".join(f'<span class="mem">{n}<i>{r}</i></span>' for n, r in zip(TEAM["members"], TEAM.get("roles", [""] * len(TEAM["members"]))))


def m(x, d=1):
    return f"₦{x/1e6:,.{d}f}m"


def pc(x):
    return f"{round(x*100)}%"


def img(name):
    with open(os.path.join(DOCS, "deck_assets", name), "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def expired_chart():
    import pandas as pd
    lm = pd.read_csv(os.path.join(ROOT, "data", "raw", "lmis_monthly.csv"))
    med = pd.read_csv(os.path.join(ROOT, "data", "raw", "medicines.csv")).set_index("item_id")
    lm["cost"] = lm.item_id.map(med.unit_cost_ngn)
    g = lm.assign(ev=lm.expired * lm.cost, pv=lm.expired_push * lm.cost).groupby("item_id")[["ev", "pv"]].sum()
    g = g.sort_values("ev", ascending=False).head(8)
    names = {"ACT": "Antimalarial (AL)", "RDT": "Malaria test kit", "ZINC": "Zinc", "OXY": "Oxytocin", "FEFO": "Iron + folic acid",
             "INS": "Insulin", "DMPA": "Contraceptive inj.", "ORS": "ORS", "CHLX": "Chlorhexidine gel", "SALB": "Salbutamol",
             "MISO": "Misoprostol"}
    W, rowh, lab = 860, 58, 250
    mx = g.ev.max()
    svg = f'<svg viewBox="0 0 {W} {rowh*len(g)+40}" width="100%">'
    for k, (iid, r) in enumerate(g.iterrows()):
        y = k * rowh + 6
        wp = (W - lab - 120) * r.pv / mx; wr = (W - lab - 120) * (r.ev - r.pv) / mx
        svg += f'<text x="{lab-14}" y="{y+30}" text-anchor="end" font-size="24" fill="#33433f">{names.get(iid, iid)}</text>'
        svg += f'<rect x="{lab}" y="{y+8}" width="{wp:.1f}" height="34" rx="4" fill="#c2410c"/>'
        svg += f'<rect x="{lab+wp:.1f}" y="{y+8}" width="{wr:.1f}" height="34" rx="4" fill="#b9c0bd"/>'
        svg += f'<text x="{lab+wp+wr+10:.1f}" y="{y+33}" font-size="22" fill="#33433f" font-weight="600">{m(r.ev)}</text>'
    yb = rowh * len(g) + 28
    svg += f'<rect x="{lab}" y="{yb-16}" width="18" height="18" rx="3" fill="#c2410c"/><text x="{lab+26}" y="{yb}" font-size="20" fill="#5d6d69">Unrequested programme deliveries</text>'
    svg += f'<rect x="{lab+390}" y="{yb-16}" width="18" height="18" rx="3" fill="#b9c0bd"/><text x="{lab+416}" y="{yb}" font-size="20" fill="#5d6d69">Routine orders</text></svg>'
    return svg


def bar_pair(label, a, b, fmt, lower_better=True):
    mx = max(a, b)
    return (f'<div class="bp"><div class="bpl">{label}</div>'
            f'<div class="bpr"><span class="lbl">Current practice</span><div class="track"><i style="width:{100*a/mx:.1f}%;background:#b9c0bd"></i></div><b>{fmt(a)}</b></div>'
            f'<div class="bpr"><span class="lbl">Pronta</span><div class="track"><i style="width:{100*b/mx:.1f}%"></i></div><b class="t">{fmt(b)}</b></div></div>')


CSS = """
@page{size:1920px 1080px;margin:0}
*{box-sizing:border-box}
body{margin:0;font-family:Inter,system-ui,sans-serif;color:#0d1f1c;-webkit-font-smoothing:antialiased}
.slide{width:1920px;height:1080px;padding:88px 110px 70px;position:relative;overflow:hidden;page-break-after:always;background:#fbfbf9}
.slide:last-child{page-break-after:auto}
.kicker{font-size:22px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#0f766e;margin-bottom:18px}
h1{font-size:64px;line-height:1.08;letter-spacing:-.025em;margin:0 0 26px;font-weight:760;max-width:1500px}
h2{font-size:30px;margin:0 0 14px;letter-spacing:-.01em}
p,li{font-size:27px;line-height:1.45;color:#2b3c38}
.lead{font-size:31px;color:#33433f;max-width:1400px;margin:0 0 36px}
.foot{position:absolute;left:110px;right:110px;bottom:34px;display:flex;justify-content:space-between;font-size:17px;color:#8a9895}
.src{position:absolute;left:110px;right:110px;bottom:64px;font-size:16px;color:#8a9895;line-height:1.4}
.row{display:flex;gap:36px}.col{flex:1}
.card{background:#fff;border:1px solid #e2e6e2;border-radius:22px;padding:34px 36px;box-shadow:0 2px 6px rgba(13,31,28,.05)}
.big{font-size:70px;font-weight:780;letter-spacing:-.03em;color:#0f766e;line-height:1}
.big.r{color:#b42318}.big.a{color:#b45309}
.cap{font-size:24px;color:#33433f;margin-top:12px;line-height:1.35}
.cap b{color:#0d1f1c}
.title{background:#0b3b37;color:#fff}
.title h1{color:#fff;font-size:92px;max-width:1400px}
.title .lead{color:#cfe7e3;font-size:36px}
.title .kicker{color:#7fd1c5}
.logo{display:flex;align-items:center;gap:18px;font-size:44px;font-weight:780;letter-spacing:-.02em;margin-bottom:90px}
.logo svg{width:68px;height:68px}
.team{position:absolute;left:110px;bottom:84px;font-size:27px;color:#e8f4f1}
.team b{display:block;font-size:34px;color:#fff;margin-bottom:14px}
.team .mem{display:inline-block;margin-right:48px;font-size:28px;color:#fff;font-weight:600}
.team .mem i{display:block;font-style:normal;font-weight:400;font-size:21px;color:#9fd8ce;margin-top:2px}
.tags{position:absolute;right:110px;bottom:90px;text-align:right;font-size:24px;color:#9fd8ce;line-height:1.6}
.steps{display:flex;gap:22px;margin-top:20px}
.step{flex:1;background:#fff;border:1px solid #e2e6e2;border-radius:22px;padding:30px 28px;position:relative}
.step .n{width:54px;height:54px;border-radius:50%;background:#0f766e;color:#fff;font-weight:800;font-size:26px;display:flex;align-items:center;justify-content:center;margin-bottom:18px}
.step h2{font-size:31px}
.step p{font-size:23px;margin:0}
.arrow{position:absolute;right:-20px;top:46px;color:#9aa0a6;font-size:30px}
.cause{display:flex;gap:22px;align-items:flex-start;margin-bottom:28px}
.cause .n{flex:0 0 58px;height:58px;border-radius:16px;background:#e7f3f1;color:#0b5a54;font-weight:800;font-size:28px;display:flex;align-items:center;justify-content:center}
.cause h2{margin:4px 0 4px;font-size:30px}.cause p{margin:0;font-size:24px}
.sdg{background:#fff7e8;border:1px solid #f1dfba;border-radius:20px;padding:28px 32px}
.sdg p{font-size:23px;margin:8px 0}
.shot{border-radius:18px;border:1px solid #d8ded9;box-shadow:0 10px 40px rgba(13,31,28,.12);width:100%;display:block}
table{border-collapse:collapse;width:100%;font-size:24px}
th{text-align:left;color:#5d6d69;font-weight:600;font-size:20px;padding:12px 14px;border-bottom:2px solid #e2e6e2}
td{padding:14px;border-bottom:1px solid #e2e6e2}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
tr.hl td{background:#e7f3f1;font-weight:700}
.bp{margin-bottom:26px}.bpl{font-size:24px;font-weight:700;margin-bottom:8px}
.bpr{display:grid;grid-template-columns:210px 1fr 160px;align-items:center;gap:14px;margin:6px 0}
.bpr .lbl{font-size:20px;color:#5d6d69}.bpr b{font-size:24px;text-align:right}.bpr b.t{color:#0f766e}
.track{height:26px;background:#eef1ee;border-radius:6px;overflow:hidden}.track i{display:block;height:100%;background:#0f766e;border-radius:6px}
.callout{background:#e7f3f1;border-left:6px solid #0f766e;border-radius:0 18px 18px 0;padding:24px 30px;font-size:26px;color:#0b3b37}
.phase{border-top:6px solid #0f766e;background:#fff;border-radius:0 0 20px 20px;padding:26px 28px;border-left:1px solid #e2e6e2;border-right:1px solid #e2e6e2;border-bottom:1px solid #e2e6e2}
.phase h2{font-size:29px}.phase p{font-size:23px;margin:6px 0}
.pill{display:inline-block;background:#0f766e;color:#fff;border-radius:999px;padding:4px 16px;font-size:19px;font-weight:700;margin-bottom:14px}
.ask{background:#0b3b37;color:#fff}
.ask h1{color:#fff}.ask p{color:#cfe7e3}.ask .kicker{color:#7fd1c5}
.link{font-size:30px;color:#fff;font-weight:650}
.note{font-size:19px;color:#8a9895}
"""

LOGO = '<svg viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#14a594"/><path d="M10 23V9h7a5 5 0 010 10h-4" stroke="white" stroke-width="3" fill="none" stroke-linecap="round"/></svg>'


def foot(n):
    return f'<div class="foot"><span>Pronta · {TEAM["team_name"]}</span><span>{n} / 12</span></div>'


def slides():
    s = []
    # 1 title
    s.append(f"""<section class="slide title"><div class="logo">{LOGO}Pronta</div>
<div class="kicker">10Alytics Global Hackathon 2026 · SDG 12 · Health track</div>
<h1>The right medicine, ready where it's needed.</h1>
<p class="lead">Pronta stops medicines expiring on one shelf while a clinic a few kilometres away has run out, and stops facilities buying what they will not use.</p>
<div class="team"><b>{TEAM['team_name']}</b>{MEMBERS_HTML}</div>
<div class="tags">SDG 12.2 Efficient use of resources<br>SDG 12.5 Less waste generated</div></section>""")
    # 2 problem
    s.append(f"""<section class="slide"><div class="kicker">The problem</div>
<h1>The same medicine expires here and runs out there.</h1>
<p class="lead">Public facilities lose stock to expiry and turn patients away at the same time. The medicine exists; it is in the wrong place.</p>
<div class="row">
<div class="col card"><div class="big r">85%</div><div class="cap">of medicines had a <b>stockout</b>, 50% were <b>overstocked</b> and 15% had <b>expired stock</b>, in the same 8 public facilities over one year.</div><p class="note">South Africa, BMC Health Services Research 2023</p></div>
<div class="col card"><div class="big a">60%</div><div class="cap">of Nigerian public facilities surveyed had <b>no inventory control system</b>; only 59.5% sent stock reports monthly.</div><p class="note">University of Jos survey, Journal of Pharmacy and Bioresources</p></div>
<div class="col card"><div class="big">$1.27m</div><div class="cap">of medicines were <b>retrieved or redistributed</b> once Nigeria reviewed stock status reports regularly. Visibility pays.</div><p class="note">Journal of Global Health Reports, Nigeria HIV programme</p></div>
</div><div class="callout" style="margin-top:40px"><b>What is missing:</b> a tool that tells the state logistics unit which stock will expire unused, which facility needs it, and whether moving it is worth the trip, every month, before it is too late.</div>{foot(2)}</section>""")
    # 3 causes
    s.append(f"""<section class="slide"><div class="kicker">Why it happens</div>
<h1>Four causes, one missing tool.</h1>
<div class="row" style="gap:60px;margin-top:10px"><div class="col" style="flex:1.5">
<div class="cause"><div class="n">1</div><div><h2>Orders by habit, not consumption</h2><p>Facilities guess quantities and count stock that is about to expire.</p></div></div>
<div class="cause"><div class="n">2</div><div><h2>Deliveries nobody asked for</h2><p>Programme commodities arrive unrequested, often with months of shelf life left.</p></div></div>
<div class="cause"><div class="n">3</div><div><h2>Empty shelves hide demand</h2><p>Nothing is recorded while stock is out, so the next order is too small.</p></div></div>
<div class="cause"><div class="n">4</div><div><h2>Redistribution happens, but blind</h2><p>Moves between facilities are informal phone calls, with no view of what should go where.</p></div></div>
</div><div class="col"><div class="sdg"><h2>Why this is SDG 12</h2>
<p><b>Waste:</b> expired medicines must be destroyed under NAFDAC supervision, often by incineration.</p>
<p><b>Unnecessary procurement:</b> money and manufacturing spent replacing stock that exists nearby.</p>
<p><b>Patient capacity:</b> every stockout is a patient turned away or sent to buy privately.</p></div></div></div>{foot(3)}</section>""")
    # 4 data
    s.append(f"""<section class="slide"><div class="kicker">Our simulated test network</div>
<h1>Waste and shortages sit side by side.</h1>
<div class="row" style="align-items:flex-start"><div class="col" style="flex:1.25"><div class="card"><h2>Expired stock by medicine, 24 months, 40 simulated facilities</h2>{expired_chart()}</div><p class="note" style="margin-top:18px">Data: simulated logistics records (LMIS) for 40 fictional facilities in 10 real Lagos LGAs, 18 essential medicines, Dec 2024 to Nov 2026. Lagos facility stock data is not public; the simulation reproduces the mechanisms in published studies.</p></div>
<div class="col"><div class="card" style="margin-bottom:22px"><div class="big">{pc(INS['expiry_with_nearby_stockout_share'])}</div><div class="cap">of expiries happened while a facility <b>within 15 km had run out of the same medicine</b>.</div></div>
<div class="card" style="margin-bottom:22px"><div class="big a">{pc(INS['facility_months_expiry_and_stockout_share'])}</div><div class="cap">of facility-months with an expiry also had <b>another medicine out of stock</b>.</div></div>
<div class="card"><div class="big r">{pc(INS['dispensing_understates_demand_by'])}</div><div class="cap">of demand is <b>missing from dispensing records</b> because shelves were empty.</div></div></div></div>
{foot(4)}</section>""")
    # 5 how it works
    s.append(f"""<section class="slide"><div class="kicker">The solution</div>
<h1>Pronta: a monthly plan for the state logistics unit.</h1>
<p class="lead">It works from the stock reports facilities already send, and a pharmacist stays in charge of every move.</p>
<div class="steps">
<div class="step"><div class="n">1</div><h2>Find</h2><p>Forecast each facility's use of each medicine. Project every batch forward to see what will expire unused and what will run out.</p><span class="arrow">&rarr;</span></div>
<div class="step"><div class="n">2</div><h2>Rank</h2><p>Match at-risk or excess stock to facilities within 30 km that can use it in time. Keep only moves worth 5x the courier cost.</p><span class="arrow">&rarr;</span></div>
<div class="step"><div class="n">3</div><h2>Explain</h2><p>Every move comes with a plain-language reason a pharmacist can check in seconds.</p><span class="arrow">&rarr;</span></div>
<div class="step"><div class="n">4</div><h2>Act</h2><p>Approve or reject. Send the move on WhatsApp or as a transfer note.</p><span class="arrow">&rarr;</span></div>
<div class="step"><div class="n">5</div><h2>Right-size orders</h2><p>Order to last until the following delivery plus 25%, counting only usable stock.</p></div>
</div><div class="card" style="margin-top:30px;border-left:6px solid #b45309"><p class="note" style="margin:0 0 6px">A real recommendation from the December 2026 plan</p><p style="margin:0;font-size:27px">&ldquo;{EXAMPLE}&rdquo;</p></div>{foot(5)}</section>""")
    # 6 model
    RV = S["real_validation"]
    grp = sorted(RV["by_group"], key=lambda g: -(g["avg3"] - g["pronta"]))
    short = {"N02BE": "Paracetamol-type analgesics", "R06": "Antihistamines", "R03": "Airway drugs (asthma)",
             "M01AE": "Ibuprofen-type", "M01AB": "Diclofenac-type",
             "N02BA": "Aspirin-type analgesics", "N05B": "Anxiolytics", "N05C": "Sedatives"}
    rmax = max(max(g["avg3"], g["pronta"]) for g in grp)
    rows = "".join(f'<div class="bpr" style="grid-template-columns:300px 1fr 170px;margin:10px 0"><span class="lbl" style="font-size:22px;color:#33433f">{short[g["code"]]}</span>'
                   f'<div><div class="track" style="height:16px"><i style="width:{100*g["avg3"]/rmax:.1f}%;background:#b9c0bd"></i></div>'
                   f'<div class="track" style="height:16px;margin-top:4px"><i style="width:{100*g["pronta"]/rmax:.1f}%"></i></div></div>'
                   f'<b style="font-size:23px">{pc(g["avg3"])} &rarr; <span style="color:{"#0f766e" if g["pronta"] <= g["avg3"] + 0.005 else "#b45309"}">{pc(g["pronta"])}</span></b></div>' for g in grp)
    s.append(f"""<section class="slide"><div class="kicker">The model, tested on real data</div>
<h1>On real pharmacy sales, a third less forecast error.</h1>
<div class="row" style="gap:50px"><div class="col" style="flex:0.9">
<p style="margin-top:0">We tested Pronta's forecasting on <b>real dispensing records</b>: 8 medicine groups from one pharmacy's point-of-sale system, 2014 to 2019. Each month, the model learned from the past only and forecast up to 3 months ahead: {RV['n_forecasts']} real forecasts.</p>
<div class="card" style="margin-top:20px"><div class="row" style="gap:20px">
<div class="col"><div class="big">{pc(RV['wape_pronta'])}</div><div class="cap">Pronta's error</div></div>
<div class="col"><div class="big" style="color:#8a9895">{pc(RV['wape_avg3'])}</div><div class="cap">3-month average, what store-keepers use</div></div></div>
<p class="cap" style="margin-top:18px"><b>{pc(RV['improvement_vs_avg3'])} less error.</b> The gains are biggest where demand swings with the seasons. For steady medicines the simple rule is fine, so Pronta keeps it there.</p></div>
<p class="note" style="margin-top:14px">Data: "Pharma sales data", Milan Zdravkovi&#263;, Kaggle (CC BY-NC 4.0).</p></div>
<div class="col" style="flex:1.15"><div class="card"><h2>Error by medicine group: 3-month average &rarr; Pronta</h2>{rows}<p class="note" style="margin:10px 0 0">Grey: 3-month average. Green: Pronta. Amber: the simple rule did better.</p></div></div></div>{foot(6)}</section>""")
    # 7 product
    s.append(f"""<section class="slide" style="padding-top:70px"><div class="kicker">The product</div>
<h1 style="font-size:54px;margin-bottom:22px">One screen a pharmacist can act on in minutes.</h1>
<div class="row" style="gap:40px"><div class="col" style="flex:2.3"><img class="shot" src="{img('transfers_crop.png')}"></div>
<div class="col"><div class="cause"><div class="n">1</div><div><h2>Ranked by value</h2><p>Highest-value moves first, each worth well above its courier cost.</p></div></div>
<div class="cause"><div class="n">2</div><div><h2>A reason for every move</h2><p>What expires when, who needs it, how far, what it saves.</p></div></div>
<div class="cause"><div class="n">3</div><div><h2>Approve, then send</h2><p>One tap to WhatsApp, or download transfer notes.</p></div></div>
<div class="cause"><div class="n">4</div><div><h2>Plus</h2><p>A network map, each facility's stock and forecast, and order quantities.</p></div></div></div></div>
{foot(7)}</section>""")
    # 8 impact
    s.append(f"""<section class="slide"><div class="kicker">Impact in our simulated test network</div>
<h1>Six months replayed: less waste, fewer stockouts, less spending.</h1>
<p class="lead" style="margin-bottom:30px">June to November 2026, run twice from the same stock, with the same patients, supplier shortfalls and unrequested deliveries. Only the decisions differ.</p>
<div class="row" style="gap:26px">
<div class="col card"><div class="big a">&minus;{pc(1-P['expired_value']/C0['expired_value'])}</div><div class="cap"><b>expired stock</b><br>{m(C0['expired_value'])} &rarr; {m(P['expired_value'])}</div></div>
<div class="col card"><div class="big r">&minus;{pc(1-P['stockout_days']/C0['stockout_days'])}</div><div class="cap"><b>stockout days</b><br>{C0['stockout_days']:,.0f} &rarr; {P['stockout_days']:,.0f}</div></div>
<div class="col card"><div class="big">+{(C0['unmet_units']-P['unmet_units'])/1000:,.0f}k</div><div class="cap"><b>patient requests met</b><br>demand met {pc(C0['service_level'])} &rarr; {pc(P['service_level'])}</div></div>
</div><div class="row" style="gap:26px;margin-top:26px">
<div class="col card"><div class="big">&minus;{pc(1-P['procured_value']/C0['procured_value'])}</div><div class="cap"><b>procurement spend</b><br>{m(C0['procured_value'],0)} &rarr; {m(P['procured_value'],0)}</div></div>
<div class="col card"><div class="big a">&minus;{C0['expired_kg']-P['expired_kg']:,.0f} kg</div><div class="cap"><b>pharmaceutical waste</b> to incinerate<br>{C0['expired_kg']:,.0f} kg &rarr; {P['expired_kg']:,.0f} kg</div></div>
<div class="col card"><div class="big" style="color:#33433f">{m(P['courier_cost'])}</div><div class="cap"><b>cost of the moves</b><br>{P['trips']:,.0f} courier trips, {P['courier_km']:,.0f} km</div></div>
</div><div class="src">Simulated network of 40 facilities. Estimates to validate in a pilot on real stock records.</div>{foot(8)}</section>""")
    # 9 levers
    row = lambda name, d, cls="": (f'<tr class="{cls}"><td>{name}</td><td class="n">{m(d["expired_value"])}</td><td class="n">{d["stockout_days"]:,.0f}</td>'
                                   f'<td class="n">{pc(d["service_level"])}</td><td class="n">{m(d["procured_value"],0)}</td></tr>')
    s.append(f"""<section class="slide"><div class="kicker">What drives it (simulated test)</div>
<h1>Better orders save money. Transfers stop the waste.</h1>
<div class="row" style="gap:50px"><div class="col" style="flex:1.4"><div class="card"><table><thead><tr><th>Scenario</th><th class="n">Expired</th><th class="n">Stockout days</th><th class="n">Demand met</th><th class="n">Procurement</th></tr></thead><tbody>
{row('Current practice', C0)}{row('Pronta: better orders only', OO)}{row('Pronta: orders + transfers', P, 'hl')}{row('Pronta with forecasts 30% noisier', NZ)}
</tbody></table></div></div>
<div class="col"><div class="callout" style="margin-bottom:26px"><b>Orders alone</b> cut procurement by about a fifth but leave expiry unchanged, because in our test network most expired stock arrives unrequested. <b>Transfers</b> rescue it.</div>
<div class="callout" style="margin-bottom:26px"><b>Robust:</b> with forecasts made 30% worse on purpose, the gains hold. The value comes from seeing the whole network, not from a perfect model.</div>
<div class="callout" style="background:#fdf2e3;border-color:#b45309;color:#5a3408"><b>Environmental trade-off:</b> {P['courier_km']:,.0f} km of short courier trips (about {P['courier_km']/P['trips']:.0f} km each) buy {C0['expired_kg']-P['expired_kg']:,.0f} kg less pharmaceutical waste and {m(C0['procured_value']-P['procured_value'],0)} of medicine that never had to be made or shipped.</div></div></div>{foot(9)}</section>""")
    # 10 scale
    k = 5  # 6 months x2, 40 -> 100 facilities
    s.append(f"""<section class="slide"><div class="kicker">Scale and sustainability</div>
<h1>Cheap to run, paid for many times over.</h1>
<div class="row" style="gap:50px"><div class="col"><div class="card"><h2>Per 100 facilities, per year</h2><table><tbody>
<tr><td>Procurement avoided</td><td class="n"><b>{m((C0['procured_value']-P['procured_value'])*k,0)}</b></td></tr>
<tr><td>Expired stock avoided</td><td class="n"><b>{m((C0['expired_value']-P['expired_value'])*k,0)}</b></td></tr>
<tr><td>Pharmaceutical waste avoided</td><td class="n"><b>{(C0['expired_kg']-P['expired_kg'])*k/1000:,.1f} tonnes</b></td></tr>
<tr><td>More patient requests met</td><td class="n"><b>{(C0['unmet_units']-P['unmet_units'])*k/1000:,.0f}k</b></td></tr>
<tr><td>Courier cost</td><td class="n"><b>{m(P['courier_cost']*k)}</b></td></tr></tbody></table>
<p class="note" style="margin-top:14px">Six-month results doubled and scaled from 40 to 100 facilities.</p></div></div>
<div class="col"><div class="cause"><div class="n">&#8358;</div><div><h2>About &#8358;{(C0['procured_value']-P['procured_value'])/P['courier_cost']:,.0f} saved per &#8358;1 of courier</h2><p>Moves are made only when worth at least 5x their cost.</p></div></div>
<div class="cause"><div class="n">B</div><div><h2>Buyer: the state</h2><p>State Ministry of Health and its logistics unit, or programme partners funding commodities.</p></div></div>
<div class="cause"><div class="n">L</div><div><h2>Light to run</h2><p>A static web app, no per-use AI cost, WhatsApp for facilities. Reads the stock reports already collected.</p></div></div></div></div>{foot(10)}</section>""")
    # 11 roadmap
    s.append(f"""<section class="slide"><div class="kicker">From prototype to pilot</div>
<h1>A three-month pilot in one LGA cluster.</h1>
<div class="row" style="gap:26px">
<div class="col phase"><span class="pill">Months 1 to 3</span><h2>Pilot</h2><p>12 facilities in Alimosho, Ikeja and Oshodi-Isolo with the state logistics unit, using existing stock reports.</p><p><b>Targets:</b> expired value &minus;50%, stockout days &minus;30%, demand met +5 points.</p></div>
<div class="col phase"><span class="pill">Months 4 to 9</span><h2>Integrate</h2><p>Read the state's logistics system or DHIS2 automatically. USSD and WhatsApp prompts for facilities without computers.</p></div>
<div class="col phase"><span class="pill">Year 2</span><h2>Scale</h2><p>Statewide, then other states. Add cold-chain routing and programme rules.</p></div></div>
<div class="card mt" style="margin-top:34px"><h2>Risks and how we handle them</h2><table><tbody>
<tr><td><b>Late or patchy stock reports</b></td><td>Forecasts fall back to recent averages; a pharmacist checks every move.</td></tr>
<tr><td><b>Rules on moving programme stock</b></td><td>Agree transfer rules with the state before the pilot.</td></tr>
<tr><td><b>Cold chain (oxytocin, insulin)</b></td><td>Flag cold-chain moves and require a cold box.</td></tr>
<tr><td><b>Staff ignore recommendations</b></td><td>Few, high-value moves with clear reasons, and a monthly naira-saved report.</td></tr></tbody></table></div>{foot(11)}</section>""")
    # 12 ask
    s.append(f"""<section class="slide ask"><div class="logo">{LOGO}Pronta</div><div class="kicker">Our ask</div>
<h1>Let us pilot Pronta with one state logistics unit.</h1>
<p class="lead" style="color:#cfe7e3">Every naira of medicine that expires on a shelf is a patient who went without, and waste that has to be burned. Pronta puts that stock where it is needed, and stops the buying that caused it.</p>
<div class="row" style="margin-top:60px"><div class="col"><p class="note" style="color:#9fd8ce">Live dashboard</p><div class="link">{TEAM['live_link']}</div></div>
<div class="col"><p class="note" style="color:#9fd8ce">Code, data and notebook</p><div class="link">{TEAM['repo_link']}</div></div></div>
<div class="team"><b>{TEAM['team_name']}</b>{' · '.join(TEAM['members'])}</div>
<div class="tags">#SDG12 · #10AlyticsHackathon2026</div></section>""")
    return s


def build():
    html = f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{''.join(slides())}</body></html>"
    path = os.path.join(DOCS, "deck.html")
    open(path, "w").write(html)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto("file://" + path); pg.wait_for_timeout(500)
        pg.pdf(path=os.path.join(DOCS, "Pronta_pitch_deck.pdf"), width="1920px", height="1080px", print_background=True)
        b.close()
    print("deck written")


if __name__ == "__main__":
    build()
