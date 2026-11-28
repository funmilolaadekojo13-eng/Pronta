"""Pronta configuration: facilities, medicines and simulation parameters.

All facility names are fictional and placed in real Lagos LGAs.
All prices are illustrative 2026 naira unit costs, not an official price list.
"""

SEED = 2026
N_MONTHS = 24            # history: Dec 2024 (m=0) .. Nov 2026 (m=23)
DECISION_MONTH = 24      # Dec 2026: the "today" the app recommends for
BACKTEST_START = 18      # Jun 2026: Pronta replays the last 6 months
START_YEAR, START_MONTH = 2024, 12

# LGA name, approx centre lat, lon, demand growth per month (population change)
LGAS = [
    ("Alimosho",       6.6050, 3.2750, 1.012),
    ("Ikeja",          6.6010, 3.3510, 1.000),
    ("Oshodi-Isolo",   6.5480, 3.3300, 1.000),
    ("Mushin",         6.5270, 3.3540, 0.994),
    ("Surulere",       6.5000, 3.3520, 0.992),
    ("Lagos Mainland", 6.4950, 3.3850, 0.996),
    ("Shomolu",        6.5390, 3.3840, 1.000),
    ("Kosofe",         6.5800, 3.4000, 1.006),
    ("Ikorodu",        6.6150, 3.5050, 1.016),
    ("Eti-Osa",        6.4520, 3.5150, 1.014),
]
PHC_PER_LGA = 3
SEC_PER_LGA = 1

SEASONS = {
    # Jan..Dec multipliers
    "flat":     [1.0] * 12,
    "malaria":  [0.80, 0.75, 0.80, 0.95, 1.10, 1.25, 1.35, 1.30, 1.30, 1.20, 1.00, 0.85],
    "diarrhoea":[0.85, 0.80, 0.85, 0.95, 1.05, 1.25, 1.35, 1.30, 1.20, 1.05, 0.90, 0.85],
    "resp":     [1.30, 1.25, 1.05, 0.90, 0.90, 0.95, 1.00, 1.00, 0.95, 0.90, 1.00, 1.20],
}

# id, name, unit, unit cost (NGN), shelf life (months), PHC base demand/month,
# secondary-facility multiplier, season, programme push item, unit weight (g), cold chain
ITEMS = [
    ("ACT",  "Artemether-lumefantrine 20/120 mg", "pack of 24 tabs", 2500, 24,  90,  3, "malaria",   True,  35, False),
    ("RDT",  "Malaria rapid diagnostic test",     "test kit",         800, 18, 160,  3, "malaria",   True,  30, False),
    ("AMOX", "Amoxicillin 500 mg",                "course (21 caps)", 1500, 36, 110, 3, "resp",      False, 25, False),
    ("PARA", "Paracetamol 500 mg",                "card of 10",        200, 36, 450, 3, "flat",      False,  8, False),
    ("ORS",  "Oral rehydration salts",            "sachet",            200, 24, 180, 3, "diarrhoea", True,  25, False),
    ("ZINC", "Zinc sulfate 20 mg",                "card of 10",        500, 24, 150, 3, "diarrhoea", True,   8, False),
    ("OXY",  "Oxytocin 10 IU",                    "ampoule",           600, 18,  35, 6, "flat",      True,   6, True),
    ("MGSO4","Magnesium sulfate 50%",             "ampoule",           900, 36,   6, 10, "flat",     False, 15, False),
    ("MISO", "Misoprostol 200 mcg",               "tablet",            400, 24,  30, 5, "flat",      True,   1, False),
    ("FEFO", "Ferrous sulfate + folic acid",      "pack of 30 tabs",   400, 36, 220, 3, "flat",      True,  25, False),
    ("AMLO", "Amlodipine 5 mg",                   "pack of 30 tabs",  1200, 36,  70, 4, "flat",      False, 15, False),
    ("METF", "Metformin 500 mg",                  "pack of 30 tabs",  1000, 36,  60, 4, "flat",      False, 25, False),
    ("CEFT", "Ceftriaxone 1 g",                   "vial",             1500, 24,  15, 10, "flat",     False, 15, False),
    ("DMPA", "Medroxyprogesterone 150 mg inj.",   "vial",             1000, 36,  55, 3, "flat",      True,  10, False),
    ("CHLX", "Chlorhexidine 7.1% gel",            "tube",             1200, 24,  20, 3, "flat",      True,  35, False),
    ("SALB", "Salbutamol inhaler",                "inhaler",          4500, 24,   8, 4, "resp",      False, 60, False),
    ("INS",  "Soluble insulin 10 ml",             "vial",             9000, 24,   3, 8, "flat",      False, 25, True),
    ("GLOV", "Examination gloves",                "box of 100",       7500, 48,  12, 6, "flat",      False, 600, False),
]

# Supplier pack (carton) sizes: orders are filled in whole cartons
CARTON = {"ACT": 30, "RDT": 25, "AMOX": 20, "PARA": 100, "ORS": 100, "ZINC": 50, "OXY": 100,
          "MGSO4": 50, "MISO": 100, "FEFO": 50, "AMLO": 20, "METF": 20, "CEFT": 50, "DMPA": 50,
          "CHLX": 40, "SALB": 10, "INS": 10, "GLOV": 10}
# Remaining shelf life on arrival, as a share of full shelf life (short-dated supply is common)
RSL_MIN_SHARE, RSL_MAX_SHARE = 0.20, 0.80

# Current-practice (baseline) behaviour
ORDER_EVERY = 2               # bimonthly requisition cycle
BASELINE_MAX_MONTHS = 4       # order up to 4 months of *perceived* demand
PERCEPTION_BIAS_SIGMA = 0.50  # persistent over/under-ordering habit (no consumption-based quantification)
PERCEPTION_SMOOTHING = 0.15   # estimates update slowly from dispensing records
P_NO_FILL, P_PARTIAL = 0.05, 0.15
PUSH_PROB = 0.07              # chance per item-month of an unrequested programme delivery
DISRUPTION_PROB = 0.03        # chance per facility-month of a strike/outage cutting patient volume

# Pronta decisions
FORECAST_HORIZON = 4          # months ahead
PRONTA_COVER_MULT = 1.25      # order cover until the next delivery, plus 25% buffer
TRANSFER_MAX_KM = 30
TRIP_FIXED_NGN = 2000
TRIP_PER_KM_NGN = 200
MIN_VALUE_TO_COST = 5.0       # a move must be worth 5x its courier cost
MIN_MOVE_VALUE_NGN = 30000    # and at least N30,000, so staff time goes to moves that matter
ROAD_FACTOR = 1.4             # straight line -> road distance
