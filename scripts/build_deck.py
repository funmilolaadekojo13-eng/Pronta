"""Build docs/Pronta_pitch_deck.pdf: 12 slides, 16:9, following the
"How to Pitch" masterclass structure (Cover/Hook, Problem, Insight/Why now,
Solution, Product, Existing solutions, Positioning, Traction, Market,
Business model, Go-to-market, Ask), in one cool palette:
navy, petrol teal, sea green and soft blue on a pale blue-grey ground.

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

NAVY = "#0F2B3D"         # text, hero ground
DEEP = "#13394F"         # primary card
PETROL = "#1F6F78"       # secondary card, accent text
SEA = "#2E8C8C"          # chart line, highlights
BLUE = "#3F6E99"         # cool second hue (text)
AQUA = "#9ADBD0"         # accent on dark
BG = "#F3F7F8"           # slide ground
MIST = "#E3EDF2"         # blue tint card
FOAM = "#DCEFEC"         # aqua tint card
MUTED = "#6E8794"
LINE = "#D6E3E8"
N = "&#8358;"

# price, set against the simulated saving per facility type (scripts/price_check.py)
SAV = {r["ftype"]: float(r["saving_per_facility_year"])
       for r in csv.DictReader(open(os.path.join(ROOT, "data", "processed", "saving_by_facility_type.csv")))}
SAVE_PHC_YR, SAVE_HOSP_YR = SAV["PHC"], SAV["Secondary"]
PRICE_PHC_MO = 50000              # proposed, per PHC per month
PRICE_HOSP_MO = 150000            # proposed, per secondary/tertiary hospital per month
SETUP_FEE = 200000                # proposed one-time onboarding per facility, waived in the pilot
FX = 1358                         # NGN per USD, CBN NFEM close 17 Nov 2026
LAGOS_PHC, LAGOS_HOSP = 325, 34
LAGOS_FACILITIES = LAGOS_PHC + LAGOS_HOSP


def m(x, d=1):
    return f"{N}{x/1e6:,.{d}f}m"


def pc(x):
    return f"{round(x*100)}%"


def img(name):
    with open(os.path.join(DOCS, "deck_assets", name), "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


def make_chart():
    """Real-data chart for slide 9: N02BE monthly sales vs the two one-month-ahead forecasts."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib import font_manager
    import pandas as pd
    import sys
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from pronta.real_validation import load
    for d in ("/usr/share/fonts/truetype/crosextra",):
        for f in os.listdir(d):
            if f.startswith("Caladea"):
                font_manager.fontManager.addfont(os.path.join(d, f))
    plt.rcParams["font.family"] = "Caladea"
    df, _ = load(os.path.join(ROOT, "data", "real", "salesmonthly.csv"), os.path.join(ROOT, "data", "real", "salesdaily.csv"))
    df = df.set_index(pd.to_datetime(df["datum"]))
    act = df["N02BE"][df.index >= "2016-07-01"]
    bt = pd.read_csv(os.path.join(ROOT, "data", "processed", "real_data_forecast_backtest.csv"), parse_dates=["target"])
    bt = bt[(bt.series == "N02BE") & (bt.h == 0)].sort_values("target")
    fig, ax = plt.subplots(figsize=(10, 3.6), dpi=200)
    fig.patch.set_facecolor("white"); ax.set_facecolor("white")
    ax.plot(act.index, act.values, color=NAVY, lw=1.8, label="Actual sales")
    ax.plot(bt.target, bt.avg3, color="#9DB0BA", lw=1.8, ls=(0, (4, 3)), label="3-month average")
    ax.plot(bt.target, bt.pronta, color=SEA, lw=2.8, label="Pronta forecast")
    ax.axvspan(bt.target.min() - pd.Timedelta(days=15), bt.target.max() + pd.Timedelta(days=15), color="#E6F1F1", zorder=0, lw=0,
               label="Test period")
    for sp in ["top", "right", "left"]:
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(LINE)
    ax.tick_params(colors=MUTED, labelsize=11, length=0)
    ax.grid(axis="y", color="#EAF0F3", lw=1)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.set_ylabel("units sold per month", color=MUTED, fontsize=10)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False, fontsize=12, labelcolor=NAVY)
    fig.tight_layout()
    fig.savefig(os.path.join(DOCS, "deck_assets", "real_forecast_cool.png"), facecolor="white")
    plt.close(fig)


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
    for f in FAC:                     # each clinic's highest-value move, so every dot is joined
        fid = f["facility_id"]
        best = next((t for t in TR if fid in (t["src"], t["dst"])), None)
        if best is not None and best["id"] not in seen:
            chosen.append(best); seen.add(best["id"])
    for t in TR:                      # then the biggest remaining moves
        if len(chosen) >= lines:
            break
        if t["id"] not in seen:
            chosen.append(t); seen.add(t["id"])
    for k, t in enumerate(chosen):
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
.cmp td{{padding:18px 26px;font-size:24px;line-height:1.32}}
.cmp td:last-child{{color:{PETROL};font-weight:700}}
td:first-child{{color:{NAVY};font-weight:600}}
.quote{{font-style:italic}}
.shot{{border-radius:18px;width:100%;display:block;box-shadow:0 0 0 1px #DCE6EA,0 28px 64px rgba(15,43,61,.14)}}
.circle{{border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}}
.tag{{font-family:"DM Sans",sans-serif;display:inline-block;border-radius:999px;padding:10px 22px;font-size:21px;font-weight:600}}
.note{{font-family:"DM Sans",sans-serif;font-size:18px;color:{MUTED}}}
.hero .note{{color:rgba(255,255,255,.72)}}
.bar{{height:66px;display:flex;align-items:center;justify-content:space-between;padding:0 30px;font-size:25px;font-weight:700;border-radius:999px}}
.grp{{border-radius:22px;padding:26px 28px;display:flex;flex-direction:column;gap:14px}}
.item{{background:#fff;border-radius:16px;padding:16px 20px;border:1px solid #E2EBEF}}
.item b{{font-size:24px;color:{NAVY}}}
.item span{{display:block;font-size:20px;line-height:1.32;color:#3E5663;margin-top:4px}}
"""


def frame(n, body, src="", hero=False):
    s = f'<div class="src">{src}</div>' if src else ""
    dots = ("#FFFFFF", AQUA, "#7FA7CC", SEA) if hero else (NAVY, PETROL, BLUE, AQUA)
    brand = '<div class="brand">' + "".join(f'<i style="background:{c}"></i>' for c in dots) + "</div>"
    return (f'<section class="slide{" hero" if hero else ""}">{body}{s}{brand}'
            f'<div class="pg">PRONTA &middot; {n:02d} / 12</div></section>')


def slides():
    out = []
    names = "".join(f'<div style="margin-right:56px"><div style="font-size:28px;font-weight:700">{n}</div>'
                    f'<div class="note" style="margin-top:4px">{r}</div></div>'
                    for n, r in zip(TEAM["members"], TEAM["roles"]))

    # 01 cover / hook (rules: team name and all member names on the title slide)
    out.append(frame(1, f"""
<div class="row" style="height:100%;gap:40px">
<div class="col" style="flex:1.3;display:flex;flex-direction:column">
<div class="k">10Alytics Global Hackathon 2026 &middot; SDG 12 &middot; Health track</div>
<div style="font-size:210px;font-weight:700;letter-spacing:-.02em;line-height:.95;margin:6px 0 34px">Pronta</div>
<p style="font-size:42px;line-height:1.28;color:#fff;max-width:1020px">In Nigerian public clinics, medicine <span class="ta">expires on one shelf</span> while the clinic down the road <span class="ta">has run out</span>.</p>
<p style="margin-top:24px;font-size:29px;max-width:960px">Pronta moves it before it expires, and stops the buying that caused it.</p>
<div style="margin-top:auto;margin-bottom:24px"><div class="lbl ta" style="margin-bottom:14px;font-size:22px">Team <span style="color:#fff">{TEAM['team_name']}</span></div><div style="display:flex">{names}</div></div>
</div>
<div class="col" style="display:flex;align-items:center"><div style="background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);border-radius:30px;padding:24px;width:100%">{network_svg()}
<p class="note" style="text-align:center;margin-top:4px">40 test clinics in Lagos &middot; dashed lines: December&rsquo;s recommended moves</p></div></div></div>""", hero=True))

    # 02 problem
    out.append(frame(2, f"""
<div class="k">The problem</div>
<h1>The medicine exists. It&rsquo;s on the wrong shelf.</h1>
<div class="row" style="margin-top:30px">
<div class="col card c-w" style="flex:1.3;border-left:10px solid {PETROL}"><div class="lbl tp">A Monday in Shomolu &middot; illustrative</div>
<p class="quote" style="font-size:31px;line-height:1.4;margin-top:16px;color:{NAVY}">&ldquo;A PHC pharmacist counts 450 packs of antimalarials that expire in February. Three kilometres away, the hospital ran out on Saturday. Its patients are sent to buy them at <b class="tp">{N}3,000 to {N}8,500 a pack</b>. Neither facility knows about the other.&rdquo;</p></div>
<div class="col" style="display:grid;grid-template-columns:1fr 1fr;gap:18px">
<div class="card c-m"><div class="lbl">Who</div><p class="cap">Pharmacists and store officers in 325 Lagos PHCs and 34 public hospitals</p></div>
<div class="card c-f"><div class="lbl">What</div><p class="cap">Stock expires in one place and runs out in another</p></div>
<div class="card c-f"><div class="lbl">Why it matters</div><p class="cap">Money burned, patients turned away, waste to incinerate</p></div>
<div class="card c-m"><div class="lbl">How today</div><p class="cap">Phone calls, WhatsApp, stock cards, paper requisitions</p></div></div></div>
<div class="row" style="margin-top:30px;gap:70px;align-items:baseline">
<div style="display:flex;align-items:baseline;gap:16px"><span class="mid tp">85%</span><p>of medicines had a stockout and 50% were overstocked,<br>in the same 8 public facilities</p></div>
<div style="display:flex;align-items:baseline;gap:16px"><span class="mid tb">60%</span><p>of Nigerian facilities surveyed had<br>no inventory control system</p></div></div>""",
        "Sources: BusinessDay, Nov 2026 (antimalarial pack prices); Lagos Commissioner for Health, 2026 (facility counts); BMC Health Services Research 2023, South Africa (85%, 50%); University of Jos survey, J. Pharmacy and Bioresources (60%)."))

    # 03 insight / why now
    out.append(frame(3, f"""
<div class="k">Insight &middot; Why now</div>
<h1>It&rsquo;s a distribution problem, not a supply problem.</h1>
<div class="row" style="margin-top:28px">
<div class="col card c-d" style="min-height:300px"><div class="big" style="font-size:110px">{pc(INS['expiry_with_nearby_stockout_share'])}</div><p class="cap" style="font-size:27px">of expiries happened while a facility <b style="color:#fff">within 15 km had run out</b> of the same medicine.</p><p class="note" style="color:#A9C2CC;margin-top:10px">Our simulated test network: 40 facilities, 24 months</p></div>
<div class="col card c-p" style="min-height:300px"><div class="big" style="font-size:110px">$1.27m</div><p class="cap" style="font-size:27px">of medicines were <b style="color:#fff">retrieved or redistributed</b> once Nigeria reviewed stock reports regularly.</p><p class="note" style="color:#BFE2E1;margin-top:10px">Nigeria HIV programme, Journal of Global Health Reports</p></div></div>
<div class="row" style="margin-top:64px;align-items:flex-start">
<div class="col"><div class="lbl" style="color:{MUTED}">Before</div><p class="cap" style="color:{NAVY};font-size:29px">Paper stock cards. No shared view of who holds what.</p></div><div class="dash"></div>
<div class="col" style="flex:1.3"><div class="lbl tb">Change</div><p class="cap" style="color:{NAVY};font-size:29px">Lagos is digitalising its general and teaching hospitals and 300+ PHCs. Government is sending more essential medicines to PHCs.</p></div><div class="dash"></div>
<div class="col" style="flex:1.2"><div class="lbl tp">Now</div><p class="cap" style="color:{NAVY};font-size:29px">An antimalarial pack went from {N}1,200&ndash;3,800 (2024) to <b class="tp">{N}3,000&ndash;8,500</b> (2026). Every expired pack costs more.</p></div></div>""",
        "Sources: Nairametrics, Mar 2026 (Lagos digitalisation); NPHCDA Q1 2026 briefing via allAfrica (medicines to PHCs); BusinessDay, Nov 2026 (prices)."))

    # 04 solution
    out.append(frame(4, f"""
<div class="k">The solution</div>
<h1>Move the medicine before it expires. Buy only what will be used.</h1>
<div class="row" style="margin-top:28px">
<div class="col card c-m"><div class="lbl">Problem</div><p class="cap" style="font-size:27px;color:{NAVY}">Stock expires here and runs out there. Orders are guesses.</p></div>
<div class="col card c-d" style="flex:1.45"><div class="lbl">Pronta</div><p class="cap" style="font-size:27px">Forecasts each clinic&rsquo;s use, flags stock that will expire unused, and matches it to a clinic within 30 km that needs it. A pharmacist approves every move.</p></div>
<div class="col card c-p"><div class="lbl">Outcome</div><p class="cap" style="font-size:27px">Less stock burned. Fewer stockouts. Smaller orders.</p></div></div>
<div class="tbl" style="margin-top:32px"><table><tr><th style="width:40%">Feature</th><th>Value</th></tr>
<tr><td>Demand forecast per clinic and medicine</td><td>Know what each clinic will really use, including the rainy-season rise</td></tr>
<tr><td>Expiry radar</td><td>See which batches will expire unused, months before they do</td></tr>
<tr><td>Transfer matching with a cost check</td><td>Move stock only when it is worth 5x the courier cost</td></tr>
<tr><td>Right-sized orders</td><td>Stop buying what will sit on the shelf</td></tr></table></div>"""))

    # 05 product
    n_moves = len(TR); moved = sum(float(t["value_ngn"]) for t in TR); courier = sum(float(t["trip_cost_ngn"]) for t in TR)
    def step(n, t, d, cls):
        return (f'<div class="col card {cls}"><div style="display:flex;align-items:center;gap:14px"><span class="circle" style="width:46px;height:46px;flex:0 0 46px;'
                f'background:rgba(255,255,255,.16);font-family:DM Sans,sans-serif;font-weight:700;font-size:22px">{n}</span><div class="lbl">{t}</div></div><p class="cap">{d}</p></div>')
    out.append(frame(5, f"""
<div class="k">The product</div>
<h1>One clear decision per card.</h1>
<p class="lead">Each month Pronta lists the moves worth making, highest value first. This one, from the pilot area, is straight from the live dashboard.</p>
<img class="shot" src="{img('move_card_cluster.png')}" style="margin-top:38px">
<div class="row" style="margin-top:40px;gap:24px">
{step(1, 'What and where', 'From which clinic to which, how much, how far, and what it is worth against the courier cost', 'c-d')}
{step(2, 'Why', 'A plain sentence a pharmacist can check: when it expires, who runs short, how many days it covers', 'c-p')}
{step(3, 'Act', 'Approve or reject. Approved moves go out as a transfer note, or straight to WhatsApp', 'c-d')}</div>
<div class="row" style="margin-top:30px;gap:60px;align-items:baseline">
<p style="font-size:27px;color:{NAVY}">December plan: <b>{n_moves} moves</b> &middot; <b class="tp">{m(moved)}</b> of stock put to use &middot; courier {m(courier)}</p>
<p style="margin-left:auto;font-size:27px"><span class="note">Live now&ensp;</span><b class="tp">{TEAM['live_link']}</b></p></div>"""))

    # 06 existing solutions
    def tr_(name, kind, who, job, rel):
        return (f'<tr><td><div style="font-size:30px;font-weight:700">{name}</div><div class="note" style="margin-top:2px">{kind}</div></td>'
                f'<td>{who}</td><td>{job}</td><td>{rel}</td></tr>')
    tick = lambda t: f'<span class="tag" style="background:rgba(255,255,255,.12);color:#fff;margin:0 10px 10px 0">&#10003;&ensp;{t}</span>'
    out.append(frame(6, f"""
<div class="k">Existing solutions</div>
<h1>Good tools exist. Pronta fills the gap.</h1>
<div class="tbl" style="margin-top:26px"><table class="cmp">
<tr><th style="width:17%">Solution</th><th style="width:22%">Built for</th><th style="width:30%">Main job</th><th>Where Pronta differs</th></tr>
{tr_('NHLMIS', 'Government system', 'Public programmes: HIV, malaria, family planning, TB, maternal and child health', 'National stock visibility and reporting', 'Pronta turns stock reports like these into moves and orders')}
{tr_('mPharma', 'Private platform', 'Pharmacies whose stock it manages', 'Owns their stock; forecasts and redistributes slow movers in its network', 'Same idea for public clinics, without owning the stock')}
{tr_('DrugStoc', 'Private platform', 'Licensed hospitals, pharmacies and clinics', 'Online procurement and distribution', 'Pronta cuts what a clinic needs to order, from any supplier')}
{tr_('Zipline', 'Delivery', 'Facilities in Kaduna, Cross River and Bayelsa', 'Drone delivery of medicines, vaccines and blood', 'Pronta decides what to send; delivery partners carry it')}
</table>
<div style="background:{DEEP};color:#fff;padding:24px 26px;display:flex;align-items:center;gap:30px">
<div style="flex:0 0 17%"><div style="font-size:34px;font-weight:700">Pronta</div><div class="note" style="color:{AQUA}">Our solution</div></div>
<div style="flex:1">{tick('Built for public PHCs and hospitals')}{tick('Forecasts each clinic&rsquo;s use')}{tick('Flags stock that will expire')}{tick('Recommends cost-checked moves')}{tick('Right-sizes orders')}{tick('Uses reports clinics already send')}</div></div></div>""",
        "Sources: UNFPA Nigeria 2018 and Field Supply, TechNet-21 2021 (NHLMIS); mPharma blog; Africa Business Heroes and TechCrunch 2021 (DrugStoc); Techpoint 2026 and Zipline newsroom 2025 (Zipline)."))

    # 07 positioning / where we fit
    def dot(x, y, label, anchor="start", hl=False):
        if hl:
            return (f'<circle cx="{x}" cy="{y}" r="42" fill="{SEA}" fill-opacity=".16"/><circle cx="{x}" cy="{y}" r="21" fill="{PETROL}"/>'
                    f'<text x="{x - 56}" y="{y + 11}" font-size="34" font-weight="700" fill="{PETROL}" text-anchor="end">{label}</text>')
        dx = 22 if anchor == "start" else -22
        return (f'<circle cx="{x}" cy="{y}" r="12" fill="#9DB0BA"/>'
                f'<text x="{x + dx}" y="{y + 8}" font-size="23" font-weight="600" fill="{NAVY}" text-anchor="{anchor}">{label}</text>')
    quad = (f'<svg viewBox="0 0 860 660" width="100%"><rect x="70" y="20" width="770" height="570" rx="22" fill="#fff" stroke="#E2EBEF"/>'
            f'<path d="M455 20 H818 a22 22 0 0 1 22 22 V305 H455 Z" fill="{FOAM}"/>'
            f'<line x1="455" y1="20" x2="455" y2="590" stroke="{LINE}" stroke-width="2" stroke-dasharray="6 6"/><line x1="70" y1="305" x2="840" y2="305" stroke="{LINE}" stroke-width="2" stroke-dasharray="6 6"/>'
            f'<text x="262" y="636" font-size="21" fill="{MUTED}" text-anchor="middle" font-weight="700" letter-spacing="2">PRIVATE PHARMACIES</text>'
            f'<text x="647" y="636" font-size="21" fill="{MUTED}" text-anchor="middle" font-weight="700" letter-spacing="2">PUBLIC CLINICS</text>'
            f'<text x="30" y="162" font-size="20" fill="{MUTED}" text-anchor="middle" font-weight="700" letter-spacing="2" transform="rotate(-90 30 162)">DECIDES MOVES</text>'
            f'<text x="30" y="448" font-size="20" fill="{MUTED}" text-anchor="middle" font-weight="700" letter-spacing="2" transform="rotate(-90 30 448)">SHOWS OR SUPPLIES</text>'
            + dot(150, 150, "mPharma") + dot(150, 450, "DrugStoc")
            + dot(520, 400, "NHLMIS") + dot(520, 500, "Zipline (delivers)")
            + dot(780, 140, "Pronta", hl=True) + "</svg>")
    out.append(frame(7, f"""
<div class="k">Where Pronta fits</div>
<h1>The decision layer public clinics are missing.</h1>
<div class="row" style="margin-top:18px;gap:56px;align-items:flex-start">
<div class="col" style="flex:1.1">{quad}</div>
<div class="col" style="display:flex;flex-direction:column;gap:18px">
<div class="card c-d"><div class="lbl">Builds on what exists</div><p class="cap">Reads the stock reports clinics already send. mSupply already swaps stock and orders with NHLMIS automatically, so the link is proven.</p></div>
<div class="card c-p"><div class="lbl">Proven in private</div><p class="cap">mPharma forecasts and moves slow stock across the pharmacies it runs. Pronta brings that to public clinics, without owning the stock.</p></div>
<div class="card c-f"><div class="lbl">Works with delivery</div><p class="cap">Dispatch riders carry moves in Lagos; drone networks such as Zipline can carry them where they fly.</p></div></div></div>""",
        "Sources: mSupply documentation, NHLMIS integration; mPharma blog (forecasting and redistribution); Techpoint, 2026 (Zipline). Map places each tool by its main focus."))

    # 08 traction
    out.append(frame(8, f"""
<div class="k">Traction</div>
<h1>Evidence, not potential.</h1>
<p class="lead" style="margin-bottom:28px">No paying users yet. Here is what we actually have after 48 hours.</p>
<div class="row" style="gap:36px;align-items:stretch">
<div class="col" style="flex:1.45"><div class="card c-w" style="padding:24px 26px"><div class="lbl tp">Real pharmacy sales &middot; paracetamol-type analgesics</div>
<img src="{img('real_forecast_cool.png')}" style="width:100%;display:block;margin-top:10px">
<p class="cap" style="color:{NAVY};margin-top:6px">Shaded: the test period, forecast month by month without seeing the future. Pronta follows the seasonal swing; the 3-month average lags a step behind. Error <b class="tp">{pc(RV['wape_pronta'])}</b> vs {pc(RV['wape_avg3'])} across all 8 groups, {RV['n_forecasts']} forecasts.</p></div></div>
<div class="col" style="display:grid;grid-template-columns:1fr 1fr;gap:18px">
<div class="card c-d"><div class="lbl">Real data</div><div class="big" style="margin-top:12px">&minus;{pc(RV['improvement_vs_avg3'])}</div><p class="cap">forecast error vs the 3-month average</p></div>
<div class="card c-p"><div class="lbl">Simulated</div><div class="big" style="margin-top:12px">&minus;{pc(1-P['expired_value']/C0['expired_value'])}</div><p class="cap">expired stock, 6 months, 40 facilities</p></div>
<div class="card c-m"><div class="lbl">Simulated</div><div class="big" style="margin-top:12px">&minus;{pc(1-P['stockout_days']/C0['stockout_days'])}</div><p class="cap">stockout days; demand met {pc(C0['service_level'])} &rarr; {pc(P['service_level'])}</p></div>
<div class="card c-f"><div class="lbl">Built</div><div class="big" style="margin-top:12px">Live</div><p class="cap">dashboard, model, notebook, open code</p></div></div></div>""",
        "Real data: &ldquo;Pharma sales data&rdquo;, M. Zdravkovi&#263;, Kaggle (CC BY-NC 4.0). Simulated: our test network of 40 fictional facilities in 10 Lagos LGAs, used because facility stock data is not public. The pilot measures it on real Lagos data."))

    # 09 market
    lagos_value = SAVE_PHC_YR * LAGOS_PHC + SAVE_HOSP_YR * LAGOS_HOSP
    out.append(frame(9, f"""
<div class="k">The market</div>
<h1>Start with Lagos. Built for every state.</h1>
<div class="row" style="margin-top:14px;align-items:center;gap:80px">
<div style="position:relative;width:640px;height:640px;flex:0 0 640px">
<div class="circle" style="position:absolute;inset:0;background:{MIST};justify-content:flex-start;padding-top:54px"><div class="lbl tb">TAM</div><div class="mid tb" style="margin-top:6px">30,000+</div></div>
<div class="circle" style="position:absolute;left:110px;top:190px;width:420px;height:420px;background:{PETROL};color:#fff;justify-content:flex-start;padding-top:52px"><div class="lbl" style="color:#CDEFEA">SAM</div><div class="mid" style="margin-top:6px">359</div></div>
<div class="circle" style="position:absolute;left:220px;top:392px;width:200px;height:200px;background:{DEEP};color:#fff"><div class="lbl ta" style="font-size:18px">SOM</div><div class="mid" style="font-size:58px;margin-top:4px">12</div></div></div>
<div class="col">
<div style="margin-bottom:30px"><div class="lbl tb">TAM &middot; 30,000+</div><p class="cap" style="color:{NAVY}">public primary health centres in Nigeria</p></div>
<div style="margin-bottom:30px"><div class="lbl tp">SAM &middot; 359</div><p class="cap" style="color:{NAVY}">public facilities in Lagos: 325 PHCs and 34 secondary and tertiary hospitals</p></div>
<div style="margin-bottom:36px"><div class="lbl tn">SOM &middot; 12</div><p class="cap" style="color:{NAVY}">facilities in a 3-month pilot (Shomolu, Mushin, Kosofe), then all 359</p></div>
<div class="card c-w"><p style="font-size:25px;color:{NAVY}">If our simulated results held across Lagos: about <b class="tp">{N}{lagos_value/1e9:.1f}bn a year</b> in procurement avoided.</p><p class="note" style="margin-top:8px">Simulated saving a year: {N}{SAVE_PHC_YR/1e6:,.1f}m per PHC &times; 325, plus {N}{SAVE_HOSP_YR/1e6:,.1f}m per hospital &times; 34</p></div></div></div>""",
        "Sources: NPHCDA Executive Director, Premium Times 2026 (30,000+ PHCs); Lagos Commissioner for Health via The Guardian and Vanguard, 2026 (325 PHCs, 34 hospitals)."))

    # 10 business model
    yr_phc, yr_hosp = PRICE_PHC_MO * 12, PRICE_HOSP_MO * 12
    arr = yr_phc * LAGOS_PHC + yr_hosp * LAGOS_HOSP
    r_phc, r_hosp = SAVE_PHC_YR / yr_phc, SAVE_HOSP_YR / yr_hosp
    def bench(v, t):
        return f'<div style="display:flex;gap:18px;align-items:baseline;margin-top:16px"><b style="font-size:30px;white-space:nowrap" class="tp">{v}</b><p style="font-size:23px;line-height:1.3">{t}</p></div>'
    out.append(frame(10, f"""
<div class="k">Business model</div>
<h1>The state pays for Pronta out of what it saves.</h1>
<div class="row" style="margin-top:26px;align-items:stretch">
<div class="col card c-d" style="flex:1.05"><div class="lbl">Price (proposed)</div>
<div style="margin-top:18px"><span class="mid">{N}{PRICE_PHC_MO:,}</span><p class="cap" style="margin-top:6px">per PHC per month &middot; about ${PRICE_PHC_MO/FX:,.0f}</p></div>
<div style="margin-top:20px"><span class="mid">{N}{PRICE_HOSP_MO:,}</span><p class="cap" style="margin-top:6px">per hospital per month &middot; about ${PRICE_HOSP_MO/FX:,.0f}</p></div>
<p class="cap" style="margin-top:20px;color:{AQUA}">+ {N}{SETUP_FEE:,} one-time setup per facility (training, first stock count), waived in the pilot</p></div>
<div class="col card c-w" style="flex:1.25"><div class="lbl tp">Why this price</div>
{bench(f'{N}30k&ndash;120k', 'a month: what Lagos clinics pay for health software in 2026')}
{bench('$16&ndash;25', 'per store per month: mSupply&rsquo;s support fee for stock software alone')}
{bench('Under 20%', f'of the simulated saving: a PHC saves about {N}{SAVE_PHC_YR/1e6:.1f}m a year, a hospital about {N}{SAVE_HOSP_YR/1e6:.1f}m')}</div>
<div class="col card c-m" style="flex:.9"><div class="lbl">Who pays, how often</div><p class="cap" style="font-size:25px">Lagos State Ministry of Health and PHC Board logistics unit; programme partners that fund commodities.</p><p class="cap" style="font-size:25px">Annual contract after a free 3-month pilot.</p></div></div>
<div class="row" style="margin-top:24px;align-items:stretch">
<div class="col card c-w"><div class="big tp" style="font-size:96px">{min(r_phc, r_hosp):.0f}&ndash;{max(r_phc, r_hosp):.0f}&times;</div><p class="cap">return on the fee in the simulation ({N}{SAVE_PHC_YR/1e6:.1f}m saved for {N}{yr_phc/1e3:,.0f}k per PHC; {N}{SAVE_HOSP_YR/1e6:.1f}m for {N}{yr_hosp/1e6:.1f}m per hospital)</p></div>
<div class="col card c-w"><div class="big tn" style="font-size:96px">{N}{arr/1e6:,.0f}m</div><p class="cap">a year if all 359 Lagos public facilities subscribe (about ${arr/FX/1e3:,.0f}k), plus {N}{SETUP_FEE*LAGOS_FACILITIES/1e6:,.0f}m one-time setup</p></div>
<div class="col card c-w"><div class="big tb" style="font-size:96px">{N}0</div><p class="cap">per-use AI cost: the forecast runs inside Pronta, not on a paid API</p></div></div>""",
        f"Sources: DokiTab listing on GoodFirms ({N}30,000 a month plan); Kolonell, 2026 (Lagos health SaaS {N}40,000&ndash;120,000 a month); mSupply pricing page; CBN rate {N}1,358 per $ (17 Nov 2026, TechEconomy). Savings: our simulated six-month replay, doubled to a year. Prices are our proposal, to be tested in the pilot."))

    # 11 go-to-market
    def bub(bg, fg, t, d, pc_="#3E5663"):
        return (f'<div class="circle" style="width:310px;height:310px;flex:0 0 310px;padding:34px;background:{bg};color:{fg}">'
                f'<div style="font-size:38px;font-weight:700">{t}</div><p style="font-size:22px;margin-top:10px;color:{pc_}">{d}</p></div>')
    out.append(frame(11, f"""
<div class="k">Go-to-market</div>
<h1 style="font-size:66px">Through the people who already move the stock.</h1>
<div class="row" style="margin-top:60px;align-items:center;gap:0">
{bub(DEEP, '#fff', 'Acquire', 'Lagos PHC Board and Ministry of Health logistics unit', '#D5E4EA')}<div class="dash" style="margin-top:0;flex:1"></div>
{bub(PETROL, '#fff', 'Convert', 'Free 3-month pilot: 12 facilities, existing stock reports', '#E0F1F1')}<div class="dash" style="margin-top:0;flex:1"></div>
{bub(FOAM, NAVY, 'Retain', 'A monthly &ldquo;naira saved&rdquo; report, and WhatsApp notes staff already use')}<div class="dash" style="margin-top:0;flex:1"></div>
{bub(MIST, NAVY, 'Grow', 'All 359 Lagos facilities, then other states with programme partners')}</div>
<div class="row" style="margin-top:64px;gap:22px">
<div class="col card c-w" style="border-top:8px solid {DEEP}"><div class="lbl tn">Months 1 to 3</div><h2 style="margin-top:10px">Pilot</h2><p class="cap">12 facilities, existing stock reports, monthly plans</p></div>
<div class="col card c-w" style="border-top:8px solid {PETROL}"><div class="lbl tp">Months 4 to 9</div><h2 style="margin-top:10px">Integrate</h2><p class="cap">Read NHLMIS or the state logistics system automatically; USSD and WhatsApp prompts</p></div>
<div class="col card c-w" style="border-top:8px solid {BLUE}"><div class="lbl tb">Year 2</div><h2 style="margin-top:10px">Scale</h2><p class="cap">Statewide, then other states; cold-chain routing and programme rules</p></div></div>"""))

    # 12 ask
    out.append(frame(12, f"""
<div class="k">The ask</div>
<h1>A 3-month pilot with Lagos State.</h1>
<p class="lead">12 facilities in Shomolu and its two nearest neighbours, Mushin and Kosofe. Access to the stock reports they already send. One logistics officer&rsquo;s time each month.</p>
<div style="margin-top:44px;max-width:1500px">
<div class="lbl ta" style="margin-bottom:14px">What the pilot will measure</div>
<div class="bar" style="width:100%;background:{AQUA};color:{NAVY}"><span>Expired stock value</span><span>&minus;50%</span></div>
<div class="bar" style="width:72%;margin-top:12px;background:#fff;color:{NAVY}"><span>Stockout days</span><span>&minus;30%</span></div>
<div class="bar" style="width:52%;margin-top:12px;background:#BFD5E8;color:{NAVY}"><span>Share of demand met</span><span>+5 points</span></div></div>
<div class="row" style="margin-top:64px;gap:70px">
<div><div class="note">Live dashboard</div><div style="font-size:30px;font-weight:700;white-space:nowrap" class="ta">{TEAM['live_link']}</div></div>
<div><div class="note">Code, data and notebook</div><div style="font-size:30px;font-weight:700;white-space:nowrap">{TEAM['repo_link']}</div></div>
<div><div class="note">Team</div><div style="font-size:30px;font-weight:700;white-space:nowrap">{TEAM['team_name']}</div></div></div>""", hero=True))
    return out


def build():
    make_chart()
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
