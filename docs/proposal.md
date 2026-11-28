# Project proposal: Pronta

**10Alytics Global Hackathon 2026 · SDG 12 Responsible Consumption and Production · Health track**

## Problem statement

Public health facilities in Lagos lose medicines to expiry while nearby facilities run out of the same medicines. Facilities order by habit rather than measured consumption, programme commodities arrive unrequested and short-dated, and dispensing records hide true demand whenever shelves are empty. No system tells a logistics officer which stock will expire unused, which facility needs it, and whether moving it is worth the trip.

The result breaks every part of the Health track question:

- **Resource wastage:** medicines burned as expired, with pharmaceutical waste to incinerate.
- **Unnecessary procurement:** money spent replacing stock that exists a few kilometres away.
- **Lower patient capacity:** patients turned away or sent to buy medicines out of pocket.
- **Environmental impact:** waste disposal, plus the manufacturing and transport behind every unnecessary order.

## Who it is for

- **Primary user:** the State Logistics Management Coordination Unit (or LGA pharmacist), which already receives facility stock reports.
- **Secondary users:** facility pharmacists and store officers, who approve and carry out transfers.
- **Beneficiaries:** patients, who find the medicine in stock; the state, which spends less; and the environment, which receives less pharmaceutical waste.

## Objectives

1. Cut the value of medicines that expire unused.
2. Cut stockout days and raise the share of patient demand met.
3. Cut procurement spend by ordering from corrected consumption.
4. Keep a pharmacist in control of every decision, with reasons they can check.

## Proposed solution

Pronta is a monthly decision tool:

1. **Find.** Correct dispensing for stockout days. Forecast use 0 to 3 months ahead per facility and medicine with gradient-boosted trees. Project each batch forward first-expiry-first-out to flag stock that will expire unused and months that will run dry.
2. **Rank.** Match at-risk or excess stock to facilities within 30 km that can use it before it expires. Keep only moves worth at least 5x their courier cost and at least N30,000.
3. **Explain.** Give each move a plain-language reason.
4. **Act.** The pharmacist approves or rejects. Approved moves go out on WhatsApp or as transfer notes.
5. **Right-size orders.** Order to last until the following delivery plus 25%, counting only usable stock.

## Deliverables in this submission

| Deliverable | Where |
|---|---|
| Dataset (raw and processed) | `data/raw`, `data/processed` |
| Notebook: cleaning, exploration, model, engine, impact | `notebooks/pronta_analysis.ipynb` |
| Machine learning model | `src/pronta/engine.py` (trained in the pipeline) |
| Interactive dashboard and working prototype | `app/` (live link in README) |
| GitHub repository with README and deployment guide | this repo |
| Impact assessment | `docs/impact_assessment.md` |
| Pitch deck (12 slides, PDF) | `docs/` |

## Success metrics for a pilot

| Metric | Target after 3 months |
|---|---|
| Value of expired stock | −50% against the same months last year |
| Stockout days on tracer medicines | −30% |
| Share of demand met | +5 percentage points |
| Procurement spend per patient served | −10% |
| Transfers approved within 48 hours | 80% |

## Path to adoption

1. **Pilot (3 months):** one LGA cluster, about 12 facilities, with the state logistics unit, using existing LMIS reports or bimonthly requisition forms.
2. **Integrate:** read from the state's LMIS (or DHIS2 logistics data) automatically. Add USSD and WhatsApp prompts for facilities without a computer.
3. **Scale:** statewide, then to other states. The buyer is the state Ministry of Health or a programme partner. The cost is software, hosting and a courier budget that the savings cover many times over.

## Risks

- **Data quality:** LMIS reports can be late or incomplete. Mitigation: forecasts fall back to recent averages, and every move is checked by a pharmacist.
- **Rules on moving stock:** some programme commodities need approval to move. Mitigation: agree transfer rules with the state before the pilot.
- **Cold chain:** oxytocin and insulin need cold boxes. Mitigation: flag cold-chain moves and require a cold box.
- **Adoption:** staff may ignore recommendations. Mitigation: few, high-value moves, each with a clear reason, plus a monthly report showing naira saved.
