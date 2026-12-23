# Day 3 — Free-delivery experiment readout

All assigned users, 28 Sep–22 Nov 2026 IST. Treatment = free delivery, control = ordinary delivery fee.

## Randomization diagnostics
Assigned: 21,098 treatment and 20,902 control. 50:50 sample-ratio mismatch chi-square p=0.3389; home-city contingency p=0.4925; maximum |SMD|=0.0306.
A nonsignificant diagnostic is not proof of randomization. Absolute standardized mean difference <0.1 is a practical balance guideline, not a hard guarantee.

| Pre-treatment feature | Free | Control | SMD |
|---|---|---|---|
| pre_orders | 3.4076 | 3.4141 | -0.0021 |
| pre_gmv | 1961.7794 | 1972.9106 | -0.0061 |
| pre_active | 0.8682 | 0.8577 | 0.0306 |
| signup_tenure_days | 253.6172 | 256.5688 | -0.0255 |
| city_Bengaluru | 0.3439 | 0.3406 | 0.0069 |
| city_Gurugram | 0.1767 | 0.1817 | -0.0129 |
| city_Hyderabad | 0.1767 | 0.1785 | -0.0048 |
| city_Mumbai | 0.3027 | 0.2992 | 0.0077 |

## Arm totals and fee compliance
| Group | Assigned | Night buyers | Night orders | Zero-fee orders (%) | Fee/order ₹ | Variable CM ₹ | Full CM ₹ |
|---|---|---|---|---|---|---|---|
| free_delivery | 21098 | 4542 | 15754 | 100.00 | 0.00 | 586,968.58 | -518,521.94 |
| control | 20902 | 4426 | 13589 | 0.00 | 25.00 | 842,317.99 | -112,991.48 |

## Effects: free delivery minus control (95% confidence intervals)
| Outcome | Free | Control | Difference | 95% CI | p-value |
|---|---|---|---|---|---|
| Night conversion (%) | 21.5281 | 21.1750 | +0.3531 | [-0.4307, +1.1369] | 0.377 |
| Night orders / assigned user | 0.7467 | 0.6501 | +0.0966 | [+0.0670, +0.1262] | 1.66e-10 |
| GMV / assigned user (₹) | 355.0855 | 308.5141 | +46.5714 | [+32.0306, +61.1122] | 3.47e-10 |
| Variable CM / assigned user (₹) | 27.8211 | 40.2984 | -12.4774 | [-14.1554, -10.7993] | 5.5e-48 |
| Fully loaded CM / assigned user (₹) | -24.5768 | -5.4058 | -19.1711 | [-20.5000, -17.8421] | 4.88e-174 |
| AOV (₹ / order) | 475.5359 | 474.5427 | +0.9932 | [-4.2065, +6.1929] | 0.708 |
| Fully loaded CM / order (₹) | -32.9137 | -8.3149 | -24.5987 | [-26.1694, -23.0281] | 6.34e-207 |

Primary frequency lift = 14.855% (95% relative-lift CI 10.09% to 19.83%).
Conversion difference is in percentage points. Frequency, GMV and margin per assigned user include zeros. AOV and margin per order are ratios of group totals, with user-clustered delta-method intervals. They are policy-level order-weighted ratios rather than causal effects on the same purchasers. Welch intervals/tests use independent customer means; p-values are two-sided. Secondary endpoints and weekly checks are exploratory, nominal (not multiplicity-adjusted).

Variable contribution excludes common fixed night-store costs and is the incremental margin measure for a policy comparison at unchanged store capacity. Fully loaded arm totals allocate fixed costs over observed orders; shared costs and congestion/interference can affect interpretation. Any empty-night cost (0.00 INR in this dataset) is allocated equally across assigned users. The full margins reconcile to Day 2. Revenue follows the cost sheet, excluding refund adjustment as explicitly documented there.

## Weekly novelty diagnostic
| Dataset week | Free orders/user | Control orders/user | Lift % | Free conversion % | Control conversion % | Difference 95% CI | p-value |
|---|---|---|---|---|---|---|---|
| 9 | 0.1084 | 0.0794 | 36.57 | 8.57 | 6.61 | [+0.0222, +0.0358] | 5.61e-17 |
| 10 | 0.1003 | 0.0789 | 27.19 | 8.14 | 6.75 | [+0.0149, +0.0280] | 1.31e-10 |
| 11 | 0.0954 | 0.0851 | 12.05 | 7.67 | 7.09 | [+0.0037, +0.0169] | 0.00233 |
| 12 | 0.0904 | 0.0790 | 14.42 | 7.48 | 6.75 | [+0.0051, +0.0177] | 0.000379 |
| 13 | 0.0883 | 0.0801 | 10.19 | 7.31 | 6.78 | [+0.0019, +0.0145] | 0.0112 |
| 14 | 0.0917 | 0.0815 | 12.51 | 7.54 | 6.89 | [+0.0038, +0.0166] | 0.00175 |
| 15 | 0.0880 | 0.0819 | 7.47 | 7.19 | 6.77 | [-0.0003, +0.0125] | 0.062 |
| 16 | 0.0842 | 0.0843 | -0.03 | 6.92 | 7.17 | [-0.0063, +0.0063] | 0.994 |

Exploratory early (weeks 9–12) vs late (13–16) change in treatment effect: -0.01192 orders/user/week, 95% CI [-0.01593, -0.00792], p=5.468e-09.
Each assigned customer's late-minus-early weekly mean is compared between arms; this accounts for repeated users. Week-by-week estimates alone cannot prove novelty, and a nonsignificant interaction does not establish no decay.

## Decision
Observed free delivery increased frequency by 14.85% but reduced variable contribution by ₹12.48 per assigned user. Conversion and AOV have confidence intervals containing zero. The weekly frequency lift fell from 36.57% to -0.03%; the late-minus-early contrast is negative. This supports stopping the blanket waiver or designing a new targeted, capped test with contribution per user as a guardrail. It does not by itself establish the long-term optimal pricing policy. Retain the randomized assignment in analysis; do not filter to users who complied or placed orders. Use both demand and variable CM effects when deciding whether a fee waiver is economically defensible. The experiment estimates the fee waiver effect in the launched night service, not the effect of night launch versus no launch.
