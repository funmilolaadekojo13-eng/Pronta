# Impact assessment: Pronta

All figures come from the simulated network in this repository: 40 fictional facilities in 10 Lagos LGAs, 18 essential medicines. They are estimates to validate on real LMIS data in a pilot.

## Method

We replayed June to November 2026 twice from the same starting stock. Both runs share the same patients (true demand), the same supplier shortfalls and the same unrequested programme deliveries. In one run facilities follow current practice; in the other Pronta decides transfers and orders. Pronta's forecast model was trained only on data before June 2026, so it never sees the period it is scored on.

**Current practice** means: every two months, order up to four months of a habit-based demand estimate, counting all stock on the shelf (even stock about to expire), filled in whole cartons.

## Results over six months

| Measure | Current practice | With Pronta | Change |
|---|---:|---:|---:|
| Expired stock (value) | N17.3m | N2.7m | −84% |
| Pharmaceutical waste to incinerate | 351 kg | 52 kg | −298 kg |
| Stockout days (facility × medicine) | 15,099 | 8,015 | −47% |
| Patient requests not met | 151,710 | 100,797 | −50,913 |
| Share of demand met | 81.1% | 87.4% | +6.3 points |
| Procurement spend | N478m | N376m | −N102m (−21%) |
| Stock held at end of period | N258m | N128m | −N130m freed |
| Courier cost of transfers | – | N1.7m | 388 trips, 4,585 km |

**Return on the courier spend:** N102m less procurement for N1.7m of courier cost, about N60 saved per N1 spent on moving stock, before counting the patients served.

## What drives the impact

| Scenario | Expired | Stockout days | Demand met | Procurement |
|---|---:|---:|---:|---:|
| Current practice | N17.3m | 15,099 | 81% | N478m |
| Pronta, orders only (no transfers) | N17.3m | 12,147 | 83% | N374m |
| Pronta (orders and transfers) | N2.7m | 8,015 | 87% | N376m |
| Pronta, forecasts made 30% noisier | N2.6m | 7,853 | 88% | N384m |

- **Better orders** cut procurement by about a fifth and reduce stockouts, but leave expiry unchanged. Most expired value (72%) comes from deliveries facilities never ordered.
- **Transfers** rescue that stock and fill gaps before the next delivery.
- **Robustness:** making the forecasts deliberately worse does not erase the gains. The value comes from seeing the whole network, not from a perfect model.

## Environmental impact

- **Less pharmaceutical waste:** 298 kg less in six months across 40 facilities, about 15 kg per facility per year. Expired medicines must be destroyed under NAFDAC supervision, often by incineration.
- **Less production and transport:** every unnecessary order avoided (N102m in six months) is medicine that does not have to be made, packed and shipped.
- **Trade-off:** transfers add courier travel (4,585 km in six months, about 12 km per trip). Moves are only made when worth at least 5x their cost, which keeps trips few and short.

## Scaled, per 100 facilities per year

Doubling the six-month figures and scaling from 40 to 100 facilities:

| Measure | Per 100 facilities per year |
|---|---:|
| Expired stock avoided | about N73m |
| Procurement avoided | about N510m |
| Pharmaceutical waste avoided | about 1.5 tonnes |
| Additional patient requests met | about 255,000 |
| Courier cost | about N8.5m |

These scale linearly and assume the pilot network is typical. A real pilot will refine them.

## Forecast accuracy

Weighted absolute percentage error against true demand, 0 to 3 months ahead, June to November 2026:

- Pronta: **37%**
- 3-month moving average of dispensing (what store-keepers typically use): **42%**
- 11% less error overall, with the largest gains on ORS, paracetamol and malaria test kits.

## Assumptions to confirm in a pilot

- Prices are illustrative 2026 naira unit costs.
- Courier: N2,000 per trip plus N200 per km, no losses in transit.
- Supplier lead time one month, two-month requisition cycle, whole-carton fills.
- About 5% of orders unfilled and 15% partly filled. About 7% chance per programme item per month of an unrequested delivery with 3 to 7 months of shelf life left.
- Transfers of programme commodities are allowed with state approval.
