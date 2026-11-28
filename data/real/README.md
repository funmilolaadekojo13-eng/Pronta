# Real dispensing data used to validate the forecast

**Source:** "Pharma sales data" by Milan Zdravković, Kaggle:
https://www.kaggle.com/datasets/milanzdravkovic/pharma-sales-data

**License:** Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0).
Redistributed here unchanged, for non-commercial use, with attribution.

**What it is:** sales of 57 medicines in 8 ATC groups from one pharmacy's point-of-sale
system, built from about 600,000 transactions between 2014 and 2019, resampled by the
author to daily and monthly totals (with the author's outlier treatment and imputation).

| File | Contents |
|---|---|
| `salesmonthly.csv` | monthly totals per ATC group, Jan 2014 to Oct 2019 |
| `salesdaily.csv` | daily totals per ATC group |

**How Pronta uses it** (`src/pronta/real_validation.py`): monthly series per ATC group.
January 2017 is all zeros in the monthly file (a missing record), so it is replaced by the
month's total from the daily file; October 2019 is dropped because sales stop on 8 October.
