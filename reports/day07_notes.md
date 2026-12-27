# Day 7 — Final verification and walkthrough (27 December 2026 IST)

Submission closes at 11:59 PM IST on 27 December. This is the final planned milestone. The student must personally complete the remaining verification and submit.

## Submission links

| Field | Link | Verification |
|---|---|---|
| GitHub repository | https://github.com/skumar5605/Zippto-Night-Owl | GitHub reports public, main branch. The repository matches GitHub's created-on-or-after-21-Dec-2026 search. Day 1 commit timestamp is 21 Dec 2026 18:52 IST. |
| Streamlit dashboard | https://zippto-night-owl-skumar5605.streamlit.app/ | Opened live on 27 Dec in the owner browser. All-city night values: 29,343 orders; AOV ₹475.08; CM/order −₹21.52; repeat 85.72%; on-time 80.31%. Hyderabad filter: 5,061 orders; CM/order −₹52.14. Previously configured public; logged-out test is still required. |
| PDF report | https://github.com/skumar5605/Zippto-Night-Owl/blob/main/reports/Zippto_Night_Owl_Report.pdf | Latest 10-page PDF fetched from the public repo; local copy matches Git blob fe2d9d02022c6ccf22a62976f4be757cdbfbc55b. CFO memo on page 1; all 12 question headings and exact SQL query texts present; grayscale styling and footer removal preserved. |

## Final verification

- The original private ZIP SHA-256 matches the Day 6 validation record: `51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e`.
- Before today's notes, all 45 checkpoint files matched the repository's Git blob hashes at `0dbdd275ae8973b5cec8ca26c59667755254d37d`. No analytic code or raw data was added today.
- Today's focused rerun of `src/build_economics.py` and `tests/check_economics.py` succeeded: all 12 questions and 8 city/hour-band rows cross-checked against independent calculations. All 3 regenerated JSON objects (answers, unit economics, Day 2 validation) matched the published outputs exactly. Store costs covered 896 store-nights; zero real empty nights; the synthetic empty-night test retained ₹2,300 and rolled back.
- Day 6 already reran all five test suites, tested Streamlit locally, and reproduced the experiment, cleaning, bonus and dashboard aggregate outputs; the analytical code, tests, and snapshots are unchanged since then. See [Day 6 validation](day06_validation.json).
- PDF text was inspected: each of the 12 SQL query strings in the answer table matches the PDF after removing whitespace. The public report is unchanged; retain the user's black/grayscale design and footer removal.
- The official answer key was not supplied and local tests are not official grading. The student's independent verification and anonymous browser test have not been recorded.

## Final results at a glance

| Metric | Day | Night |
|---|---:|---:|
| Delivered orders since launch | 144,383 | 29,343 |
| Average order value | ₹575.30 | ₹475.08 |
| On-time delivery | 66.58% | 80.31% |
| Contribution per order | ₹97.17 | −₹21.52 |
| Refund rate (GMV) | 1.81% | 2.72% |

316,981 cleaned delivered orders across 16 weeks; night share since launch = 16.8904%; night repeat rate = 85.7159%; total night contribution = −₹631,513.43. Hyderabad has the lowest night CM/order (−₹52.14). Free delivery raised night orders per assigned user from 0.650129 to 0.746706 (+14.8550%, 95% CI 10.09–19.83%), while reducing variable contribution per assigned user by ₹12.48 (95% CI −₹14.16 to −₹10.80). Recommendation: end blanket fee waiver and test capped, targeted alternatives; evaluate store staffing, particularly Hyderabad and Gurugram. Do not generalize the experiment into the effect of opening or closing night service.

## Five practice questions for the 20-minute walkthrough

1. **What did you clean and why?** Convert timestamp strings ending in Z from UTC to IST (add 5:30), keep already-local timestamps local, normalize city spellings, check and deduplicate order IDs, exclude tests/cancels, attach each unique negative refund to its original order. This avoids counting refunds as separate sales. Raw 340,249; duplicate extra rows 3,702; raw UTC 102,224; cleaned delivered 316,981. Night means 00:00 inclusive to 04:00 exclusive IST.
2. **How is margin calculated, including a store with no orders?** The cost-sheet revenue formula is 22% × (GMV − discount) + delivery fee. Subtract rider costs by hour, packaging, and fixed night-store costs. Use the enabled-store × date calendar so every one of the 16 × 56 = 896 store-nights costs ₹2,300 whether or not it has orders. Net GMV is GMV minus refunds; a separate refund sensitivity does not redefine the official cost-sheet margin. (₹3,336,581.57 − ₹3,968,095.00) / 29,343 = −₹21.52.
3. **Why is the experiment denominator all assigned users?** The randomization is by user, including non-buyers. LEFT JOIN assignments to customer counts with zero for missing orders. 15,754/21,098 versus 13,589/20,902, giving relative lift = (0.746706/0.650129 − 1) × 100 ≈ 14.855%. Conversion instead asks whether a user made at least one purchase; frequency asks how many they made. Buyer-only comparison would select on a post-treatment outcome.
4. **Could the experiment be wrong?** Balance checks (SRM p=.339, city p=.493, maximum absolute standardized mean difference .031) do not establish perfect randomization; they show no detected imbalance. User-level confidence intervals account for repeated orders by the same assigned user. Frequency CI excludes zero but conversion and AOV CIs include zero; lower contribution is a material tradeoff. Frequency lift drops from 36.57% in week 9 to −0.03% in week 16, consistent with novelty, not proof of durable habit. Shared costs, multiple exploratory comparisons, interference, and limited duration matter. There is no pre-launch randomized no-service group.
5. **Where did AI make a real mistake and how was it checked?** An early p-value assertion used absolute tolerance 1e-14, which could accept zero for a very small positive p-value. AI corrected it to a relative-only check against the independent SciPy result and reran the tests without changing point estimates. The bonus router also misread “worst city for Pune” as All; it was fixed and regression-tested. The student should independently inspect these fixes in `tests/check_experiment.py` and `tests/check_bonus.py`, reproduce them, and describe their own actual review honestly.

## Before submitting — personal task (45–60 minutes)

From a local copy of the repo, keep the competition ZIP private. First install dependencies and run:
```bash
pip install -r requirements.txt
python src/build_economics.py path/to/dataset.zip --output output
python tests/check_economics.py path/to/dataset.zip output
```
Open `output/answers.json` and verify Q1, Q6 and Q12 yourself. Calculate the Q12 ratios by hand. Read the code around timestamp conversion, fixed store-night calendar, and user-level LEFT JOIN. Then open all three submission links in an incognito window. Confirm the report PDF opens and the dashboard does not require login. Select Hyderabad / Night / Weeks 9–16 / All groups and check 5,061 orders and −₹52.14; try the week, hour band, group and store drill-down controls. Reset filters. Record exactly which checks you personally completed.

- [x] Public GitHub repository and qualifying creation-date search.
- [x] 12 SQL queries and answers independently cross-checked; CFO memo and AI judgment included.
- [x] Live dashboard verified in owner browser; public sharing was enabled.
- [ ] Verify all links anonymously/incognito on a different browser session.
- [ ] Personally run/understand code and answer the walkthrough questions without reading prepared responses.
- [ ] Complete the competition declaration only when accurate. Student alone submits before the deadline.

## Suggested three-line project description (edit to reflect your actual contribution)
Analyzed Zippto’s midnight delivery profitability, customer retention and free-delivery experiment using the supplied 16-week dataset.
Built an AI-assisted Python/SQLite pipeline, validated 12 SQL answers and linked a filterable Streamlit dashboard with a CFO recommendation.
Next, test a capped targeted offer and store staffing changes, measuring contribution per assigned user and sustained night demand.

## AI assistance log — final day
AI rechecked the repository, data hash, PDF report and its SQL text, performed a focused numerical rerun, and opened the live dashboard, observing the city filter change the KPIs. This adds a final verification record without altering analytical conclusions. AI authored the code and analysis with user instructions; the student should not describe AI's checks as their own or claim independent reproduction until actually completed. No competition submission was made by AI.
