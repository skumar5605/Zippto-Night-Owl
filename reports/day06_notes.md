# Day 6 — Final assurance, CFO decision, and deployment readiness

## Evidence and deliverables
- [Final report PDF](Zippto_Night_Owl_Report.pdf): the first page is the CFO memo; the remaining pages cover cleaning, economics, randomization and effects, dashboard, bonus analyses, AI judgment and each of the 12 answers beside its actual SQL.
- [Fresh test summary](day06_validation.json): all prior test suites were rerun from the original private dataset; 5 aggregate JSON reports and the dashboard snapshot were identical to the Day 5 versions.
- [12 questions and SQL](answers.md), [full component breakdown by city and hour band](unit_economics.md), [experiment](experiment.md), [bonus](bonus.md).

## Five walkthrough questions
1. **Why does deduplication come after timezone and city normalization?** Same order IDs can have different timestamp representations and aliases. Normalize first, check repeated IDs agree, then keep one.
2. **How do you ensure a zero-order store-night is not free?** Generate a calendar of every enabled store × every launch night, left-join order counts and keep the fixed cost regardless of demand. Removing all 55 orders from one store-night in a rolled-back test retained ₹2,300.
3. **Why is nighttime losing money?** The night net revenue is ₹3,336,581.57; rider, packaging and fixed store costs sum to ₹3,968,095.00. Difference = −₹631,513.43; divide by 29,343 orders = −₹21.52/order. Refunds reduce net GMV; the stated cost-sheet net revenue formula is separate.
4. **Does free delivery work?** It increases frequency by 14.855% (95% CI 10.09–19.83%); variable contribution falls by ₹12.48/assigned user (CI −₹14.16 to −₹10.80). AOV and conversion CIs include zero. This measures the waiver under launched service, not launch versus no launch.
5. **How did you judge AI's work?** The initial p-value assertion could accept zero for tiny nonzero p-values. Replace absolute tolerance with relative-only checking against SciPy; rerun. A question-router error was caught too: "worst city for Pune" incorrectly used All. Fix and regression-test.

## Personal verification (45–60 minutes)
1. With your private ZIP, run the Day 1 and Day 2 commands in README. Confirm the count and the single synthetic store-night test.
2. Work out the night margin by hand with Q3's values above. Explain why a calendar is necessary rather than grouping only observed orders.
3. Open the experiment report; compute 15,754 / 21,098 and 13,589 / 20,902 and relative lift. Explain the difference between conversion and frequency and what a CI containing zero means.
4. Run app.py; select Hyderabad, Night, all weeks/groups. Verify the displayed −₹52.14/order. Check all filters and a store drill-down in a logged-out browser once deployed.
5. Read the actual code behind these claims, then record what you reproduced and any questions/errors. Do not sign the competition declaration until you can explain the code and results truthfully.

## AI assistance log
AI generated the report from the prior tested analysis and reran the five test suites on 26 Dec 2026 IST. Fresh cleaning, answer, economics, experiment and bonus JSON matched the previous aggregates exactly; the regenerated dashboard snapshot matched byte-for-byte. The 10-page PDF was opened and rendered for layout inspection. The genuine earlier test and router errors are documented above and in Days 3 and 5; they are not fabricated student actions. Official answer key, public hosting, and student-independent verification remain unconfirmed.
