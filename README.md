# Zippto Night Owl

Goal: assess the profitability and customer impact of late-night delivery (00:00 <= IST time < 04:00).

## Run cleaning
1. Install Python 3.10+ and run `pip install -r requirements.txt`.
2. Keep the original competition ZIP privately on your computer.
3. Run `python src/clean_orders.py path/to/dataset.zip`.
4. Inspect `output/data_quality.json` and `output/clean_orders.csv`.
5. Run `python tests/check_output.py output`.

The output has one row per delivered, non-test order. Refunds are attached to the original order, so a refund is never counted as another order. All time-based analysis must use created_at_ist; the original timestamp/source are retained for traceability.

The raw dataset and generated row-level outputs are excluded from this project archive and git until redistribution rights are confirmed.

## Day 1 status
Cleaning implemented and executed against the supplied dataset with validation. User reproduction and sign-off pending. See Day 2 below for progress. See reports/data_quality.json and reports/day01_notes.md.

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

Day 2 development is complete; user reproduction and sign-off remain pending. Experiment testing (M4) begins Day 3. Dashboard, full report and deployment are not complete.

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

All 42,000 assigned customers are retained, including zero-order users. Frequency is the primary endpoint (Q12); secondary and weekly comparisons are exploratory. AOV and margin per order use ratios of group totals with user-clustered uncertainty. The program publishes only aggregate statistics, not user-level rows. Day 3 results and tests pass; student reproduction remains pending. Day 4 is the dashboard.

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

Day 4: Streamlit AppTest passed initial rendering, six filter scenarios and store drill-down; independent SQL checks passed 12 slices, and local HTTP health returned OK. Public deployment and final submission remain pending. The public app will use the aggregate snapshot rather than requesting or storing the raw data. No public deployment is claimed.
