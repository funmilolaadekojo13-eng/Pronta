"""Build docs/Pronta_pitch_deck.pdf (v2): 12 slides, 16:9, same palette and type as v1.

v2 changes, after a source-by-source check of v1:
- Savings now separate what recurs (expired stock avoided) from what happens once
  (excess stock run down). v1 doubled a six-month procurement gap that was mostly
  a one-off stock drawdown, so the price and return were rebuilt on the recurring saving.
- Product example is a non-cold-chain move (oxytocin and insulin need 2-8 C).
- Every statistic carries its real scope (country, city, years, programme).
- New slides: SDG 12 and the case data; risks. Go-to-market now sits on the closing ask
  slide, and the positioning map was folded into the existing-solutions table, to keep
  within the 12-slide limit.
- Lagos's own logistics system (LHLMIS) added to existing solutions and the plan.

Usage: python scripts/build_deck.py   (needs Playwright + Chrome for the PDF step)
Environment overrides (optional): PRONTA_ROOT (repo root), PRONTA_OUT (output folder).
Numbers come from data/processed/*; team details from docs/team.json.
"""
import base64
import csv
import json
import os

ROOT = os.environ.get("PRONTA_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
OUT = os.environ.get("PRONTA_OUT") or DOCS
ASSETS = os.environ.get("PRONTA_ASSETS") or os.path.join(DOCS, "deck_assets")
PROC = os.path.join(ROOT, "data", "processed")

S = json.load(open(os.path.join(PROC, "summary.json")))
TEAM = json.load(open(os.path.join(DOCS, "team.json")))
SC = S["scenarios"]; C0 = SC["Current practice"]; P = SC["Pronta"]
RV = S["real_validation"]; ACC = S["accuracy"]
FAC = list(csv.DictReader(open(os.path.join(ROOT, "data", "raw", "facilities.csv"))))
MED = {r["item_id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data", "raw", "medicines.csv")))}
TR = sorted(csv.DictReader(open(os.path.join(PROC, "dec2026_transfers.csv"))), key=lambda r: -float(r["value_ngn"]))
SAV = {r["ftype"]: r for r in csv.DictReader(open(os.path.join(PROC, "saving_by_facility_type.csv")))}

NAVY = "#0F2B3D"; DEEP = "#13394F"; PETROL = "#1F6F78"; SEA = "#2E8C8C"; BLUE = "#3F6E99"
AQUA = "#9ADBD0"; BG = "#F3F7F8"; MIST = "#E3EDF2"; FOAM = "#DCEFEC"; MUTED = "#6E8794"; LINE = "#D6E3E8"
N = "&#8358;"
TOTAL = 12
ARR = '<span class="arr">&rarr;</span>'

# ---------------------------------------------------------------- figures
N_FAC = len(FAC)
N_LGA = len({f["lga"] for f in FAC})
EXP_CUT = 1 - P["expired_value"] / C0["expired_value"]
KG_CUT = 1 - P["expired_kg"] / C0["expired_kg"]
SO_CUT = 1 - P["stockout_days"] / C0["stockout_days"]
MORE_MET = C0["unmet_units"] - P["unmet_units"]

# What recurs: expired stock avoided, per facility per year (six-month replay x 2), by facility type.
EXP_AVOID_PHC = (float(SAV["PHC"]["expired_current"]) - float(SAV["PHC"]["expired_pronta"])) / float(SAV["PHC"]["facilities"]) * 2
EXP_AVOID_HOSP = (float(SAV["Secondary"]["expired_current"]) - float(SAV["Secondary"]["expired_pronta"])) / float(SAV["Secondary"]["facilities"]) * 2
COURIER_YR_FAC = P["courier_cost"] * 2 / N_FAC
KG_YR_FAC = (C0["expired_kg"] - P["expired_kg"]) * 2 / N_FAC
# What happens once: stock run down from the current-practice level (which is steady: about N258m in May and Nov 2026).
RELEASE_FAC = (C0["closing_stock_value"] - P["closing_stock_value"]) / N_FAC

PRICE_MO = 25000                  # proposed, per facility per month (PHC or hospital)
FEE_YR = PRICE_MO * 12
SETUP_FEE = 200000                # proposed one-time onboarding per facility, waived in the pilot
FX = 1358.09                      # NGN per USD, CBN NFEM volume-weighted close, 17 Nov 2026
LAGOS_PHC, LAGOS_HOSP = 325, 34   # Lagos Commissioner for Health, May 2026
LAGOS = LAGOS_PHC + LAGOS_HOSP
FUNCTIONAL_PHC = 14000            # NPHCDA Q1 2026 briefing: about 14,000 PHCs (53%) functional
PILOT = 12

RET_PHC = (EXP_AVOID_PHC - COURIER_YR_FAC) / FEE_YR
RET_HOSP = (EXP_AVOID_HOSP - COURIER_YR_FAC) / FEE_YR
LAGOS_REV = FEE_YR * LAGOS
LAGOS_EXP_AVOID = EXP_AVOID_PHC * LAGOS_PHC + EXP_AVOID_HOSP * LAGOS_HOSP
LAGOS_KG = KG_YR_FAC * LAGOS
LAGOS_RELEASE = RELEASE_FAC * LAGOS
TAM = FUNCTIONAL_PHC * FEE_YR

WINS_AVG3 = sum(1 for g in RV["by_group"] if g["pronta"] < g["avg3"])
N_GROUPS = len(RV["by_group"])

N_MOVES = len(TR)
MOVED = sum(float(t["value_ngn"]) for t in TR)
COURIER_DEC = sum(float(t["trip_cost_ngn"]) for t in TR)
COLD_MOVES = sum(1 for t in TR if MED[t["item"]]["cold_chain"] == "True")

# The case dataset (10Alytics Global Hackathon 2026, synthetic): 2024 averages. Nigeria = mean of its
# 4 regions; "average" = mean of the 32 country means. Health spend from fact_health_performance.csv,
# beds from the same table.
# Read from scripts/case_analysis.py's output (population-weighted country values) so the deck and the report agree.
_CF = json.load(open(os.path.join(PROC, "case_findings.json")))["nigeria"]
CASE_NG_SPEND, CASE_AVG_SPEND = _CF["Health spending"]["nigeria"], _CF["Health spending"]["avg32"]
CASE_NG_BEDS, CASE_AVG_BEDS = _CF["Hospital beds"]["nigeria"], _CF["Hospital beds"]["avg32"]


def m(x, d=1):
    return f"{N}{x/1e6:,.{d}f}m"


def pc(x):
    return f"{round(x*100)}%"


def img(name):
    with open(os.path.join(ASSETS, name), "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def ensure_card(name="move_card_t038_v2.png", src_name="Mushin PHC 2", dst_name="Kosofe Secondary 1", item_value="0", lga="Mushin"):
    """Screenshot the example move card from the dashboard in app/, if it is not already in deck_assets."""
    path = os.path.join(ASSETS, name)
    if os.path.exists(path):
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1180, "height": 1400}, device_scale_factor=2)
        pg.goto("file://" + os.path.join(ROOT, "app", "index.html")); pg.wait_for_timeout(400)
        pg.click("button[data-tab=transfers]"); pg.wait_for_timeout(200)
        pg.select_option("select[data-tf=item]", item_value); pg.wait_for_timeout(150)
        pg.select_option("select[data-tf=lga]", lga); pg.wait_for_timeout(250)
        pg.locator(".tcard").filter(has_text=src_name).filter(has_text=dst_name).first.screenshot(path=path)
        b.close()


def network_svg(w=760, h=600, lines=40):
    lats = [float(f["lat"]) for f in FAC]; lons = [float(f["lon"]) for f in FAC]
    x0, x1, y0, y1 = min(lons), max(lons), min(lats), max(lats)
    pad = 40
    s_ = min((w - 2 * pad) / (x1 - x0), (h - 2 * pad) / (y1 - y0))
    px = lambda lo: pad + (lo - x0) * s_ + ((w - 2 * pad) - (x1 - x0) * s_) / 2
    py = lambda la: h - pad - (la - y0) * s_ - ((h - 2 * pad) - (y1 - y0) * s_) / 2
    idx = {f["facility_id"]: f for f in FAC}
    out = f'<svg viewBox="0 0 {w} {h}" width="100%">'
    chosen, seen = [], set()
    for f in FAC:                     # each facility's highest-value move, so every dot is joined
        fid = f["facility_id"]
        best = next((t for t in TR if fid in (t["src"], t["dst"])), None)
        if best is not None and best["id"] not in seen:
            chosen.append(best); seen.add(best["id"])
    for t in TR:                      # then the biggest remaining moves
        if len(chosen) >= lines:
            break
        if t["id"] not in seen:
            chosen.append(t); seen.add(t["id"])
    for t in chosen:
        a, b = idx[t["src"]], idx[t["dst"]]
        out += (f'<line x1="{px(float(a["lon"])):.1f}" y1="{py(float(a["lat"])):.1f}" x2="{px(float(b["lon"])):.1f}" '
                f'y2="{py(float(b["lat"])):.1f}" stroke="{AQUA}" stroke-width="2.4" stroke-dasharray="7 6" stroke-opacity=".9"/>')
    for f in FAC:
        r = 10 if f["ftype"] == "Secondary" else 6.5
        out += f'<circle cx="{px(float(f["lon"])):.1f}" cy="{py(float(f["lat"])):.1f}" r="{r}" fill="#fff"/>'
    out += "</svg>"
    return out


CSS = f"""
@page{{size:1920px 1080px;margin:0}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:Caladea,Cambria,Georgia,serif;color:{NAVY};-webkit-font-smoothing:antialiased}}
.slide{{width:1920px;height:1080px;padding:84px 112px 100px;position:relative;overflow:hidden;page-break-after:always;background:{BG}}}
.slide:last-child{{page-break-after:auto}}
.hero{{color:#fff;background:radial-gradient(circle at 85% 18%,rgba(154,219,208,.22),rgba(154,219,208,0) 38%),radial-gradient(circle at 10% 110%,rgba(63,110,153,.45),rgba(63,110,153,0) 40%),linear-gradient(135deg,#0D2636 0%,#123B50 55%,#1B6470 100%)}}
.k{{font-family:"DM Sans",sans-serif;font-size:20px;font-weight:700;letter-spacing:.2em;text-transform:uppercase;color:{PETROL};margin-bottom:24px}}
.hero .k{{color:{AQUA}}}
h1{{font-size:74px;line-height:1.06;letter-spacing:-.01em;margin:0 0 20px;font-weight:700;max-width:1680px;color:{NAVY}}}
.hero h1{{color:#fff}}
h2{{font-size:31px;margin:0 0 8px;font-weight:700;letter-spacing:-.01em}}
p{{font-size:27px;line-height:1.42;color:#3E5663;margin:0}}
.hero p{{color:#DCEBEF}}
.lead{{font-size:31px;color:#244252;max-width:1550px}}
.hero .lead{{color:#fff}}
.brand{{position:absolute;left:112px;bottom:56px;display:flex;gap:9px}}
.brand i{{width:18px;height:18px;border-radius:50%;display:block}}
.pg{{font-family:"DM Sans",sans-serif;position:absolute;right:112px;bottom:52px;font-size:18px;color:{MUTED};letter-spacing:.12em;font-weight:500}}
.hero .pg{{color:rgba(255,255,255,.7)}}
.src{{font-family:"DM Sans",sans-serif;position:absolute;left:230px;right:330px;bottom:48px;font-size:16px;color:{MUTED};line-height:1.35}}
.hero .src{{color:rgba(255,255,255,.66)}}
.tn{{color:{NAVY}}}.tp{{color:{PETROL}}}.tb{{color:{BLUE}}}.ta{{color:{AQUA}}}.ts{{color:{SEA}}}
.row{{display:flex;gap:28px}}.col{{flex:1;min-width:0}}
.card{{border-radius:22px;padding:30px 32px}}
.c-d{{background:{DEEP};color:#fff}}.c-d p{{color:#D5E4EA}}.c-d .lbl{{color:{AQUA}}}
.c-p{{background:{PETROL};color:#fff}}.c-p p{{color:#E0F1F1}}.c-p .lbl{{color:#CDEFEA}}
.c-m{{background:{MIST};color:{NAVY}}}.c-m .lbl{{color:{BLUE}}}
.c-f{{background:{FOAM};color:{NAVY}}}.c-f .lbl{{color:{PETROL}}}
.c-w{{background:#fff;color:{NAVY};box-shadow:0 12px 34px rgba(15,43,61,.07);border:1px solid #E2EBEF}}
.big{{font-size:84px;font-weight:700;letter-spacing:-.01em;line-height:1}}
.mid{{font-size:56px;font-weight:700;letter-spacing:-.01em;line-height:1}}
.lbl{{font-family:"DM Sans",sans-serif;font-size:19px;font-weight:700;letter-spacing:.12em;text-transform:uppercase}}
.cap{{font-size:24px;line-height:1.35;margin-top:12px}}
.dash{{flex:0 0 60px;border-top:3px dashed {SEA};margin-top:46px;opacity:.8}}
.tbl{{border-radius:22px;overflow:hidden;background:#fff;box-shadow:0 12px 34px rgba(15,43,61,.07);border:1px solid #E2EBEF}}
table{{border-collapse:collapse;width:100%;font-size:25px}}
th{{font-family:"DM Sans",sans-serif;text-align:left;color:{PETROL};font-weight:700;font-size:21px;letter-spacing:.1em;text-transform:uppercase;padding:18px 26px;background:{FOAM}}}
td{{padding:16px 26px;border-top:1px solid #E2EBEF;color:#3E5663;vertical-align:top}}
.cmp td{{padding:13px 24px;font-size:22px;line-height:1.3}}
.cmp th{{padding:14px 24px;font-size:19px}}
.cmp td:last-child{{color:{PETROL};font-weight:700}}
td:first-child{{color:{NAVY};font-weight:600}}
.risk td{{padding:15px 26px;font-size:24px;line-height:1.32}}
.quote{{font-style:italic}}
.shot{{border-radius:18px;width:100%;display:block;box-shadow:0 0 0 1px #DCE6EA,0 28px 64px rgba(15,43,61,.14)}}
.circle{{border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}}
.tag{{font-family:"DM Sans",sans-serif;display:inline-block;border-radius:999px;padding:10px 22px;font-size:21px;font-weight:600}}
.note{{font-family:"DM Sans",sans-serif;font-size:18px;color:{MUTED}}}
.hero .note{{color:rgba(255,255,255,.72)}}
.bar{{height:66px;display:flex;align-items:center;justify-content:space-between;padding:0 30px;font-size:25px;font-weight:700;border-radius:999px}}
.tile{{border-radius:20px;padding:20px 24px}}
.tile .mid{{font-size:52px;margin-top:8px}}
.tile .cap{{font-size:21px;margin-top:8px;line-height:1.3}}
.sdg{{display:flex;gap:26px;align-items:center;padding:30px 30px}}
.arr{{font-family:Inter,"DM Sans",sans-serif;font-weight:600;font-size:.88em}}
"""


def frame(n, body, src="", hero=False):
    s = f'<div class="src">{src}</div>' if src else ""
    dots = ("#FFFFFF", AQUA, "#7FA7CC", SEA) if hero else (NAVY, PETROL, BLUE, AQUA)
    brand = '<div class="brand">' + "".join(f'<i style="background:{c}"></i>' for c in dots) + "</div>"
    return (f'<section class="slide{" hero" if hero else ""}">{body}{s}{brand}'
            f'<div class="pg">PRONTA &middot; {n:02d} / {TOTAL}</div></section>')


def slides():
    out = []
    names = "".join(f'<div style="margin-right:56px"><div style="font-size:28px;font-weight:700">{n}</div>'
                    + (f'<div class="note" style="margin-top:4px">{r}</div>' if r else "") + '</div>'
                    for n, r in zip(TEAM["members"], TEAM["roles"]))

    # 01 cover / hook (rules: team name and all member names on the title slide)
    out.append(frame(1, f"""
<div class="row" style="height:100%;gap:40px">
<div class="col" style="flex:1.3;display:flex;flex-direction:column">
<div class="k">10Alytics Global Hackathon 2026 &middot; SDG 12 &middot; Health track</div>
<div style="font-size:210px;font-weight:700;letter-spacing:-.02em;line-height:.95;margin:6px 0 34px">Pronta</div>
<p style="font-size:42px;line-height:1.28;color:#fff;max-width:1020px">In Nigerian public clinics, medicine <span class="ta">expires on one shelf</span> while the clinic down the road <span class="ta">has run out</span>.</p>
<p style="margin-top:24px;font-size:29px;max-width:960px">Pronta moves it before it expires, and right-sizes the next order.</p>
<div style="margin-top:auto;margin-bottom:24px"><div class="lbl ta" style="margin-bottom:14px;font-size:22px">Team <span style="color:#fff">{TEAM['team_name']}</span></div><div style="display:flex">{names}</div></div>
</div>
<div class="col" style="display:flex;align-items:center"><div style="background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);border-radius:30px;padding:24px;width:100%">{network_svg()}
<p class="note" style="text-align:center;margin-top:4px">{N_FAC} simulated facilities, {N_LGA} Lagos LGAs &middot; lines: December&rsquo;s recommended moves</p></div></div></div>""", hero=True))

    # 02 problem
    out.append(frame(2, f"""
<div class="k">The problem</div>
<h1>The medicine exists. It&rsquo;s on the wrong shelf.</h1>
<div class="row" style="margin-top:30px">
<div class="col card c-w" style="flex:1.3;border-left:10px solid {PETROL}"><div class="lbl tp">A Monday in Shomolu &middot; illustrative</div>
<p class="quote" style="font-size:31px;line-height:1.4;margin-top:16px;color:{NAVY}">A PHC pharmacy technician counts 450 packs of antimalarials that expire in February. Three kilometres away, the hospital ran out on Saturday. Its patients are sent to buy them at <b class="tp">{N}3,000 to {N}8,500 a pack</b>. Neither facility knows about the other.</p></div>
<div class="col" style="display:grid;grid-template-columns:1fr 1fr;gap:18px">
<div class="card c-m"><div class="lbl">Who</div><p class="cap">Pharmacy staff and store officers in 325 Lagos PHCs and 34 public hospitals</p></div>
<div class="card c-f"><div class="lbl">What</div><p class="cap">Stock expires in one place and runs out in another</p></div>
<div class="card c-f"><div class="lbl">Why it matters</div><p class="cap">Money burned, patients turned away, waste to incinerate</p></div>
<div class="card c-m"><div class="lbl">How today</div><p class="cap">Phone calls, WhatsApp, stock cards, paper requisitions</p></div></div></div>
<div class="row" style="margin-top:30px;gap:64px;align-items:baseline">
<div style="display:flex;align-items:baseline;gap:16px;flex:1.45"><span class="mid tp">85%</span><p>of medicines had a stockout, 50% were overstocked and 15% had expired stock, in the same 8 public hospitals and health centres (South Africa, 2021&ndash;22)</p></div>
<div style="display:flex;align-items:baseline;gap:16px;flex:1"><span class="mid tb">60%</span><p>of facilities surveyed in Jos, Nigeria, had no inventory control system</p></div></div>""",
        "Sources: BusinessDay, Nov 2026 (antimalarial pack prices); Lagos Commissioner for Health, May 2026 (facility counts); Mabizela et al., BMC Health Services Research 2023, KwaZulu-Natal (85%, 50%, 15%); Ngwuluka et al., Journal of Pharmacy and Bioresources, Jos (60%)."))

    # 03 SDG 12 and the case data
    def sdg(code, aim, text):
        return (f'<div class="card c-w sdg"><div style="flex:0 0 230px"><div class="mid tp" style="font-size:50px">{code}</div>'
                f'<div class="note" style="margin-top:6px;font-size:19px">{aim}</div></div><p style="font-size:26px;color:{NAVY};line-height:1.35">{text}</p></div>')
    out.append(frame(3, f"""
<div class="k">SDG 12 &middot; The case</div>
<h1>SDG 12 starts in the store room.</h1>
<div class="row" style="margin-top:40px;align-items:stretch;gap:32px">
<div class="col" style="flex:1.4;display:flex;flex-direction:column;gap:22px">
<div class="lbl tp">What SDG 12 asks &middot; what Pronta did in our simulation</div>
{sdg('12.5', 'Prevent waste', f'Expired stock down <b class="tp">{pc(EXP_CUT)}</b>: {m(C0["expired_value"])} {ARR} {m(P["expired_value"])} in six months')}
{sdg('12.4', 'Manage waste safely', f'Pharmaceutical waste to incinerate: <b class="tp">{C0["expired_kg"]:.0f} kg {ARR} {P["expired_kg"]:.0f} kg</b>')}
{sdg('12.7', 'Sustainable public buying', f'Orders sized to real use: stock held halves ({m(C0["closing_stock_value"], 0)} {ARR} {m(P["closing_stock_value"], 0)}) while stockout days fall {pc(SO_CUT)}')}
<p class="note">Simulated replay, June&ndash;November 2026, {N_FAC} fictional facilities in {N_LGA} Lagos LGAs</p></div>
<div class="col card c-d" style="flex:1;display:flex;flex-direction:column">
<div class="lbl">The case data, seen from Nigeria</div>
<div style="margin-top:22px"><span class="mid">${CASE_NG_SPEND:,.0f}</span><p class="cap">health spending per person in Nigeria&rsquo;s regions in 2024, against about ${round(CASE_AVG_SPEND, -1):,.0f} averaged across the 32 countries</p></div>
<div style="margin-top:24px"><span class="mid">{CASE_NG_BEDS:.2f}</span><p class="cap">hospital beds per 1,000 people, against {CASE_AVG_BEDS:.1f} on average</p></div>
<div style="margin-top:auto;border-top:1px solid rgba(255,255,255,.18);padding-top:20px"><p class="cap" style="margin-top:0"><b style="color:#fff">No medicine fields.</b> The case data tracks beds, staff, spending and outcomes, not medicines or stock. Pronta adds that layer, where every wasted naira counts.</p><p class="note" style="color:{AQUA};margin-top:10px">Our full case-data report: {TEAM['live_link']}/report</p></div></div></div>""",
        f"Case data: the synthetic dataset for the 10Alytics Global Hackathon 2026 (Nigeria = population-weighted mean of its 4 regions, 2024); not real-world evidence. Full analysis of the case data: {TEAM['live_link']}/report. Pronta figures: our simulated six-month replay. Targets: UN SDG 12."))

    # 04 insight / why now
    out.append(frame(4, f"""
<div class="k">Insight &middot; Why now</div>
<h1>Moving stock works. Finding the moves is hard.</h1>
<div class="row" style="margin-top:28px">
<div class="col card c-p" style="min-height:300px"><div class="big" style="font-size:104px">$1.27m</div><p class="cap" style="font-size:27px">of HIV programme products were <b style="color:#fff">retrieved or redistributed</b> once Nigeria reviewed its stock status reports every two months.</p><p class="note" style="color:#BFE2E1;margin-top:10px">Nov 2013 &ndash; Aug 2015 &middot; Itiola et al., Journal of Global Health Reports, 2019</p></div>
<div class="col card c-d" style="min-height:300px"><div class="big" style="font-size:104px">Informal</div><p class="cap" style="font-size:27px">is how stock moved between the 8 South African facilities where 85% of medicines ran out. The researchers called for <b style="color:#fff">a shared system that routes short-dated stock</b> to facilities that will use it.</p><p class="note" style="color:#A9C2CC;margin-top:10px">Mabizela et al., BMC Health Services Research, 2023</p></div></div>
<div class="row" style="margin-top:56px;align-items:flex-start">
<div class="col"><div class="lbl" style="color:{MUTED}">Before</div><p class="cap" style="color:{NAVY};font-size:28px">Paper stock cards and reports every two months. No shared view of who holds what.</p></div><div class="dash"></div>
<div class="col" style="flex:1.35"><div class="lbl tb">Change</div><p class="cap" style="color:{NAVY};font-size:28px">Lagos started weekly stock reports in 51 pilot facilities (Dec 2025) and is digitalising its hospitals and 300+ PHCs. More federal medicines are being pushed to PHCs.</p></div><div class="dash"></div>
<div class="col" style="flex:1.2"><div class="lbl tp">Now</div><p class="cap" style="color:{NAVY};font-size:28px">An antimalarial pack went from {N}1,200&ndash;3,800 (2024) to <b class="tp">{N}3,000&ndash;8,500</b> (2026). Every expired pack costs more.</p></div></div>""",
        "Sources: Itiola et al. 2019; Mabizela et al. 2023; Lagos Ministry of Health, Dec 2025 (LHLMIS weekly reporting); Nairametrics, Mar 2026 (digitalisation); NPHCDA Q1 2026 briefing via allAfrica (medicines pushed to PHCs); BusinessDay, Nov 2026 (prices)."))

    # 05 solution
    out.append(frame(5, f"""
<div class="k">The solution</div>
<h1>Move the medicine before it expires. Buy only what will be used.</h1>
<div class="row" style="margin-top:28px">
<div class="col card c-m"><div class="lbl">Problem</div><p class="cap" style="font-size:27px;color:{NAVY}">Stock expires here and runs out there. Orders are guesses.</p></div>
<div class="col card c-d" style="flex:1.45"><div class="lbl">Pronta</div><p class="cap" style="font-size:27px">Forecasts each facility&rsquo;s use, flags stock that will expire unused, and matches it to a facility within 30 km that needs it. A pharmacist at the LGA or state logistics unit approves every move.</p></div>
<div class="col card c-p"><div class="lbl">Outcome</div><p class="cap" style="font-size:27px">Less stock burned. Fewer stockouts. Smaller orders.</p></div></div>
<div class="tbl" style="margin-top:32px"><table><tr><th style="width:40%">Feature</th><th>Value</th></tr>
<tr><td>Demand forecast per facility and medicine</td><td>Know what each facility will really use, through seasonal swings</td></tr>
<tr><td>Expiry radar</td><td>See which batches will expire unused, months before they do</td></tr>
<tr><td>Transfer matching with a cost check</td><td>Move stock only when it is worth at least 5x the courier cost</td></tr>
<tr><td>Right-sized orders</td><td>Order what will be used before the next delivery, plus a 25% buffer</td></tr></table></div>"""))

    # 06 product
    def step(n, t, d, cls):
        return (f'<div class="col card {cls}"><div style="display:flex;align-items:center;gap:14px"><span class="circle" style="width:46px;height:46px;flex:0 0 46px;'
                f'background:rgba(255,255,255,.16);font-family:DM Sans,sans-serif;font-weight:700;font-size:22px">{n}</span><div class="lbl">{t}</div></div><p class="cap">{d}</p></div>')
    out.append(frame(6, f"""
<div class="k">The product</div>
<h1>One clear decision per card.</h1>
<p class="lead">Each month Pronta lists the moves worth making, highest value first. This card comes from the working demo, run on our simulated network in the planned pilot area.</p>
<img class="shot" src="{img('move_card_t038_v2.png')}" style="margin:24px auto 0;width:88%">
<div class="row" style="margin-top:24px;gap:24px">
{step(1, 'What and where', 'From which facility to which, how much, how far, and what it is worth against the courier cost', 'c-d')}
{step(2, 'Why', 'A plain sentence a pharmacist can check: when it expires, who runs short, how many days it covers', 'c-p')}
{step(3, 'Act', 'Approve or reject. Approved moves go out as a transfer note, or straight to WhatsApp', 'c-d')}</div>
<div class="row" style="margin-top:18px;gap:50px;align-items:flex-end">
<div><p style="font-size:26px;color:{NAVY}">December plan, {N_FAC} simulated facilities: <b>{N_MOVES} moves</b> &middot; <b class="tp">{m(MOVED)}</b> of stock put to use &middot; courier {m(COURIER_DEC)}</p>
<p class="note" style="margin-top:4px">{COLD_MOVES} of these are insulin or oxytocin, which must travel in a cold box.</p></div>
<p style="margin-left:auto;font-size:26px;white-space:nowrap"><span class="note">Working demo&ensp;</span><b class="tp">{TEAM['live_link']}</b></p></div>"""))

    # 07 existing solutions
    def tr_(name, kind, who, job, rel):
        return (f'<tr><td><div style="font-size:28px;font-weight:700">{name}</div><div class="note" style="margin-top:2px">{kind}</div></td>'
                f'<td>{who}</td><td>{job}</td><td>{rel}</td></tr>')
    tick = lambda t: f'<span class="tag" style="background:rgba(255,255,255,.12);color:#fff;margin:0 10px 10px 0;font-size:20px;padding:8px 20px">&#10003;&ensp;{t}</span>'
    out.append(frame(7, f"""
<div class="k">Existing solutions</div>
<h1>Good tools exist. Pronta adds the missing step.</h1>
<div class="tbl" style="margin-top:22px"><table class="cmp">
<tr><th style="width:16%">Solution</th><th style="width:24%">Built for</th><th style="width:30%">Main job</th><th>Where Pronta differs</th></tr>
{tr_('NHLMIS', 'National system', 'Five public programmes: HIV, malaria, family planning, TB, maternal and child health', 'Stock reports, orders and dashboards; about 30,000 facilities reporting', 'Adds per-facility forecasts and cost-checked moves between nearby facilities')}
{tr_('LHLMIS', 'Lagos State system', 'Lagos public facilities, run by the state logistics unit (LMCU); piloted from Dec 2025', 'Weekly stock, expiry and consumption reports with alerts, for HIV, malaria and family planning', 'Turns reports like these into ranked moves and order sizes')}
{tr_('mSupply', 'Stock software', 'Medicine stores; used in Nigeria since 2005', 'Stock management; sends stock to NHLMIS and pulls its orders', 'Reads stock data like this and adds the decision on top')}
{tr_('mPharma', 'Private platform', 'Pharmacies whose stock it manages', 'Owns their stock; forecasts and shares it across its network', 'Same idea for public clinics, without owning the stock')}
{tr_('Zipline', 'Delivery', '1,300+ facilities in Kaduna, Cross River and Bayelsa', 'Drone delivery of medicines, vaccines and blood', 'Pronta decides what to send; delivery partners carry it')}
</table>
<div style="background:{DEEP};color:#fff;padding:20px 24px;display:flex;align-items:center;gap:30px">
<div style="flex:0 0 16%"><div style="font-size:32px;font-weight:700">Pronta</div><div class="note" style="color:{AQUA}">Our solution</div></div>
<div style="flex:1">{tick('Built for public PHCs and hospitals')}{tick('Forecasts each facility&rsquo;s use')}{tick('Flags stock that will expire')}{tick('Recommends cost-checked moves')}{tick('Right-sizes orders')}{tick('Works from reports facilities already send')}</div></div></div>""",
        "Sources: Field Supply, TechNet-21 2021 (NHLMIS); Lagos Ministry of Health, Dec 2025 and Discover Lagos (LHLMIS); mSupply documentation and blog; Center for Global Development (mPharma); TechCabal, May 2026 (Zipline)."))

    # 08 validation
    def tile(cls, lbl, val, cap):
        return f'<div class="tile {cls}"><div class="lbl">{lbl}</div><div class="mid">{val}</div><p class="cap">{cap}</p></div>'
    out.append(frame(8, f"""
<div class="k">Validation</div>
<h1>What we have tested so far.</h1>
<p class="lead" style="margin-bottom:24px">No paying users yet. After 48 hours: one test on real sales data, one simulation, one working demo.</p>
<div class="row" style="gap:30px;align-items:stretch">
<div class="col" style="flex:1.4"><div class="card c-w" style="padding:22px 26px;height:100%"><div class="lbl tp">Real sales, one retail pharmacy &middot; paracetamol-type analgesics</div>
<img src="{img('real_forecast_cool.png')}" style="width:100%;display:block;margin-top:10px">
<p class="cap" style="color:{NAVY};margin-top:6px;font-size:22px">Shaded: the test period, forecast month by month without seeing the future. This seasonal group is one of Pronta&rsquo;s strongest. Across all {N_GROUPS} groups, error was <b class="tp">{RV['wape_pronta']*100:.1f}%</b> against {RV['wape_avg3']*100:.1f}% for a 3-month average ({RV['n_forecasts']} forecasts); Pronta beat the average in {WINS_AVG3} of {N_GROUPS} groups, mostly the seasonal ones. On our simulated Lagos network, error fell {pc(ACC['improvement'])} ({ACC['wape_ml']*100:.0f}% vs {ACC['wape_naive']*100:.0f}%).</p></div></div>
<div class="col" style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
{tile('c-d', 'Real data', f'&minus;{pc(RV["improvement_vs_avg3"])}', 'forecast error against a 3-month average')}
{tile('c-d', 'Real data', f'&minus;{pc(RV["improvement_vs_last_year"])}', f'against &ldquo;same month last year&rdquo; ({RV["wape_last_year"]*100:.1f}%)')}
{tile('c-p', 'Simulated', f'&minus;{pc(EXP_CUT)}', f'expired stock value, 6 months, {N_FAC} facilities')}
{tile('c-p', 'Simulated &middot; SDG 12', f'&minus;{pc(KG_CUT)}', f'pharmaceutical waste: {C0["expired_kg"]:.0f} kg {ARR} {P["expired_kg"]:.0f} kg')}
{tile('c-m', 'Simulated', f'&minus;{pc(SO_CUT)}', f'stockout days; demand met {pc(C0["service_level"])} {ARR} {pc(P["service_level"])}')}
{tile('c-f', 'Built', 'Working', 'demo, model, notebook and open code')}</div></div>""",
        f"Real data: &ldquo;Pharma sales data&rdquo;, M. Zdravkovi&#263;, Kaggle (CC BY-NC 4.0): one retail pharmacy, 2014&ndash;19, location not stated; not public-clinic data. Error is WAPE. Simulated: {N_FAC} fictional facilities in {N_LGA} Lagos LGAs, June&ndash;Nov 2026 replayed with and without Pronta, because facility stock data is not public. The pilot measures all of this on real Lagos data."))

    # 09 market
    out.append(frame(9, f"""
<div class="k">The market</div>
<h1>Start with Lagos. Built for every state.</h1>
<div class="row" style="margin-top:14px;align-items:center;gap:72px">
<div style="position:relative;width:620px;height:620px;flex:0 0 620px">
<div class="circle" style="position:absolute;inset:0;background:{MIST};justify-content:flex-start;padding-top:52px"><div class="lbl tb">TAM</div><div class="mid tb" style="margin-top:6px">14,000+</div></div>
<div class="circle" style="position:absolute;left:105px;top:184px;width:410px;height:410px;background:{PETROL};color:#fff;justify-content:flex-start;padding-top:50px"><div class="lbl" style="color:#CDEFEA">SAM</div><div class="mid" style="margin-top:6px">{LAGOS}</div></div>
<div class="circle" style="position:absolute;left:212px;top:382px;width:196px;height:196px;background:{DEEP};color:#fff"><div class="lbl ta" style="font-size:18px">SOM</div><div class="mid" style="font-size:56px;margin-top:4px">{PILOT}</div></div></div>
<div class="col">
<div style="margin-bottom:24px"><div class="lbl tb">TAM &middot; {N}{TAM/1e9:.1f}bn a year</div><p class="cap" style="color:{NAVY}">about 14,000 functional public PHCs in Nigeria (of more than 30,000), at {N}{FEE_YR/1e3:,.0f}k a year each</p></div>
<div style="margin-bottom:24px"><div class="lbl tp">SAM &middot; {N}{LAGOS_REV/1e6:,.0f}m a year</div><p class="cap" style="color:{NAVY}">{LAGOS} public facilities in Lagos: {LAGOS_PHC} PHCs and {LAGOS_HOSP} secondary and tertiary hospitals</p></div>
<div style="margin-bottom:28px"><div class="lbl tn">SOM &middot; {N}{PILOT*FEE_YR/1e6:.1f}m, then {N}{LAGOS_REV/1e6:,.0f}m</div><p class="cap" style="color:{NAVY}">the {PILOT} pilot facilities (Shomolu, Mushin, Kosofe) convert first; all {LAGOS} by year 2</p></div>
<div class="card c-w" style="padding:24px 28px"><p style="font-size:24px;color:{NAVY};line-height:1.38">If our simulated results held across Lagos: about <b class="tp">{N}{round(LAGOS_EXP_AVOID/1e7)*10:,.0f}m a year</b> of expired stock avoided and about <b class="tp">{LAGOS_KG/1000:.0f} tonnes</b> less pharmaceutical waste a year, plus about {N}{LAGOS_RELEASE/1e9:.1f}bn of excess stock freed once.</p><p class="note" style="margin-top:8px">Per facility a year: {m(EXP_AVOID_PHC, 2)} (PHC) or {m(EXP_AVOID_HOSP, 2)} (hospital) of expired stock avoided, {KG_YR_FAC:.0f} kg less waste; plus {m(RELEASE_FAC)} of stock freed once</p></div></div></div>""",
        f"Sources: NPHCDA Q1 2026 briefing via allAfrica (14,000 functional PHCs); NPHCDA Executive Director via Premium Times, Nov 2025 (30,000+ public PHCs); Lagos Commissioner for Health, May 2026 (325 PHCs, 34 hospitals). Revenue at our proposed {N}{FEE_YR/1e3:,.0f}k a year per facility; savings from our simulated replay."))

    # 10 business model
    def bench(v, t):
        return f'<div style="display:flex;gap:18px;align-items:baseline;margin-top:16px"><b style="font-size:30px;white-space:nowrap" class="tp">{v}</b><p style="font-size:23px;line-height:1.3">{t}</p></div>'
    out.append(frame(10, f"""
<div class="k">Business model</div>
<h1>The state pays for Pronta out of what it saves.</h1>
<div class="row" style="margin-top:26px;align-items:stretch">
<div class="col card c-d" style="flex:.95"><div class="lbl">Price (proposed)</div>
<div style="margin-top:18px"><span class="mid">{N}{PRICE_MO:,}</span><p class="cap" style="margin-top:6px">per facility per month, PHC or hospital &middot; about ${PRICE_MO/FX:,.0f}</p></div>
<p class="cap" style="margin-top:22px;color:{AQUA}">+ {N}{SETUP_FEE:,} one-time setup per facility (training, first stock count), waived in the pilot</p>
<p class="cap" style="margin-top:18px">Annual contract after a free 3-month pilot.</p></div>
<div class="col card c-w" style="flex:1.45"><div class="lbl tp">Why this price</div>
{bench(m((EXP_AVOID_PHC + EXP_AVOID_HOSP) / 2), f'of expired stock avoided per facility a year in our simulation ({m(EXP_AVOID_PHC, 2)} PHC, {m(EXP_AVOID_HOSP, 2)} hospital); the fee is about {pc(FEE_YR / ((EXP_AVOID_PHC + EXP_AVOID_HOSP) / 2))} of it')}
{bench('$16&ndash;25', f'per store per month: mSupply&rsquo;s optional support fee for its free stock app; our {N}{PRICE_MO/1e3:.0f}k (about ${PRICE_MO/FX:,.0f}) sits in that range')}
{bench(m(RELEASE_FAC), f'of excess stock freed per facility, once, in year 1 (simulated): more than {int(RELEASE_FAC // FEE_YR)} years of fees')}</div>
<div class="col card c-m" style="flex:.85"><div class="lbl">Who pays</div><p class="cap" style="font-size:25px">Lagos State Ministry of Health through its logistics unit (LMCU) and the PHC Board; programme partners that fund commodities.</p></div></div>
<div class="row" style="margin-top:24px;align-items:stretch">
<div class="col card c-w"><div class="big tp" style="font-size:92px">{min(RET_PHC, RET_HOSP):.1f}&ndash;{max(RET_PHC, RET_HOSP):.1f}&times;</div><p class="cap">return on the fee from expired stock avoided alone, after courier costs (simulated)</p></div>
<div class="col card c-w"><div class="big tn" style="font-size:92px">{N}{LAGOS_REV/1e6:,.0f}m</div><p class="cap">a year if all {LAGOS} Lagos public facilities subscribe (about ${LAGOS_REV/FX/1e3:,.0f}k), plus {N}{SETUP_FEE*LAGOS/1e6:,.0f}m one-time setup</p></div>
<div class="col card c-w"><div class="big tb" style="font-size:92px">{N}0</div><p class="cap">per-use AI cost: the forecast runs in Pronta&rsquo;s own pipeline, not on a paid API</p></div></div>""",
        f"Savings: our simulated six-month replay (Jun&ndash;Nov 2026), doubled. Only expired stock avoided is counted as recurring, net of courier; the one-off figure is the fall in stock held ({m(C0['closing_stock_value'], 0)} {ARR} {m(P['closing_stock_value'], 0)} across {N_FAC} facilities). mSupply pricing page (legacy mSupply; mSupply Mobile is free). CBN rate {N}1,358 per $ (17 Nov 2026). Prices are our proposal, to be tested in the pilot."))

    # 11 risks
    rk = lambda r, a: f'<tr><td>{r}</td><td>{a}</td></tr>'
    out.append(frame(11, f"""
<div class="k">Risks</div>
<h1>What could go wrong, and our plan.</h1>
<div class="tbl" style="margin-top:26px"><table class="risk"><tr><th style="width:42%">Risk</th><th>What we do</th></tr>
{rk('Cold chain: oxytocin and insulin must stay at 2&ndash;8 &deg;C', 'They move only in a cold box, and cold-box costs are added before they are recommended at scale')}
{rk('Moving programme medicines needs permission', 'Agree transfer rules with the state and programme partners before the pilot starts')}
{rk('Moves cross budgets: PHC Board, Health Service Commission, LASUTH', 'Every move produces a transfer note with its value, so each budget can be credited')}
{rk('Late or incomplete reports; some medicines are not in standard reports', 'Forecasts fall back to recent averages, the pilot starts with medicines facilities already report, and a pharmacist checks every move')}
{rk('Staff ignore the recommendations', 'A few high-value moves, each with a plain reason, plus a monthly &ldquo;naira saved&rdquo; report')}
{rk('Simulated results may not hold', 'The pilot measures them on real Lagos data, against 12 similar facilities without Pronta')}</table></div>""",
        "Source: WHO, UNFPA and UNICEF joint statement, 2019 (oxytocin kept at 2&ndash;8 &deg;C in transport and storage)."))

    # 12 ask, with the go-to-market path
    def gtm(t, d):
        return (f'<div style="background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);border-radius:16px;padding:14px 18px">'
                f'<div class="lbl ta" style="font-size:17px">{t}</div><p style="font-size:21px;line-height:1.3;margin-top:6px">{d}</p></div>')
    def phase(when, t, d, c):
        return (f'<div style="flex:1;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);border-left:6px solid {c};border-radius:16px;padding:16px 22px">'
                f'<div class="lbl" style="font-size:17px;color:{c}">{when}</div><div style="font-size:30px;font-weight:700;margin-top:4px">{t}</div>'
                f'<p style="font-size:21px;line-height:1.3;margin-top:4px">{d}</p></div>')
    out.append(frame(12, f"""
<div class="k">The ask &middot; Go-to-market</div>
<h1>A 3-month pilot with Lagos State.</h1>
<p class="lead">12 facilities in Shomolu and two neighbouring LGAs, Mushin and Kosofe. Access to the stock reports they already send. One logistics officer&rsquo;s time each month.</p>
<div class="row" style="margin-top:34px;gap:44px;align-items:stretch">
<div class="col" style="flex:1.1">
<div class="lbl ta" style="margin-bottom:12px;font-size:17px">What the pilot will measure, against the same months last year and 12 similar facilities</div>
<div class="bar" style="height:56px;font-size:23px;background:{AQUA};color:{NAVY}"><span>Expired stock value</span><span>&minus;50%</span></div>
<div class="bar" style="height:56px;font-size:23px;margin-top:10px;background:#fff;color:{NAVY}"><span>Stockout days on tracer medicines</span><span>&minus;30%</span></div>
<div class="bar" style="height:56px;font-size:23px;margin-top:10px;background:#BFD5E8;color:{NAVY}"><span>Moves approved within 48 hours</span><span>80%</span></div>
<div class="lbl ta" style="margin:28px 0 12px;font-size:17px">Through the people who already move the stock</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
{gtm('Acquire', 'The Lagos logistics unit (LMCU), which runs LHLMIS, and the PHC Board')}
{gtm('Convert', 'Free 3-month pilot on the stock reports facilities already send')}
{gtm('Retain', 'A monthly &ldquo;naira saved&rdquo; report and WhatsApp notes')}
{gtm('Grow', 'All 359 Lagos facilities, then other states&rsquo; logistics units')}</div></div>
<div class="col" style="display:flex;flex-direction:column;gap:12px">
{phase('Months 1 to 3', 'Pilot', '12 facilities, monthly plans; insulin and oxytocin move only in a cold box', AQUA)}
{phase('Months 4 to 9', 'Integrate', 'Read LHLMIS weekly reports automatically once the state approves; cold-box costs built in; USSD and WhatsApp prompts', '#BFD5E8')}
{phase('Year 2', 'Scale', 'Statewide, then other states; programme transfer rules built in', '#FFFFFF')}</div></div>
<div class="row" style="margin-top:30px;gap:64px">
<div><div class="note">Working demo</div><div style="font-size:28px;font-weight:700;white-space:nowrap" class="ta">{TEAM['live_link']}</div></div>
<div><div class="note">Code, data and notebook</div><div style="font-size:28px;font-weight:700;white-space:nowrap">{TEAM['repo_link']}</div></div>
<div><div class="note">Team</div><div style="font-size:28px;font-weight:700;white-space:nowrap">{TEAM['team_name']}</div></div></div>""", hero=True))
    return out


def summary():
    rows = [
        ("expired stock cut", pc(EXP_CUT)), ("waste cut (kg)", pc(KG_CUT)), ("stockout days cut", pc(SO_CUT)),
        ("expired avoided / PHC / yr", m(EXP_AVOID_PHC, 3)), ("expired avoided / hospital / yr", m(EXP_AVOID_HOSP, 3)),
        ("courier / facility / yr", m(COURIER_YR_FAC, 3)), ("one-off release / facility", m(RELEASE_FAC, 3)),
        ("return PHC, hospital", f"{RET_PHC:.2f}, {RET_HOSP:.2f}"), ("Lagos revenue", m(LAGOS_REV)),
        ("Lagos expired avoided / yr", m(LAGOS_EXP_AVOID)), ("Lagos kg / yr", f"{LAGOS_KG:,.0f}"),
        ("Lagos one-off release", m(LAGOS_RELEASE)), ("TAM", m(TAM)), ("wins vs avg3", f"{WINS_AVG3}/{N_GROUPS}"),
        ("Dec plan", f"{N_MOVES} moves, {m(MOVED)}, courier {m(COURIER_DEC)}, cold {COLD_MOVES}"),
    ]
    for k, v in rows:
        print(f"{k:34s} {v}".replace("&#8358;", "N"))


def build():
    ensure_card()
    html = f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{''.join(slides())}</body></html>"
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "deck.html")
    open(path, "w").write(html)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto("file://" + path); pg.wait_for_timeout(600)
        pg.pdf(path=os.path.join(OUT, "Pronta_pitch_deck.pdf"), width="1920px", height="1080px", print_background=True)
        b.close()
    summary()
    print("deck written to", OUT)


if __name__ == "__main__":
    build()
