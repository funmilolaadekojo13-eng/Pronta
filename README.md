# Pronta: the right medicine, ready where it's needed

**10Alytics Global Hackathon 2026 · SDG 12 Responsible Consumption and Production · Health track**

Pronta helps a state or LGA logistics unit stop medicines expiring on one shelf while a clinic a few kilometres away runs out. Every month it forecasts each facility's use of each medicine, finds stock that will expire unused and facilities about to run short, recommends transfers worth well above their courier cost, explains each one in plain language for a pharmacist to approve, and right-sizes the next order.

- **Code and data:** https://github.com/funmilolaadekojo13-eng/Pronta
- **Live dashboard:** https://pronta-seven.vercel.app
- **Analysis notebook:** [`notebooks/pronta_analysis.ipynb`](notebooks/pronta_analysis.ipynb)
- **Pitch deck:** [`docs/Pronta_pitch_deck.pdf`](docs/)
- **Project proposal:** [`docs/proposal.md`](docs/proposal.md) · **Impact assessment:** [`docs/impact_assessment.md`](docs/impact_assessment.md)

> **About the data.** The forecast is validated on **real pharmacy dispensing data** (see below). Facility-level stock data for Lagos is not public, so the full system runs on a **simulated logistics information system (LMIS)**: 40 fictional facilities in 10 real Lagos LGAs, 18 essential medicines and 24 months (Dec 2024 to Nov 2026). The simulation reproduces the mechanisms reported in supply-chain studies (see [Sources](#sources)). The model sees only what a real LMIS records; true patient demand is used only to score results. All results are estimates to validate on real data in a pilot.

---

## Case data report (Health Track dataset)

**Report:** [pronta-seven.vercel.app/report](https://pronta-seven.vercel.app/report) · PDF: [`docs/Pronta_case_data_report.pdf`](docs/Pronta_case_data_report.pdf)

An evidence review of the hackathon's Health Track dataset (synthetic: 212 fictional regions in 32 countries, quarterly 2018 to 2024), written for the board as the brief asks: executive summary, charts on capacity, supply availability, wastage and procurement and environmental impact (each with the synthetic-data footer), method notes, and recommendations with caveats. Headlines:

- Emergency 4-hour performance fell from 79.7% before the pandemic to 63.0% in 2022 Q3 and was 70.5% in 2024 Q4; ICU occupancy and respiratory illness returned to normal.
- Elective waits rose from 9.5 to 17.8 weeks (2019 to 2021) in all 32 countries; the UK was still at 15.4 weeks in 2024 against an EU average of 11.5.
- Beds per 1,000 fell every year (3.42 to 3.22) while length of stay and 30-day readmissions (about 13%) never moved.
- Burnout peaked in 2022; vacancies rise with burnout (r = 0.58, 1,484 region-years).
- Among high-income countries, spending per person does not predict emergency flow (r = 0.02). The dataset has no medicine, stock, procurement or waste fields: the layer Pronta adds.

Reproduce: download the five Health Track CSVs into `data/case/` (not committed; they belong to the organisers), then run `python scripts/case_analysis.py` and `python scripts/case_report.py`. Every number is in `data/processed/case_findings.json`.

## The problem

SDG 12 asks us to cut waste and use resources well. In public health facilities the same medicine often expires in one place while another nearby has none:

- Facilities order by habit, not consumption, and count stock that is about to expire.
- Programme commodities (antimalarials, test kits, ORS, family planning) often arrive unrequested and short-dated.
- Dispensing records hide true demand: nothing is recorded while the shelf is empty.
- Redistribution between facilities happens, but informally and without a system to say what should move where.

The result is money burned as expired stock, pharmaceutical waste to incinerate, patients turned away, and more procurement to fill gaps that stock elsewhere could have filled.

## What Pronta does

| Step | What happens |
|---|---|
| **Find** | Correct dispensing for days out of stock. Forecast use 0 to 3 months ahead per facility and medicine (gradient-boosted trees, Poisson loss). Project every batch forward first-expiry-first-out to find stock that will expire unused and months that will run dry. |
| **Rank** | Match at-risk or excess stock to facilities within 30 km that can use it in time. Keep a move only if it is worth at least 5x its courier cost (N2,000 + N200/km) and at least N30,000. |
| **Explain** | Each move carries a plain-language reason, for example: *"Alimosho PHC 1 holds 453 packs of artemether-lumefantrine that will expire unused by the end of Feb 2027. Alimosho Secondary 1, 3 km away, is forecast to run short..."* |
| **Act** | A pharmacist approves or rejects each move in the dashboard, sends it on WhatsApp, or exports approved moves as transfer notes (CSV). |
| **Right-size orders** | Order enough to last until the following delivery plus 25%, counting only stock that will still be usable. |

## Results (simulated, 40 facilities, June to November 2026 replayed)

The last six months were replayed twice from the same starting stock, with the same patients, supplier shortfalls and unrequested deliveries. Only the decisions differ.

| Measure | Current practice | With Pronta | Change |
|---|---:|---:|---:|
| Expired stock | N17.3m | N2.7m | **−84%** |
| Pharmaceutical waste to incinerate | 351 kg | 52 kg | −85% |
| Stockout days | 15,099 | 8,015 | **−47%** |
| Share of patient demand met | 81% | 87% | +6 points (50,913 more requests met) |
| Procurement spend | N478m | N376m | **−21%** |
| Stock held at the end | N258m | N128m | −51% (working capital freed) |
| Cost of the moves | – | N1.7m | 388 courier trips, 4,585 km |

- **Forecast tested on real data:** on real monthly sales of 8 medicine groups from one pharmacy (2014 to 2019, 720 forecasts made month by month from past data only), Pronta's forecast error was **19% vs 29%** for a 3-month average (**36% less error**) and 24% for "same month last year". Gains are biggest on seasonal medicines; for a few steady groups the simple average did as well. Data: [`data/real/`](data/real/README.md).
- **Forecast accuracy in the simulated network:** 11% lower weighted absolute percentage error than a 3-month moving average (37% vs 42%).
- **Levers:** better orders alone cut procurement by about a fifth but leave expiry unchanged, because most expired stock arrives unrequested. Transfers rescue it.
- **Robustness:** with forecasts made 30% noisier on purpose, results hold (expired N2.6m, demand met 88%).

In the simulated network, **75%** of expiries happened while a facility within 15 km had run out of the same medicine, and dispensing records understate demand by **14%**. These illustrate the mechanism; measuring them on real Lagos data is the pilot's job.

## Run it

Requirements: Python 3.10+.

```bash
git clone https://github.com/funmilolaadekojo13-eng/Pronta.git
cd Pronta
pip install -r requirements.txt
python scripts/run_pipeline.py      # simulate, train, backtest, recommend; writes data/ and app/data.js (~20 s)
python scripts/build_notebook.py    # optional: re-executes the notebook and embeds its outputs (~30 s)
```

Open the dashboard locally by opening `app/index.html` in a browser (no server or build step needed), or serve it:

```bash
cd app && python -m http.server 8000   # then visit http://localhost:8000
```

## Deployment

The dashboard is a static site in `app/` (HTML, CSS, JavaScript, no dependencies, no build). The data it shows is in `app/data.js`, produced by `scripts/run_pipeline.py`.

**Vercel (used for the live link)**
1. Import this GitHub repo at vercel.com/new.
2. Framework preset: **Other**. Build command: none. Output directory: **`app`** (already set in `vercel.json`).
3. Deploy. To update, re-run the pipeline, commit `app/data.js`, and push.

**Netlify (alternative)**: drag the `app/` folder onto app.netlify.com/drop, or connect the repo with publish directory `app`.

## Repository structure

```
app/                      dashboard (index.html, styles.css, app.js, data.js)
data/raw/                 simulated LMIS records and master data
  facilities.csv          40 fictional facilities: LGA, type, coordinates
  medicines.csv           18 essential medicines: unit, cost, shelf life, season
  lmis_monthly.csv        one row per facility x medicine x month (observable fields only)
  stock_batches_end_nov2026.csv   stock on hand by batch and expiry at the decision date
  simulation_truth_demand.csv     true demand, used only to score results
data/real/                REAL pharmacy dispensing data (Kaggle, CC BY-NC 4.0) used to validate the forecast
data/processed/           model and engine outputs
  forecast_evaluation.csv, backtest_scenarios.csv, backtest_monthly.csv, backtest_transfers.csv,
  dec2026_transfers.csv, dec2026_status_and_orders.csv, summary.json
notebooks/pronta_analysis.ipynb   cleaning, exploration, model, engine, impact, recommendations
src/pronta/
  config.py               every assumption in one place
  sim.py                  the simulated supply system (current practice)
  engine.py               forecasting, expiry-risk projection, transfer matching, ordering, backtest
  real_validation.py      the same forecasting approach tested on real pharmacy sales
  pipeline.py             end-to-end run and exports
scripts/                  run_pipeline.py, build_notebook.py
docs/                     proposal, impact assessment, pitch deck
```

### Data dictionary: `lmis_monthly.csv`

| Column | Meaning |
|---|---|
| facility_id, item_id, month | keys (month as YYYY-MM) |
| opening_soh | stock on hand at the start of the month |
| received_routine | received against the facility's own order (after supplier shortfalls) |
| received_push | received without being ordered (programme deliveries) |
| transfer_in, transfer_out | stock moved between facilities (zero under current practice) |
| dispensed | units given to patients |
| stockout_days | days in the month with none in stock |
| expired, expired_push | units written off as expired (of which from unrequested deliveries) |
| closing_soh | stock on hand at month end |

## Assumptions and limitations

- Simulated data, calibrated to published patterns rather than real Lagos records. Prices are illustrative 2026 naira unit costs, set below published 2026 retail and NHIA prices, so naira results are likely understated (see the price check in [`docs/impact_assessment.md`](docs/impact_assessment.md)).
- Supplier lead time is one month on a two-month requisition cycle; orders are filled in whole cartons.
- Transfers assume a courier at N2,000 + N200/km and no losses in transit. Cold-chain items (oxytocin, insulin) need cold boxes; transfer approval rules must be agreed with the state.
- True demand is unobservable in practice; the model is trained on dispensing corrected for stockout days.
- A pilot on real LMIS data is the next step (see the proposal).

## Sources

- Mabizela S, Nakambale HN, Bangalee V (2023). *Predictors of medicine redistribution at public healthcare facilities in King Cetshwayo District, South Africa.* BMC Health Services Research 23:1108. Stockouts affected about 85% of 392 items, overstocking about 50%, expiry about 15%; redistribution was informal with no system module.
- *Institutionalization of stock status report in the management of HIV/AIDS programme: experience from Nigeria.* Journal of Global Health Reports. Products worth $1,271,486 were retrieved or redistributed after bimonthly stock status reviews. https://www.joghr.org/article/11988
- JSI / MCSP. *Ending the Game of Chance: improving access to essential medicines in Nigeria with better data use.* Overlapping supply made some facilities overstocked at the expense of others. https://www.jsi.com/?p=4685
- Ngwuluka NC, Akindele IM, Ochekpe NA (University of Jos). Survey of inventory management in Nigerian public facilities after the Federal Ministry of Health mapping survey, Journal of Pharmacy and Bioresources. Only 59.5% submitted LMIS reports monthly and 60% had no inventory control system. https://ajol.info/index.php/jpb/article/view/214061/201881
- Abdulkadir R et al. (2024). *Assessing performance using maturity model: public health supply chains in Nigeria.* JHLSCM 14(1). https://emerald.com/insight/content/doi/10.1108/JHLSCM-05-2022-0053/full/html
- Disposal of expired medicines in Anambra State, Nigeria (2019). https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6469121/

## Existing solutions and where Pronta fits

| Tool | What it does | Source |
|---|---|---|
| NHLMIS | Nigeria's national logistics system; stock visibility for HIV, malaria, family planning, TB and maternal and child health | UNFPA Nigeria (2018 launch); Field Supply, TechNet-21 (2021) |
| OpenLMIS | Vaccine logistics across Nigeria's 835 vaccine cold stores | VillageReach (Aug 2026) |
| LoMIS (eHealth Africa) | Offline mobile stock reporting and delivery planning for last-mile facilities | lomis.ehealthafrica.org |
| DHIS2 | National health information platform since 2010; immunisation logistics added | dhis2.org |
| mPharma | Vendor-managed inventory; forecasting and redistribution of slow-moving drugs in its own pharmacy network | mPharma blog |
| Shelf Life (Field Intelligence) | Forecasting, supply and pay-as-you-sell stock for 700+ community pharmacies | TechCrunch (Jul 2021) |
| DrugStoc | Online procurement and distribution for licensed providers | Africa Business Heroes; TechCrunch (2021) |
| Remedial Health | Vetted medicine supply plus sales and inventory tools for pharmacies | Techpoint |
| Zipline, LifeBank | Delivery of medical products (drones in Kaduna, Cross River, Bayelsa; blood and essential products) | Techpoint (2026); TechCabal (Mar 2025) |

Government systems show stock, private platforms decide for the pharmacies they serve, and logistics firms deliver. Pronta adds the decision step for public clinics: what to move, where, whether it is worth the trip, and what not to order. It reads the stock reports clinics already send (mSupply already exchanges stock and orders with NHLMIS automatically) rather than replacing them.

## Proposed pricing

**₦25,000 per facility per month** (PHC or hospital; about $18), plus ₦200,000 one-time setup per facility (training and the first stock count), waived in the pilot. Annual contract after a free 3-month pilot.

| | Per facility a year (simulated) |
|---|---|
| Fee | ₦300,000 |
| Expired stock avoided, recurring | ₦0.72m (PHC), ₦0.76m (hospital) |
| Return on the fee from expired stock alone, after courier costs | 2.1x (PHC), 2.3x (hospital) |
| Excess stock freed, once, in year 1 | ₦3.3m (more than 10 years of fees) |

Only expired stock avoided is counted as a recurring saving; the fall in stock held (₦258m to ₦128m across the 40 simulated facilities) is counted once. All 359 Lagos public facilities would come to about ₦108m a year (about $79k) plus ₦72m one-time setup. For comparison, mSupply's optional support for its free stock app costs $16 to $25 per store per month (mSupply pricing page). Savings by facility type come from `scripts/price_check.py`, which replays the six-month backtest and writes `data/processed/saving_by_facility_type.csv`. Exchange rate: ₦1,358 per US dollar (CBN, 17 Nov 2026). Prices are our proposal, to be tested in the pilot.

## Team

**Team Outliers**

- Adekojo Oluwafunmilola, team lead and researcher
- Olatoye Alfred
- Mariam Micheal

## License

MIT
