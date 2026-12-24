# Day 4 — Interactive dashboard

## What was built
A Streamlit dashboard with all six required headline KPIs: delivered orders, gross GMV, AOV, full contribution margin per order, repeat rate and on-time %. Filters are city (one or All), hour band (day/night/All), week (contiguous range) and experiment group (free/control/All). The Operations tab updates all its KPIs, volume/margin trends, city profitability, cost breakdown and store drill-down using the same filtered view. Selecting a store further narrows the weekly detail table only, and that aggregate table is downloadable. The full-population experiment tab is intentionally not filtered; otherwise the causal readout could be mistaken for slice-level inference.

## Data design
- Use the existing SQL order economics and store-night ledger. Aggregate to city/store/week/hour-band/arm with additive counts and financial sums.
- Compute ratios only after summing numerators and denominators. For example, AOV = SUM(GMV)/SUM(orders), not average of AOV values.
- Repeat rate cannot be computed by summing distinct customers across time. Precompute exact counts of customers with >=1 and >=2 orders for each supported filter combination by accumulating per-user weekly order counts privately. Publish only the resulting 1,620 aggregate rows.
- The snapshot has 704 nonempty store/week/segment rows; smallest positive cell contains 55 orders. It contains neither raw order records nor customer/rider/order IDs. Store labels are aggregate dimensions. Actual zero-order store-nights = 0. Synthetic deletion of one store-night's orders retains the total fixed cost: allocate the empty cost proportionally to assigned-user group sizes.
- Post-launch period is Sep 28 to Nov 22 2026 IST. Q01 is all 16 weeks and is deliberately not the operations dashboard's date scope.

## Verified default metrics (night, all cities, all groups, weeks 9–16)
- Orders: 29,343
- Gross GMV: ₹13,940,154.26
- AOV: ₹475.08
- Full contribution / order: −₹21.52
- Repeat rate: 85.72% (7,687 / 8,968)
- On-time: 80.31%

## Verification performed
All 1,620 repeat-lookup combinations are present and usable; 12 varied slices were independently reconciled to SQL (including all-night/day, specific cities, individual arms, week windows, combined filters). Store drill-down totals and a synthetic empty-night cost test passed. Streamlit AppTest passed initial rendering, six filter scenarios and a store selection (no UI exceptions). Local HTTP health returned OK. A real browser screenshot could not be obtained because the installed Chromium launcher had no executable binary; no pixel-level visual approval is claimed. Public deployment is scheduled for the final delivery phase, not claimed here.

## Five walkthrough questions
1. **Why don't you publish raw data with the dashboard?** The competition does not explicitly establish redistribution rights. Aggregated counts and sums support the required filters without exposing row-level orders or customer identifiers.
2. **Why do you store a separate repeat-rate lookup?** Customers can order in multiple weeks or cities. Adding distinct counts across those groups double-counts people. The lookup is computed for the entire supported filter slice and uses exact numerator/denominator counts.
3. **How does a filter affect contribution margin?** It scopes the aggregate rows, then sums net revenue and all costs, including fixed night store cost allocated within the slice, and divides by summed orders. It does not average margins from individual stores.
4. **How do you handle a store-night with zero orders?** The cost ledger remains independent of order activity, and assigns empty-night cost proportionally to assigned-user groups. Zero denominator produces N/A, not zero or infinity.
5. **Why is the experiment tab unfiltered?** Its estimates are for all assigned randomized users, including zero-order users. Operations filtering is descriptive; claiming those slices are randomized experimental effects would require new pre-specified analyses.

## Your practical verification (45 minutes)
1. Pull main or extract the checkpoint and install requirements. Run `python -m streamlit run app.py`.
2. Compare default KPIs with the values above and Day 2 answer table.
3. Select Bengaluru, night, W9–12, free delivery. Confirm all operational KPIs change. Choose a store and verify the lower weekly detail changes; the main KPIs intentionally stay at the selected city/band/week/arm scope.
4. Switch to All cities, Day, All groups, W9–16 and confirm margin/order ₹97.17. Switch to Night and confirm −₹21.52.
5. Run the SQL reconciliation command with your private database. Explain the repeat-rate method and record your own actual verification before submitting.

## AI assistance log (truthful)
ChatGPT drafted the aggregate builder, metric functions, Streamlit layout/charts, and reconciliation/UI tests, then executed them. Initial app code emitted real Streamlit deprecation warnings for the older use_container_width argument; it was corrected to width="stretch", the compatible Streamlit minimum was increased, and UI tests reran successfully. The earlier Day 3 statistical test correction is still documented. Independent user execution/sign-off for Days 1–4 has not been confirmed. No browser screenshot or public live link is claimed.
