# Day 5 — Customer behavior and night demand forecast

## Daytime behavior by observed night-use cohort
Equal 8-week pre-launch and post-launch periods, delivered orders, all assigned customers including zeros.

| Cohort | Users | Pre day orders/user | Post day orders/user | Change | Post day GMV/user (₹) | Post day conversion |
|---|---|---|---|---|---|---|
| night_user | 8968 | 3.4539 | 3.4391 | -0.0148 | 1976.54 | 86.31% |
| no_night_order | 33032 | 3.3991 | 3.4373 | +0.0382 | 1978.02 | 86.62% |

Post-launch daytime order-frequency gap (night users minus no-night-order users): +0.0018 orders/user. Difference in pre/post changes: -0.0530 orders/user.
Night-user cohorts are defined using post-launch purchases; differences and changes are descriptive, not causal. Randomized cross-channel effects use all assigned users, nominal secondary tests.

## Randomized cross-channel guardrail (exploratory)
| Outcome | Free | Control | Difference | 95% CI | p |
|---|---|---|---|---|---|
| post_day_orders | 3.4539 | 3.4213 | +0.0326 | [-0.0260, +0.0912] | 0.275 |
| day_order_change | 0.0464 | 0.0072 | +0.0392 | [-0.0109, +0.0893] | 0.125 |
| day_variable_margin | 336.5496 | 331.5372 | +5.0124 | [-1.0687, +11.0934] | 0.106 |
| total_variable_margin | 364.3706 | 371.8357 | -7.4650 | [-13.7721, -1.1580] | 0.0204 |

Variable margin uses the supplied revenue formula before shared night fixed costs. The total variable outcome combines night and day orders per assigned user. These are additional nominal comparisons, not the primary frequency endpoint.

## Four-week forecast
Model selection uses weeks 9–12 as training and weeks 13–16 as the four-week validation horizon; the winner is refit on weeks 9–16.

| Model | 4-week validation MAE | 4-week validation RMSE | Rolling 1-week MAE |
|---|---|---|---|
| last_week | 32.00 | 41.67 | 90.20 |
| mean_last_three | 135.67 | 141.57 | 100.67 |
| linear_trend | 257.45 | 286.32 | 118.38 |

Selected model: **last_week**.

| Week | Start | End | Forecast night orders | Scenario low | Scenario high |
|---|---|---|---|---|---|
| 17 | 2026-11-23 | 2026-11-29 | 3538 | 3461 | 3615 |
| 18 | 2026-11-30 | 2026-12-06 | 3538 | 3461 | 3615 |
| 19 | 2026-12-07 | 2026-12-13 | 3538 | 3461 | 3615 |
| 20 | 2026-12-14 | 2026-12-20 | 3538 | 3461 | 3615 |

Total 4-week point forecast: 14,152 orders.
Scenario half-width from the selected model's maximum absolute validation error: 77.00 orders.
Historical forecast from the dataset cutoff (22 Nov 2026), not a forecast from today's date. Four-week holdout selected the model, not an independent final test. Only eight observations; scenario bounds are historical max-error bands, not 95% prediction intervals.
