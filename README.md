# Zippto Night Owl — Day 1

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
Cleaning implemented and executed against the supplied dataset with validation. User reproduction and sign-off pending. Days 2–7 remain open. See reports/data_quality.json and reports/day01_notes.md.
