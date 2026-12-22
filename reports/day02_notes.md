# Day 2 — Unit economics and twelve business questions

## What the figures mean

**Scope:** the 56 launch nights from September 28 to November 22, 2026 local IST. Day 1 cleaning remains the source of delivered-order data.

* GMV is the basket value, not Zippto's revenue. Net GMV is GMV minus the linked refund amount.
* AOV uses gross GMV, not net GMV. On-time orders have delivered minutes less than or equal to promised minutes.
* The cost sheet gives a 22% goods margin on GMV after discount, plus the observed delivery fee. Rider cost is joined by the local hour. Packaging is ₹7 per delivered order.
* Night operations cost ₹2,300 per enabled store per night, even if that store received zero orders. The calendar has 16 enabled stores × 56 nights = 896 store-nights; total cost ₹2,060,800. The actual data has no zero-order store-nights, but the method retains their costs and passes a synthetic zero-night test.
* Cost sheet net revenue does not explicitly deduct refunds. The primary result uses its exact formula, and a clearly labeled sensitivity calculation subtracts 22% of refund amounts. Real-world refund accounting might require additional information.

## Preliminary interpretation (not the final CFO memo)

Night orders contribute **−₹21.52 per order** after all specified costs (−₹631,513.43 in total), versus **+₹97.17 per day order**. Night demand represents 16.89% of post-launch orders. Every city has a negative night margin; Bengaluru is closest to break-even (−₹1.77), Hyderabad has the most negative per-order contribution (−₹52.14). Night orders are more often on time than daytime orders (80.31% vs 66.58%) and the descriptive repeat rate is 85.72% among customers who placed a night order. Neither that repeat rate nor the descriptive free-delivery lift proves that the launch increased loyalty; experimental inference is Day 3.

## How the SQL is structured

1. `post_launch_orders` selects genuine delivered orders in the launch period.
2. `store_nights` creates a store × calendar grid with a LEFT JOIN to night order counts.
3. `order_economics` attaches revenue, variable costs, and a per-order allocation for nonempty store-nights.
4. The city summary combines order totals with the entire fixed-cost ledger (including empty nights). The overall summary is order-weighted, not the average of city averages.
5. `business_questions.sql` contains the 12 requested queries. The experiment query starts from the assignment table so users with zero orders are not silently excluded.

## Five walkthrough questions

1. **Why can't you treat GMV as profit?** GMV is the purchase value; only 22% of the post-discount goods value and the actual delivery fee are revenue per the cost sheet. Rider, packaging and fixed costs must then be subtracted.
2. **Why use a calendar cross join?** An order-based GROUP BY cannot list a store-date with zero orders; the cross join guarantees every enabled store-night and the left join substitutes 0 for missing demand.
3. **Why is the overall night contribution divided by all night orders?** It gives the actual portfolio contribution per order, weighted by demand. The unweighted mean of city margins gives equal weight to unequal order volumes.
4. **Why keep non-buyers in the A/B denominator?** Randomization happens at assignment; dropping the zero-order users conditions on behavior after assignment and biases the comparison.
5. **How did you validate the SQL?** Independent Pandas calculations recalculated all 12 outputs and all eight city-band margins, matched the raw duplicate/UTC counts, and simulated an empty store-night. Deleting its orders inside a transaction did not remove the ₹2,300 fixed cost; the transaction was rolled back.

## Your verification exercise (35–45 minutes)

1. Run both Day 2 commands in the README using the private ZIP.
2. Read questions Q06 and Q12 in the SQL file.
3. From the printed night totals, calculate (3,336,581.57 − 1,701,894 − 205,401 − 2,060,800) / 29,343 by hand.
4. Explain why `COUNT(*)` on the assignment table is different from counting purchasing customers; compare 15,754/21,098 with 13,589/20,902.
5. Record your own result and a screenshot or notes in your local study log. Make a genuine verification commit only after you run the tests; do not claim that you wrote or ran the generated code if you have not.

## AI usage and verification log

ChatGPT inspected the supplied formula and designed the SQLite views and queries, built and executed the local database, and ran the independent calculation tests. The student has not yet independently signed off on Day 1 or Day 2. One potentially misleading interpretation was explicitly avoided: treating the refunded GMV as part of the supplied net revenue calculation would silently change Q06's stated formula. That is handled as a separately labeled sensitivity scenario, not reported as a detected AI mistake. No AI mistake is invented. If manual review or later tests reveal a reproducible error, log the original suggestion, correction and evidence. The experiment numbers here are descriptive only, with causal/statistical evaluation postponed to Day 3.
