"""Validate the public data and Streamlit UI against Day 2 SQL."""
import argparse
import json
import math
import sqlite3
import sys
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.dashboard_metrics import (get_metrics,filter_orders,grouped_metrics,load_snapshot)
from src.build_dashboard_data import build_cube


def sql_expected(conn, city, band, group, weeks):
    clauses=["week BETWEEN ? AND ?"]
    params=list(weeks)
    for field,value in [("city",city),("hour_band",band),("experiment_group",group)]:
        if value!="All":
            clauses.append(f"{field} = ?")
            params.append(value)
    where=" AND ".join(clauses)
    n,gmv,net,refunds,revenue,rider,packaging,cost,ontime=conn.execute(f"""
        SELECT COUNT(*), COALESCE(SUM(gmv),0), COALESCE(SUM(net_gmv),0),
               COALESCE(SUM(refund_amount),0), COALESCE(SUM(net_revenue),0),
               COALESCE(SUM(rider_cost),0), COALESCE(SUM(packaging_cost),0),
               COALESCE(SUM(allocated_store_cost),0), COALESCE(SUM(on_time),0)
        FROM order_economics WHERE {where}
    """,params).fetchone()
    if band!="day":
        empty=conn.execute("""
            SELECT COALESCE(SUM(fixed_cost),0) FROM store_nights
            WHERE order_count=0 AND week BETWEEN ? AND ?
            """+(" AND city=?" if city!="All" else ""),
            list(weeks)+([] if city=="All" else [city])).fetchone()[0]
        if group!="All":
            share=conn.execute("SELECT COUNT(*)*1.0/(SELECT COUNT(*) FROM assignments) FROM assignments WHERE experiment_group=?",(group,)).fetchone()[0]
            empty*=share
        cost+=empty
    customers,repeats=conn.execute(f"""
        SELECT COUNT(*), COALESCE(SUM(n>=2),0)
        FROM (SELECT COUNT(*) AS n FROM post_launch_orders
              WHERE {where} GROUP BY customer_id)
    """,params).fetchone()
    margin=revenue-rider-packaging-cost
    return {"orders":n,"gmv":gmv,"net_gmv":net,"aov":gmv/n if n else None,
            "margin":margin,"margin_per_order":margin/n if n else None,
            "customers":customers,"repeat_customers":repeats,
            "repeat_rate_pct":100*repeats/customers if customers else None,
            "on_time_pct":100*ontime/n if n else None,
            "refund_rate_pct":100*refunds/gmv if gmv else None,"store_cost":cost}


def compare(got,want):
    for key,v in want.items():
        if v is None:
            assert got[key] is None,(key,got[key],v)
        else:
            assert math.isclose(got[key],v,rel_tol=1e-9,abs_tol=.0001),(key,got[key],v)


def check_sql(db):
    cube,repeats=load_snapshot(ROOT/"dashboard_data")
    assert len(cube)==704 and len(repeats)==1620
    assert not {"customer_id","order_id","rider_id"}.intersection(cube.columns)
    assert not {"customer_id","order_id","rider_id"}.intersection(repeats.columns)
    keys=["city","hour_band","experiment_group","week_start","week_end"]
    assert not repeats.duplicated(keys).any()
    assert repeats.repeat_customers.le(repeats.customers).all()
    # Check all supported lookup keys are usable, including cross-week repeats.
    for key in repeats[keys].itertuples(index=False,name=None):
        get_metrics(cube,repeats,key[0],key[1],key[2],key[3:])
    slices=[("All","All","All",(9,16)),("All","night","All",(9,16)),
            ("All","day","All",(9,16)),("Bengaluru","night","All",(9,16)),
            ("Mumbai","All","All",(9,16)),("Gurugram","night","free_delivery",(9,9)),
            ("Hyderabad","night","control",(13,16)),("All","night","free_delivery",(9,16)),
            ("All","night","control",(9,16)),("All","day","control",(16,16)),
            ("Bengaluru","day","free_delivery",(10,12)),("Mumbai","night","control",(11,15))]
    with sqlite3.connect(db) as conn:
        for city,band,group,weeks in slices:
            got=get_metrics(cube,repeats,city,band,group,weeks)
            want=sql_expected(conn,city,band,group,weeks)
            compare(got,want)
            selected=filter_orders(cube,city,band,group,weeks)
            grouped=grouped_metrics(selected,["city","store_id"])
            assert int(grouped.orders.sum())==want["orders"]
            assert math.isclose(grouped.margin.sum(),want["margin"],abs_tol=.0001)
        # Verify each store drill-down row for a combined-filter slice.
        city,band,group,weeks=slices[10]
        selected=filter_orders(cube,city,band,group,weeks)
        detail=grouped_metrics(selected,["store_id","week"])
        for row in detail.itertuples():
            n,margin=conn.execute("""
                SELECT COUNT(*),SUM(margin_before_store-allocated_store_cost)
                FROM order_economics WHERE store_id=? AND week=? AND hour_band=? AND experiment_group=?
            """,(row.store_id,row.week,band,group)).fetchone()
            assert row.orders==n
            assert math.isclose(row.margin,margin,abs_tol=.0001)
        # Synthetic empty night: full fixed ledger remains; group shares sum to one.
        store,date,week=conn.execute("SELECT store_id,order_date,week FROM store_nights WHERE order_count>0 LIMIT 1").fetchone()
        before=cube.store_cost.sum()
        try:
            conn.execute("BEGIN")
            conn.execute("DELETE FROM orders WHERE store_id=? AND order_date=? AND hour_band='night' AND since_launch=1",(store,date))
            modified=build_cube(conn)
            assert math.isclose(modified.store_cost.sum(),before,abs_tol=.0001)
            exact=conn.execute("SELECT SUM(fixed_cost) FROM store_nights").fetchone()[0]
            assert math.isclose(modified.store_cost.sum(),exact,abs_tol=.0001)
            row=conn.execute("SELECT order_count,fixed_cost FROM store_nights WHERE store_id=? AND order_date=?",(store,date)).fetchone()
            assert row==(0,2300.0)
        finally:
            conn.rollback()
    return {"sql_slices_cross_checked":len(slices),"all_repeat_lookup_keys_checked":len(repeats),
            "store_drilldown_cross_checked":True,"synthetic_empty_night_cost_retained":True,
            "aggregate_snapshot_no_order_customer_rider_ids":True,"min_orders_in_nonempty_cube_cell":int(cube.loc[cube.orders>0,"orders"].min())}


def check_app():
    at=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    assert not at.exception, [x.message for x in at.exception]
    metrics=lambda:{m.label:m.value for m in at.metric}
    assert metrics()["Delivered orders"]=="29,343"
    assert metrics()["Contribution / order"]=="−₹21.52"
    assert metrics()["Repeat rate"]=="85.72%"
    assert metrics()["On-time delivery"]=="80.31%"
    cube,repeats=load_snapshot(ROOT/"dashboard_data")
    # Exercise each control independently and a combined slice.
    cases=[("Bengaluru","night","All",(9,16)),("All","day","All",(9,16)),
           ("All","night","All",(9,9)),("All","night","free_delivery",(9,16)),
           ("Hyderabad","night","control",(13,16)),("All","All","All",(9,16))]
    for city,band,group,weeks in cases:
        at.selectbox(key="filter_city").set_value(city)
        at.selectbox(key="filter_band").set_value(band)
        at.selectbox(key="filter_group").set_value(group)
        at.slider(key="filter_weeks").set_value(weeks)
        at.run()
        assert not at.exception,[x.message for x in at.exception]
        want=get_metrics(cube,repeats,city,band,group,weeks)
        assert metrics()["Delivered orders"]==f"{want['orders']:,}"
        assert metrics()["Repeat rate"]==f"{want['repeat_rate_pct']:.2f}%"
        assert metrics()["On-time delivery"]==f"{want['on_time_pct']:.2f}%"
    store_control=at.selectbox(key="drill_store")
    store=store_control.options[1]
    store_control.set_value(store).run()
    assert not at.exception
    assert at.selectbox(key="drill_store").value==store
    # Verify that store drill-down table only contains the selected store's weekly totals.
    expected=grouped_metrics(cube[cube.store_id.eq(store)],["week","hour_band"])
    detail=at.dataframe[1].value
    assert int(detail.orders.sum())==int(expected.orders.sum())
    return {"streamlit_initial_render":True,"streamlit_filter_cases":len(cases),
            "streamlit_store_selection":True,"streamlit_exceptions":0}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("database",type=Path)
    parser.add_argument("--report",type=Path,default=ROOT/"reports/day04_validation.json")
    args=parser.parse_args()
    result={**check_sql(args.database),**check_app(),"passed":True}
    args.report.write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
