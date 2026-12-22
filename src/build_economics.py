"""Create a private SQLite database and answer the 12 brief questions."""
import argparse
import json
import re
import sqlite3
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from clean_orders import clean_orders, LAUNCH

ROOT = Path(__file__).resolve().parents[1]
LAST_DATE = pd.Timestamp("2026-11-22")  # end of week 16, inclusive


def build_database(zip_path, connection):
    orders, audit = clean_orders(zip_path)
    with ZipFile(zip_path) as archive:
        raw = pd.read_csv(archive.open("orders.csv"), usecols=["order_id", "created_at"])
        stores = pd.read_csv(archive.open("stores.csv"))
        assignments = pd.read_csv(archive.open("experiment_assignment.csv"))
        rider_costs = pd.read_csv(archive.open("cost_rider_by_hour.csv"))
        costs = json.load(archive.open("cost_sheet.json"))

    if orders["order_date"].max() != LAST_DATE:
        raise ValueError("Unexpected observation end date; review calendar.")
    if not assignments["customer_id"].is_unique or not stores["store_id"].is_unique:
        raise ValueError("Master table key is not unique.")
    if set(rider_costs["hour"]) != set(range(24)) or not rider_costs["hour"].is_unique:
        raise ValueError("Need one rider cost for each hour.")
    night_orders = orders.loc[orders["since_launch"] & orders["hour_band"].eq("night")]
    enabled = stores.loc[stores["night_enabled"], "store_id"]
    if not night_orders["store_id"].isin(enabled).all():
        raise ValueError("Night order outside enabled store list; investigate.")

    # SQLite stores dates as text. ISO format preserves chronological sorting.
    dates = pd.date_range(LAUNCH, LAST_DATE, freq="D")
    calendar = pd.DataFrame({"order_date": dates.strftime("%Y-%m-%d"),
                             "week": (dates - pd.Timestamp("2026-08-03")).days // 7 + 1})
    parameters = pd.DataFrame([{
        "goods_margin": costs["gross_margin_on_goods"],
        "packaging_cost": costs["packaging_cost_per_order"],
        "night_store_cost": costs["night_store_cost_per_store_per_night_inr"],
    }])
    orders["order_date"] = orders["order_date"].dt.strftime("%Y-%m-%d")
    tables = {"orders": orders, "raw_order_keys": raw, "stores": stores,
              "assignments": assignments, "rider_costs": rider_costs,
              "calendar": calendar, "cost_parameters": parameters}
    for name, table in tables.items():
        table.to_sql(name, connection, index=False, if_exists="replace")
    connection.executescript("""
        CREATE UNIQUE INDEX ix_order ON orders(order_id);
        CREATE INDEX ix_night ON orders(since_launch, hour_band, store_id, order_date);
        CREATE INDEX ix_customer ON orders(customer_id);
        CREATE UNIQUE INDEX ix_assignment ON assignments(customer_id);
    """)
    connection.executescript((ROOT / "sql/economics.sql").read_text())
    return audit


def read_questions():
    """Parse numbered comments; each block contains exactly one SQL query."""
    text = (ROOT / "sql/business_questions.sql").read_text()
    parts = re.split(r"^-- Q(\d\d) (.+)$", text, flags=re.MULTILINE)
    return [(int(parts[i]), parts[i+1], parts[i+2].strip())
            for i in range(1, len(parts), 3)]


def sql_results(connection):
    results = []
    for number, question, query in read_questions():
        frame = pd.read_sql_query(query, connection)
        results.append({"number": number, "question": question, "sql": query,
                        "rows": json.loads(frame.to_json(orient="records"))})
    return results


def markdown_table(frame):
    """Simple markdown without optional tabulate dependency."""
    headers = list(frame.columns)
    def format_value(value):
        if pd.isna(value):
            return "N/A"
        return f"{value:,.2f}" if isinstance(value, float) else str(value)
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in frame.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(format_value(v) for v in row) + " |")
    return "\n".join(lines)


def write_reports(connection, audit, output):
    answers = sql_results(connection)
    lines = ["# The 12 business questions — Day 2", "",
             "All answers are calculated from the supplied dataset. Q01, Q10 and Q11 cover the full file; other questions cover 28 Sep–22 Nov 2026 IST. INR throughout.", "",
             "The query snippets use the views in sql/economics.sql. The complete executable SQL is in sql/business_questions.sql.", "",
             "| Question | Answer | SQL query |", "|---|---|---|"]
    for item in answers:
        answer = "<br>".join("; ".join(f"{k}: {v}" for k, v in row.items())
                              for row in item["rows"])
        sql = " ".join(item["sql"].split())
        lines.append(f"| Q{item['number']:02d}. {item['question']} | {answer} | `{sql}` |")
    (output / "answers.md").write_text("\n".join(lines) + "\n")
    (output / "answers.json").write_text(json.dumps(answers, indent=2))
    city = pd.read_sql_query("SELECT * FROM unit_economics_city ORDER BY city, hour_band", connection)
    band = pd.read_sql_query("SELECT * FROM unit_economics_band ORDER BY hour_band", connection)
    ledger = pd.read_sql_query("""
        SELECT city, COUNT(*) AS store_nights,
               SUM(CASE WHEN order_count = 0 THEN 1 ELSE 0 END) AS zero_order_nights,
               SUM(fixed_cost) AS fixed_cost
        FROM store_nights GROUP BY city ORDER BY city
    """, connection)
    cols = ["hour_band", "orders", "gmv", "discounts", "delivery_fees", "net_revenue",
            "rider_cost", "packaging_cost", "store_cost", "contribution_margin", "margin_per_order"]
    unit = ["# Unit economics (28 Sep–22 Nov 2026 IST)", "",
            "INR, unrounded calculations; only the displayed table is rounded.",
            "Net revenue = 0.22 × (GMV − discounts) + delivery fees (exact cost sheet definition).",
            "Contribution = net revenue − hourly rider cost − packaging − full night store cost.",
            "Refunds reduce net GMV and are separately reported; the supplied net revenue formula does not subtract them. Do not silently change the competition definition.", "",
            "## By hour band", markdown_table(band[cols]), "",
            "## By city and hour band", markdown_table(city[["city"] + cols]), "",
            "## Store-night coverage", markdown_table(ledger), "",
            "Fixed costs come from the complete store-night calendar, including any zero-order night. Per-order allocation is only for order-level exploration; the ledger is authoritative for total contribution.", "",
            "## Refund-sensitive scenario (not the official Q06 formula)",
            "If the 22% goods margin were also lost on refunded GMV, subtract 0.22 × refunds from total contribution. This is a sensitivity check only, not an accounting claim.",
            markdown_table(band.assign(refund_sensitive_margin_per_order=(band.contribution_margin-0.22*band.refunds)/band.orders)[["hour_band","refunds","refund_sensitive_margin_per_order"]]), ""]
    (output / "unit_economics.md").write_text("\n".join(unit))
    (output / "unit_economics.json").write_text(json.dumps({
        "city": json.loads(city.to_json(orient="records")),
        "band": json.loads(band.to_json(orient="records")),
        "store_nights": json.loads(ledger.to_json(orient="records")),
    }, indent=2))
    return answers


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("zip_path", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    db = args.output / "zippto.sqlite"
    if db.exists():
        db.unlink()  # regenerate only the private derived database
    with sqlite3.connect(db) as connection:
        audit = build_database(args.zip_path, connection)
        write_reports(connection, audit, args.output)
    print(f"SQLite database and 12 answer queries executed. Results: {args.output}")


if __name__ == "__main__":
    main()
