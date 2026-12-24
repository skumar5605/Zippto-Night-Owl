"""Build public aggregates from the private Day 2 database.

No order-, customer-, or rider-level rows are exported. The repeat-rate
lookup stores exact counts for each supported filter combination.
"""
import argparse
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
WEEKS = list(range(9, 17))
ALL = "All"
KEYS = ["city", "store_id", "week", "hour_band", "experiment_group"]
SUMS = ["orders", "gmv", "net_gmv", "refunds", "net_revenue", "rider_cost",
        "packaging_cost", "store_cost", "on_time_orders"]


def build_cube(conn):
    cube = pd.read_sql_query("""
        SELECT city, store_id, week, hour_band, experiment_group,
               COUNT(*) AS orders, SUM(gmv) AS gmv, SUM(net_gmv) AS net_gmv,
               SUM(refund_amount) AS refunds, SUM(net_revenue) AS net_revenue,
               SUM(rider_cost) AS rider_cost, SUM(packaging_cost) AS packaging_cost,
               SUM(allocated_store_cost) AS store_cost,
               SUM(on_time) AS on_time_orders
        FROM order_economics GROUP BY city, store_id, week, hour_band, experiment_group
    """, conn)
    # Costs of empty store-nights are not in the order-level allocation.
    # Assign them across arms by their overall shares of assigned users,
    # then keep the zero-order cost rows so all filtered totals reconcile.
    empty = pd.read_sql_query("""
        SELECT city, store_id, week, SUM(fixed_cost) AS store_cost
        FROM store_nights WHERE order_count=0 GROUP BY city, store_id, week
    """, conn)
    shares = pd.read_sql_query("""
        SELECT experiment_group, COUNT(*) * 1.0 /
               (SELECT COUNT(*) FROM assignments) AS share
        FROM assignments GROUP BY experiment_group
    """, conn)
    if not empty.empty:
        empty = empty.merge(shares, how="cross")
        empty["hour_band"] = "night"
        empty["store_cost"] *= empty["share"]
        for column in SUMS:
            if column != "store_cost":
                empty[column] = 0
        cube = pd.concat([cube, empty[KEYS+SUMS]], ignore_index=True)
    cube = cube.groupby(KEYS, as_index=False)[SUMS].sum()
    cube[["orders", "on_time_orders"]] = cube[["orders", "on_time_orders"]].astype(int)
    return cube.sort_values(KEYS).reset_index(drop=True)


def repeat_lookup(conn):
    orders = pd.read_sql_query("""
        SELECT customer_id, city, week, hour_band, COUNT(*) AS n
        FROM post_launch_orders GROUP BY customer_id, city, week, hour_band
    """, conn)
    users = pd.read_sql_query("SELECT customer_id, experiment_group FROM assignments", conn)
    if not users.customer_id.is_unique:
        raise ValueError("Assignment ID must be unique")
    user_index = pd.Index(users.customer_id)
    codes = user_index.get_indexer(orders.customer_id)
    if (codes < 0).any():
        raise ValueError("Unassigned customer in orders")
    orders["code"] = codes
    result = []
    for city in [ALL]+sorted(orders.city.unique()):
        for band in [ALL, "day", "night"]:
            selected = orders
            if city != ALL:
                selected = selected[selected.city.eq(city)]
            if band != ALL:
                selected = selected[selected.hour_band.eq(band)]
            # Rows = assigned users, columns = dataset weeks.
            matrix = np.zeros((len(users), len(WEEKS)), dtype=np.int32)
            np.add.at(matrix, (selected.code.to_numpy(), selected.week.to_numpy()-WEEKS[0]),
                      selected.n.to_numpy())
            prefix = np.column_stack([np.zeros(len(users), dtype=np.int32), matrix.cumsum(axis=1)])
            for group in [ALL]+sorted(users.experiment_group.unique()):
                mask = np.ones(len(users), dtype=bool) if group == ALL else users.experiment_group.eq(group).to_numpy()
                for i, start in enumerate(WEEKS):
                    for j in range(i, len(WEEKS)):
                        count = (prefix[:, j+1]-prefix[:, i])[mask]
                        result.append([city, band, group, start, WEEKS[j],
                                       int((count > 0).sum()), int((count >= 2).sum())])
    return pd.DataFrame(result, columns=["city","hour_band","experiment_group","week_start",
                                         "week_end","customers","repeat_customers"])


def export(conn, output):
    output.mkdir(parents=True, exist_ok=True)
    cube, repeats = build_cube(conn), repeat_lookup(conn)
    cube.to_csv(output/"order_summary.csv", index=False, float_format="%.8f")
    repeats.to_csv(output/"repeat_lookup.csv", index=False)
    metadata = {"period_start":"2026-09-28","period_end":"2026-11-22","timezone":"Asia/Kolkata",
                "weeks":WEEKS,"cube_rows":len(cube),"repeat_lookup_rows":len(repeats),
                "method":"Aggregated delivered orders only; no customer or order identifiers.",
                "repeat_definition":"Customers with >=2 orders / customers with >=1 order inside the selected slice."}
    (output/"metadata.json").write_text(json.dumps(metadata, indent=2))
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("database",type=Path)
    parser.add_argument("--output",type=Path,default=ROOT/"dashboard_data")
    args=parser.parse_args()
    if not args.database.is_file():
        raise SystemExit("Build the Day 2 database first.")
    with sqlite3.connect(args.database) as conn:
        export(conn,args.output)
