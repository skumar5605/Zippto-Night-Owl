# Day 5 — Bonus walkthrough

## Customer daytime behavior
The question is whether people who order at night also order more during the day. Start with all 42,000 assigned customers, not just purchasers; identify the 8,968 post-launch night users and 33,032 customers with no night order. Count each person's daytime orders in the equal eight-week pre and post periods.

| Cohort | Pre day orders/user | Post day orders/user | Change |
|---|---:|---:|---:|
| Night user | 3.4539 | 3.4391 | -0.0148 |
| No night order | 3.3991 | 3.4373 | +0.0382 |

The post-launch difference is only +0.0018 daytime orders/user. The change gap is −0.0530, not evidence of causal cannibalization because cohorts are defined by post-launch purchasing. The exploratory randomized comparison estimated +0.0326 daytime orders per assigned free-delivery user (95% CI −0.0260 to +0.0912), not clearly different from zero. Day+night variable contribution was ₹7.47 lower per assigned treatment user (nominal 95% CI −₹13.77 to −₹1.16). These secondary tests are exploratory and do not establish long-term effects.

## Demand forecasting
We have eight weekly observations after launch: 3,946; 3,766; 3,791; 3,560; 3,538; 3,637; 3,567; 3,538. Fit each candidate on weeks 9–12 and predict weeks 13–16, without training on those validation weeks. Compare MAE (mean absolute error). Last-week baseline won at 32 orders, versus 135.67 for trailing-three mean and 257.45 for linear trend. Refit the winner on all eight weeks; forecast 3,538 per week, 14,152 across weeks 17–20 (23 Nov–20 Dec). The rough per-week scenario range 3,461–3,615 uses the largest historical validation error (77), not a 95% interval. The validation window selected the model, so it is not an independent final test. These are historical forecast dates, not today's future.

## Ask the data
The app routes a bounded natural-language question to a metric and supported scope (one city/all, hour band, contiguous week range, arm). It calls the same tested KPI functions and reports the scope and source. It uses verified aggregate reports for the experiment and bonus topics. It is a rule-based helper: no LLM, external API or arbitrary SQL; unsupported queries are refused. This may not satisfy a rubric that insists on a generative chatbot.

## Five walkthrough questions
1. **Why include zero-order users in cohort analysis?** The question is per user, not per buyer. Including all assigned customers prevents misleadingly high averages from dropping inactive people.
2. **Can we conclude night delivery caused a daytime change?** No. Night-user cohorts are formed using post-launch activity and are not randomized. The separate ITT comparison measures the fee-waiver effect on daytime outcomes, not launch versus no launch.
3. **Why compare several time-series models?** More complex is not automatically better. The simple last-week baseline had the smallest four-week validation MAE (32 orders).
4. **Why is the forecast range not a confidence interval?** Only four validation errors and eight weekly observations are too little to calibrate coverage. The range is an illustrative historical-error scenario.
5. **How can the question-answering helper avoid invented numbers?** It recognizes a limited set of metrics/filters and calls the existing verified aggregate data functions. Unknown/out-of-range queries return a refusal. Its behavior is rule-based, not generative.

## Your personal verification
- Run the bonus script and tests using your original private database.
- Calculate the 3.4391 vs 3.4373 gap and explain the selection-bias caveat.
- Calculate validation MAE of the last-week baseline: (22 + 77 + 7 + 22) / 4 = 32.
- Open the Bonus analysis and Ask the data tabs. Ask "How many night orders in Mumbai in weeks 9-12?" (4,555), "What is the worst city for night margin?" (Hyderabad, −₹52.14), and "How many orders in Pune?" (refused).
- Review the forecast dates and write your own understanding of why the forecast cannot be treated as known actual demand.

## AI assistance and verification log
ChatGPT drafted the bonus SQL/Python, report, dashboard additions, rule-based Q&A and tests, then executed them. During question-router validation a real bug was observed: "worst city for Pune" silently used all cities because the first regular expression consumed overlapping scope tokens ("city for"). This was caught by a refusal assertion and fixed using lookahead matching, with explicit regression cases for unknown-city questions and forecast scope. The actual project metrics were not changed. The test suite was rerun after the correction. No external LLM was used in the in-app assistant. The student has not yet confirmed independent execution or understanding for Days 1–5; do not claim personal authorship or verification.
