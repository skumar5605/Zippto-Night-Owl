# Day 3 — Learn the A/B experiment

## The business question
Does free nighttime delivery generate more orders, and does the extra demand pay for the fee waiver? The experiment randomly assigns customers to free delivery or control; the treatment is not the introduction of the night service itself.

## How it works
1. Use the assignment list as the base table (21,098 free, 20,902 control). LEFT JOIN night order totals to retain people who never ordered. All 42,000 customers stay in the intent-to-treat (ITT) denominator.
2. Verify assignment timing, unique IDs and pre-treatment balance. The 50:50 sample-ratio mismatch p-value is 0.3389; home-city imbalance test p=0.4925. Maximum absolute standardized mean difference across measured baseline features is 0.0306. These are reassuring diagnostics, not proof that every possible confounder is balanced.
3. Calculate outcomes per assigned user, including conversion (at least one night order), frequency, GMV and contribution. Fee compliance is only a check among observed delivered night orders: free group ₹0 and control ₹25, exactly as intended. Never filter users on compliance or purchase.
4. Compare arm means with Welch's unequal-variance t-test; construct 95% confidence intervals. Use a user-clustered ratio delta method for AOV and per-order margin. User clustering is required because repeat orders from the same customer are correlated. Treat secondary and weekly p-values as exploratory and unadjusted.
5. Compare early and late periods using the same customers. For each customer, calculate late minus early weekly orders, then compare the change between groups. This avoids treating eight weeks as eight independent samples of the same customers.

## Key conclusions
- Frequency: 0.746706 vs 0.650129 orders/user, +14.855% relative lift (95% CI +10.09% to +19.83%; p=1.66×10^-10).
- Conversion: 21.53% vs 21.18%, +0.35 percentage points (95% CI −0.43 to +1.14 pp, p=0.377). No clear difference.
- AOV: ₹475.54 vs ₹474.54, +₹0.99 (95% CI −₹4.21 to +₹6.19, p=0.708). No clear difference. AOV is basket value averaged over orders, not a user-level causal effect on identical purchasers.
- Variable contribution per assigned user: ₹27.82 vs ₹40.30, −₹12.48 (95% CI −₹14.16 to −₹10.80). Increased volume does not cover the missed delivery fees under the supplied cost sheet. Fully loaded contributions are −₹24.58 vs −₹5.41 per assigned user; the margin allocation reflects shared fixed costs.
- Frequency lift was +36.57% in week 9 and −0.03% in week 16. Early/late treatment-effect change is −0.01192 orders/user/week (95% CI −0.01593 to −0.00792; p=5.47×10^-9). Compatible with novelty decay, not conclusive proof of its cause.
- Recommendation: stop expanding the blanket waiver; test targeted/capped incentives with variable contribution per assigned user as a guardrail. This is the fee-waiver effect under this launch, not an estimate of the effect of launching night delivery versus not launching.

## Five walkthrough questions
1. **What is intention to treat?** Analyze all assigned users in the group they were assigned to, even if they don't purchase or comply. This preserves randomization and estimates the policy effect.
2. **What does p=0.3389 for sample ratio mismatch mean?** The observed 21,098:20,902 split is consistent with chance under a 50:50 design; it doesn't prove the assignment was perfectly randomized. Check baseline balance separately.
3. **Why can frequency increase significantly without significant conversion?** Frequency counts every order per assigned user; conversion only checks at least one order. Repeat ordering can raise frequency without many extra buyers.
4. **What does the AOV confidence interval mean?** The estimated difference is ₹0.99, but the interval includes zero, so the data do not provide clear evidence of a basket-value change. Use a ratio of total GMV to orders and account for repeated customers.
5. **How did you check novelty and economics?** Weekly frequency lifts decline; compare the same users' early and late weekly means, then contrast between arms. Fixed costs are shared, so use variable contribution per user for incremental margin and separately reconcile fully loaded margins to Day 2.

## Your independent practice (40 minutes)
- Run the two Day 3 commands in the README. Read the aggregate report and validation JSON first.
- On paper calculate 15,754 / 21,098 and 13,589 / 20,902; calculate percentage lift via (free/control − 1) × 100.
- Calculate 4542 / 21098 and 4426 / 20902; explain why frequency lift and conversion difference are not the same.
- Explain aloud why ₹27.82 versus ₹40.30 variable margin is economically unfavorable despite more orders.
- Verify the late-minus-early contrast and explain the meaning of its negative confidence interval. Record your actual work and answers in a study log.

## AI assistance log (truthful)
ChatGPT drafted the ITT SQL, statistical functions, report and independent tests, then executed them with the original dataset. A real validation weakness was identified during review: the first AI-written p-value comparisons allowed an absolute tolerance of 1e-14. For tiny p-values (such as 5.5e-48), a mistaken output of zero could pass that test. The checks were corrected to require a relative match to the independent SciPy result, with no absolute tolerance, and rerun successfully. This was a testing flaw, not a change to the reported effect or p-value. The relative-lift confidence interval was also independently recomputed. The student has not confirmed their own execution or understood-code sign-off for Days 1–3; do not claim otherwise. No fabricated errors or personal contributions.
