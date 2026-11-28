# H1 – Extraktion Geschäftsberichte vs. yfinance

**41/49 Kennzahlen ≤ 2 % Abweichung (84%); Ziel ≥ 90 %.**

| Titel | ≤ 2 % | geprüft | nur in einer Quelle |
|---|---|---|---|
| ABBN.SW | 11 | 12 | total_liabilities |
| CFR.SW | 10 | 12 | depreciation_amortization |
| NESN.SW | 11 | 13 | – |
| NOVN.SW | 9 | 12 | depreciation_amortization |

## Abweichungen > 2 %

| Titel | Kennzahl | PDF | yfinance | Abweichung | Fundstelle |
|---|---|---|---|---|---|
| NESN.SW | cash | 4.579 Mrd. | 4.279 Mrd. | 7.0% | S. 8: Cash and cash equivalents |
| NESN.SW | capex | 4.527 Mrd. | 4.911 Mrd. | 7.8% | S. 10: Capital expenditure |
| NOVN.SW | revenue | 54.532 Mrd. | 56.674 Mrd. | 3.8% | S. 172: Net sales from continuing operations |
| NOVN.SW | total_debt | 33.537 Mrd. | 35.376 Mrd. | 5.2% | S. 174 |
| NOVN.SW | capex | 1.548 Mrd. | 3.900 Mrd. | 60.3% | S. 176: Purchases of property, plant and equipment |
| ABBN.SW | total_debt | 8.304 Mrd. | 9.090 Mrd. | 8.6% | S. 57 |
| CFR.SW | total_debt | 4.490 Mrd. | 13.515 Mrd. | 66.8% | S. 84 |
| CFR.SW | capex | 0.962 Mrd. | 1.080 Mrd. | 10.9% | S. 88: Acquisition of property, plant and equipment |
