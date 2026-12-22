"""Independent pandas calculations for all 12 SQL answers + zero-night test."""
import argparse
import json
import math
import sqlite3
from pathlib import Path
from zipfile import ZipFile

import pandas as pd


def close(actual, expected, digits=2):
    assert math.isclose(actual, expected, rel_tol=0, abs_tol=0.51 * 10**(-digits)), (actual, expected)


def verify(zip_path, db_path):
    # Start with the cleaned table written by Day 1 logic, but recalculate all
    # metrics independently of the SQL views and compare to the SQL outputs.
    conn = sqlite3.connect(db_path)
    answers = {a["number"]: a["rows"] for a in json.loads(
        (db_path.parent / "answers.json").read_text())}
    orders = pd.read_sql_query("SELECT * FROM orders", conn)
    with ZipFile(zip_path) as archive:
        raw = pd.read_csv(archive.open("orders.csv"), usecols=["order_id", "created_at"])
        stores = pd.read_csv(archive.open("stores.csv"))
        assigned = pd.read_csv(archive.open("experiment_assignment.csv"))
        rider = pd.read_csv(archive.open("cost_rider_by_hour.csv")).set_index("hour")
        params = json.load(archive.open("cost_sheet.json"))
    # Compute local hour directly from normalized timestamps, not the SQL band.
    time = pd.to_datetime(orders["created_at_ist"])
    post = orders.loc[time.ge("2026-09-28")].copy()
    post["hour_band"] = time[post.index].dt.hour.lt(4).map({True: "night", False: "day"})
    night = post[post.hour_band.eq("night")]
    enabled = stores[stores.night_enabled]
    total_nights = (pd.Timestamp("2026-11-22") - pd.Timestamp("2026-09-28")).days + 1
    fixed_per_night = params["night_store_cost_per_store_per_night_inr"]
    fixed_by_city = enabled.groupby("city").size() * total_nights * fixed_per_night
    post["variable_margin"] = (
        params["gross_margin_on_goods"] * (post.gmv - post.discount) + post.delivery_fee
        - time[post.index].dt.hour.map(rider.rider_cost_per_order)
        - params["packaging_cost_per_order"]
    )

    assert answers[1][0]["delivered_orders"] == len(orders) == 316981
    city_gmv = (post.gmv - post.refund_amount).groupby(post.city).sum().sort_values(ascending=False)
    assert [r["city"] for r in answers[2]] == list(city_gmv.index)
    for rank, item in enumerate(answers[2], 1):
        assert item["rank"] == rank
        close(item["net_gmv_inr"], city_gmv[item["city"]])
    q3 = answers[3][0]
    assert q3["night_orders"] == len(night) and q3["all_orders"] == len(post)
    close(q3["night_share_pct"], 100*len(night)/len(post), 4)
    for band, rows in post.groupby("hour_band"):
        by_band = lambda q: next(x for x in answers[q] if x["hour_band"] == band)
        close(by_band(4)["aov_inr"], rows.gmv.mean())
        close(by_band(5)["on_time_pct"], 100*(rows.delivered_minutes <= rows.promised_minutes).mean(), 4)
        fixed = fixed_by_city.sum() if band == "night" else 0
        margin = rows.variable_margin.sum() - fixed
        assert by_band(6)["orders"] == len(rows)
        close(by_band(6)["total_margin_inr"], margin)
        close(by_band(6)["margin_per_order_inr"], margin/len(rows))
        close(by_band(9)["refund_pct"], 100*rows.refund_amount.sum()/rows.gmv.sum(), 4)

    # Verify all eight city/band margin results, not just the worst city.
    city_margin = {}
    for (city, band), rows in post.groupby(["city", "hour_band"]):
        fixed = fixed_by_city[city] if band == "night" else 0
        total = rows.variable_margin.sum() - fixed
        sql = conn.execute("SELECT orders, contribution_margin, margin_per_order, store_cost "
                           "FROM unit_economics_city WHERE city=? AND hour_band=?", (city, band)).fetchone()
        assert sql[0] == len(rows)
        close(sql[1], total)
        close(sql[2], total/len(rows))
        close(sql[3], fixed)
        if band == "night":
            city_margin[city] = total/len(rows)
    worst = min(city_margin, key=city_margin.get)
    assert answers[7][0]["city"] == worst
    close(answers[7][0]["margin_per_order_inr"], city_margin[worst])
    counts = night.groupby("customer_id").size()
    q8 = answers[8][0]
    assert q8["night_customers"] == len(counts) and q8["repeat_customers"] == int(counts.ge(2).sum())
    close(q8["repeat_pct"], 100*counts.ge(2).mean(), 4)
    assert answers[10][0]["duplicate_rows_removed"] == raw.order_id.duplicated().sum() == 3702
    assert answers[11][0]["raw_utc_rows"] == raw.created_at.str.endswith("Z").sum() == 102224
    assigned["night_orders"] = assigned.customer_id.map(counts).fillna(0)
    groups = assigned.groupby("experiment_group").night_orders.agg(["size", "sum", "mean"])
    q12 = answers[12][0]
    for prefix, group in [("free", "free_delivery"), ("control", "control")]:
        assert q12[prefix+"_users"] == groups.loc[group, "size"]
        assert q12[prefix+"_night_orders"] == groups.loc[group, "sum"]
        close(q12[prefix+"_orders_per_user"], groups.loc[group, "mean"], 6)
    close(q12["lift_pct"], 100*(groups.loc["free_delivery", "mean"]/groups.loc["control", "mean"]-1), 4)
    assert sum(q12[k] for k in ["free_night_orders", "control_night_orders"]) == len(night)
    n, zeros, total = conn.execute(
        "SELECT COUNT(*), SUM(order_count=0), SUM(fixed_cost) FROM store_nights").fetchone()
    assert n == len(enabled)*total_nights == 896
    assert total == fixed_by_city.sum() == 2060800
    assert zeros == 0  # supplied data; synthetic case below

    # The allocated amount plus the costs of empty nights must reconcile.
    allocated = conn.execute("SELECT SUM(allocated_store_cost) FROM order_economics").fetchone()[0]
    empty_cost = conn.execute("SELECT COALESCE(SUM(fixed_cost),0) FROM store_nights WHERE order_count=0").fetchone()[0]
    close(allocated + empty_cost, total)

    # Simulate a real edge case without modifying persistent data.
    # Delete all night orders at one store on one date in a transaction.
    store, date, count = conn.execute(
        "SELECT store_id, order_date, order_count FROM store_nights "
        "WHERE order_count > 0 ORDER BY store_id, order_date LIMIT 1").fetchone()
    before = conn.execute("SELECT contribution_margin FROM unit_economics_band WHERE hour_band='night'").fetchone()[0]
    lost_variable = conn.execute(
        "SELECT SUM(margin_before_store) FROM order_economics WHERE store_id=? AND order_date=? AND hour_band='night'",
        (store, date)).fetchone()[0]
    try:
        conn.execute("BEGIN")
        conn.execute("DELETE FROM orders WHERE store_id=? AND order_date=? AND hour_band='night' AND since_launch=1",
                     (store, date))
        assert conn.execute(
            "SELECT order_count, fixed_cost FROM store_nights WHERE store_id=? AND order_date=?",
            (store, date)).fetchone() == (0, fixed_per_night)
        assert conn.execute("SELECT SUM(fixed_cost) FROM store_nights").fetchone()[0] == total
        after = conn.execute("SELECT contribution_margin FROM unit_economics_band WHERE hour_band='night'").fetchone()[0]
        close(after, before-lost_variable)
        allocated = conn.execute("SELECT SUM(allocated_store_cost) FROM order_economics").fetchone()[0]
        empty_cost = conn.execute("SELECT SUM(fixed_cost) FROM store_nights WHERE order_count=0").fetchone()[0]
        close(allocated + empty_cost, total)
    finally:
        conn.rollback()
    assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == len(orders)
    conn.close()
    return {"sql_questions_cross_checked": 12, "city_band_rows_cross_checked": 8,
            "duplicate_count_reconciled": True, "utc_count_reconciled": True,
            "real_store_nights": n, "real_zero_order_nights": zeros,
            "total_night_store_cost_inr": total,
            "synthetic_deleted_order_count": count, "synthetic_zero_night_cost_retained_inr": fixed_per_night,
            "synthetic_test_rolled_back": True, "passed": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("zip_path", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = verify(args.zip_path, args.output / "zippto.sqlite")
    (args.output / "day02_validation.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
