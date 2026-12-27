# Zippto Night Owl

[Live dashboard](https://zippto-night-owl-skumar5605.streamlit.app/) · [PDF report and CFO memo](reports/Zippto_Night_Owl_Report.pdf) · [12 answers with SQL](reports/answers.md) · [Verification notes](reports/day07_notes.md)

**Night delivery lost ₹21.52 per order across 29,343 deliveries.** Day orders contributed ₹97.17 each. The night loss totaled ₹631,513.43 over the eight weeks from 28 September to 22 November 2026. All four cities recorded negative night contribution, ranging from −₹1.77 in Bengaluru to −₹52.14 in Hyderabad.

Free delivery increased night orders per assigned user by 14.855% (95% CI 10.09% to 19.83%). Variable contribution fell by ₹12.48 per assigned user. Conversion rose by 0.35 percentage points, with a 95% CI from −0.43 to +1.14 points. The experiment measures the waiver under existing night service. It cannot tell us how closing night service would affect overall profits.

**Recommendation** — End the blanket waiver, review overnight staffing in Hyderabad and Gurugram, and test a capped offer in Bengaluru. Track contribution per assigned user alongside demand.

## Explore the results

The Operations tab starts with all cities, night orders, weeks 9–16 and both experiment groups. Select Hyderabad to check 5,061 orders and −₹52.14 per order. Select a store for weekly detail. The experiment tab always covers all 42,000 assigned users.

Night runs from 00:00 inclusive to 04:00 exclusive in IST. The full 16-week dataset contains 316,981 cleaned deliveries, of which 173,726 occurred since launch. The dashboard uses the latter period.

## Run the dashboard without the private ZIP

Tested with Python 3.12. From the repository root run

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Reproduce the analysis

Keep the original ZIP private. Replace `path/to/dataset.zip` below with its location. Run the steps in order. The dashboard and bonus tests use the published aggregate files. Historical daily notes record the status on each development date.

## Run cleaning
1. Install Python 3.10+ and run `pip install -r requirements.txt`.
2. Keep the original competition ZIP privately on your computer.
3. Run `python src/clean_orders.py path/to/dataset.zip`.
4. Inspect `output/data_quality.json` and `output/clean_orders.csv`.
5. Run `python tests/check_output.py output`.

The output has one row per delivered, non-test order. Refunds are attached to the original order, so a refund is never counted as another order. All time-based analysis must use created_at_ist; the original timestamp/source are retained for traceability.

The raw dataset and generated row-level outputs are excluded from this project archive and git until redistribution rights are confirmed.

[Cleaning audit](reports/data_quality.json) · [Cleaning notes](reports/day01_notes.md)

## Day 2 — SQL and unit economics

Use the same dataset ZIP as Day 1. SQLite is built into Python, so no database server is needed.

```bash
python src/build_economics.py path/to/dataset.zip --output output
python tests/check_economics.py path/to/dataset.zip output
```

The first command reuses Day 1's tested cleaning function (no competing cleaning logic), creates a private `output/zippto.sqlite` database with reusable SQL views, and executes all 12 questions. It regenerates only the derived database at that path. The second independently recalculates the metrics in Pandas and temporarily simulates a zero-order store-night inside a rolled-back transaction.

- [Answer table with corresponding SQL](reports/answers.md)
- [Unit-economics breakdown and cost coverage](reports/unit_economics.md)
- [Day 2 notes and five walkthrough questions](reports/day02_notes.md)
- [Validation result](reports/day02_validation.json)
- [SQL views](sql/economics.sql)
- [All 12 SQL statements](sql/business_questions.sql)

Official net revenue follows the cost sheet: 22% × (GMV − discount) + delivery fee. The separate refund sensitivity scenario is not the official metric. The fixed-cost ledger represents all 896 eligible store-nights, independent of demand. All 12 answers and eight city-band rows matched the independent Pandas calculation; the empty-night simulation passed.


## Day 3 — A/B experiment

After Day 2 creates the private SQLite database, run:

```bash
python src/analyze_experiment.py path/to/dataset.zip --output output
python tests/check_experiment.py path/to/dataset.zip output
```

- [Experiment readout: balance, effects, confidence intervals, novelty](reports/experiment.md)
- [Day 3 study notes](reports/day03_notes.md)
- [Independent validation result](reports/day03_validation.json)
- [User-level SQL](sql/experiment.sql)

All 42,000 assigned customers are retained, including zero-order users. Frequency is the primary endpoint (Q12); secondary and weekly comparisons are exploratory. AOV and margin per order use ratios of group totals with user-clustered uncertainty. The program publishes only aggregate statistics, not user-level rows.

## Day 4 — Interactive Streamlit dashboard

The app works without the original ZIP or a login because it reads a public, aggregate-only snapshot built from the verified private Day 2 SQLite data. No raw orders, customers, riders or database are committed.

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

Operations defaults to night orders across all cities, weeks 9–16 and all experiment groups. Select one city or All, one hour band or All, a contiguous week range, and one group or All. All six operational KPIs, charts, and drill-down tables respect these filters. Store selection narrows only the lower weekly detail. The separate experiment tab explicitly retains the full randomized population so filtered descriptive charts are not confused with the ITT test.

- [Dashboard app](app.py)
- [Metric functions](src/dashboard_metrics.py)
- [Aggregate export builder](src/build_dashboard_data.py)
- [Day 4 notes](reports/day04_notes.md)
- [Dashboard validation](reports/day04_validation.json)

To regenerate the public snapshot from a private copy of the supplied data:

```bash
python src/build_economics.py path/to/dataset.zip --output output
python src/build_dashboard_data.py output/zippto.sqlite
python tests/check_dashboard.py output/zippto.sqlite
```

The data snapshot has 704 city/store/week/hour-band/group aggregate records and 1,620 exact repeat-rate lookup rows for the supported filter combinations. By design, no customer/order/rider IDs or raw rows are included. The cost ledger reconciles even if a store-night has no orders; the empty cost is assigned to experiment arms in proportion to their overall assigned-user counts. In the actual data there are no empty store-nights. The dashboard computes weighted ratios from totals (not arithmetic means of rates). Repeat rate is recalculated for the whole filtered slice via the exact lookup.


## Day 5 — Bonus analyses and ask-the-data helper

After the mandatory dashboard passed, two additional analyses were calculated from the same private database. The dashboard now includes **Bonus analysis** and **Ask the data** tabs. The existing Operations and Experiment tabs are unchanged.

```bash
python src/analyze_bonus.py output/zippto.sqlite
python tests/check_bonus.py output/zippto.sqlite
python -m streamlit run app.py
```

- [Customer behavior and forecast report](reports/bonus.md)
- [Day 5 practice and AI verification notes](reports/day05_notes.md)
- [Bonus validation](reports/day05_validation.json)
- [User-level cohort SQL](sql/bonus_behavior.sql)

The night-user cohort is defined by observed post-launch night purchases. Daytime orders per assigned user are nearly identical in the two cohorts (3.4391 vs 3.4373); the comparison is descriptive and does not establish a launch effect. Exploratory randomized daytime and combined-margin outcomes are also provided.

The four-week forecast originates at the dataset cutoff (22 Nov 2026), not the current date. Three simple models were compared on a four-week validation horizon, then the winning last-week baseline was refit on all eight observed launch weeks. Scenario bounds use the maximum validation error; they are not a calibrated prediction interval. The forecast is a historical exercise, not actual observed demand for weeks 17–20.

The ask-the-data helper is deliberately a deterministic, rule-based router over verified aggregate metrics, not an LLM. It supports one metric and a defined filter scope, refuses unsupported/ambiguous requests, and never executes arbitrary SQL or accesses raw records. No API key or external AI service is required. It can answer the examples on the app; the competition may award a chatbot bonus differently if it expects a generative model.


## Day 6 — Final report and comprehensive validation (26 Dec 2026)

- [Final decision report (PDF, CFO memo on page 1)](reports/Zippto_Night_Owl_Report.pdf)
- [Full rerun and environment summary](reports/day06_validation.json)
- [Day 6 walkthrough and personal verification tasks](reports/day06_notes.md)

All five test suites passed again against the original private dataset. The five analytical JSON outputs matched the previous values exactly; the regenerated dashboard data matched the committed snapshot byte-for-byte. The report includes the answer queries and two genuine AI errors corrected by tests. The student's personal verification is not yet confirmed.

## Final checks and AI assistance

Streamlit Community Cloud serves `app.py` from `main`. The owner session displayed the expected all-city and Hyderabad results. Separate signed-out access and independent student review remain unconfirmed. No official answer key was available.

The final rerun reproduced the five analytical JSON files and the dashboard snapshot byte for byte. All 12 SQL queries matched the PDF after whitespace normalization. Dashboard tests covered 12 SQL comparisons, 1,620 repeat lookup keys, six UI filter cases and store selection.

AI assisted with the analysis, implementation, testing and report. The [walkthrough](reports/day07_notes.md) documents the review process. In the final audit, asking about conversion lift returned frequency lift and an unsupported city at the start of a question could default to all cities. The rule-based helper now distinguishes these outcomes and rejects unsupported wording more conservatively. [Regression tests](tests/check_bonus.py) cover these cases. Use the displayed examples for supported phrasing.
