"""Independent checks of cohort, time-series forecast, chat and app regression."""
import argparse
import json
import math
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.dashboard_metrics import load_snapshot
from src.ask_data import answer_question, EXAMPLES
from check_dashboard import check_app, sql_expected


def verify(db):
    bonus=json.loads((ROOT/"reports/bonus.json").read_text())
    experiment=json.loads((ROOT/"reports/experiment.json").read_text())
    b,f=bonus["behavior"],bonus["forecast"]
    with sqlite3.connect(db) as conn:
        orders=pd.read_sql_query("SELECT customer_id,created_at_ist,gmv,week FROM orders",conn)
        users=pd.read_sql_query("SELECT customer_id,experiment_group FROM assignments",conn).set_index("customer_id")
        actual=pd.to_datetime(orders.created_at_ist)
        day=actual.dt.hour.ge(4)
        post=actual.ge("2026-09-28")
        for name,mask in [("pre_day",day&~post),("post_day",day&post),("night",~day&post)]:
            users[name]=orders.loc[mask].groupby("customer_id").size().reindex(users.index).fillna(0)
        users["day_gmv"]=orders.loc[day&post].groupby("customer_id").gmv.sum().reindex(users.index).fillna(0)
        users["change"]=users.post_day-users.pre_day
        for row in b["cohorts"]:
            g=users[users.night.gt(0) if row["cohort"]=="night_user" else users.night.eq(0)]
            assert row["users"]==len(g)
            assert row["pre_day_orders"]==int(g.pre_day.sum())
            assert row["post_day_orders"]==int(g.post_day.sum())
            np.testing.assert_allclose([row["pre_day_orders_per_user"],row["post_day_orders_per_user"],
                                       row["change_day_orders_per_user"],row["post_day_gmv_per_user"],row["post_day_conversion_pct"]],
                                      [g.pre_day.mean(),g.post_day.mean(),g.change.mean(),g.day_gmv.mean(),100*g.post_day.gt(0).mean()])
        assert sum(x["users"] for x in b["cohorts"])==42000
        assert sum(x["post_day_orders"] for x in b["cohorts"])==144383
        assert int(users.night.sum())==29343
        groups=users.groupby("experiment_group")
        for col,key in [("post_day","post_day_orders"),("change","day_order_change")]:
            t,c=groups.get_group("free_delivery")[col],groups.get_group("control")[col]
            test=stats.ttest_ind(t,c,equal_var=False); ci=test.confidence_interval()
            v=b["randomized_exploratory"][key]
            np.testing.assert_allclose([v["difference"],v["p_value"],v["ci_low"],v["ci_high"]],
                                      [t.mean()-c.mean(),test.pvalue,ci.low,ci.high],rtol=1e-8)
        # Independently compute variable margins from the cleaned rows and cost sheet.
        metrics=pd.read_sql_query("""
            SELECT o.customer_id,o.hour_band,
                  p.goods_margin*(o.gmv-o.discount)+o.delivery_fee-r.rider_cost_per_order-p.packaging_cost AS cm
            FROM post_launch_orders o JOIN rider_costs r ON o.hour=r.hour CROSS JOIN cost_parameters p
        """,conn)
        for key,frame in [("day_variable_margin",metrics[metrics.hour_band.eq("day")]),
                          ("total_variable_margin",metrics)]:
            values=frame.groupby("customer_id").cm.sum().reindex(users.index).fillna(0)
            t=values[users.experiment_group.eq("free_delivery")];c=values[users.experiment_group.eq("control")]
            test=stats.ttest_ind(t,c,equal_var=False);ci=test.confidence_interval()
            v=b["randomized_exploratory"][key]
            np.testing.assert_allclose([v["difference"],v["p_value"],v["ci_low"],v["ci_high"]],
                                      [t.mean()-c.mean(),test.pvalue,ci.low,ci.high],rtol=1e-8)
        labels=["last_week","mean_last_three","linear_trend"]
        counts=orders.loc[post&~day].groupby("week").size().sort_index()
        y=counts.to_numpy(dtype=float)
        assert f["historical"]==[{"week":int(w),"night_orders":int(n)} for w,n in counts.items()]
        def expected(train,model,h):
            if model=="last_week": return np.repeat(train[-1],h)
            if model=="mean_last_three": return np.repeat(np.mean(train[-3:]),h)
            fit=stats.linregress(np.arange(len(train)),train)
            return np.maximum(0,fit.intercept+fit.slope*np.arange(len(train),len(train)+h))
        scored=[]
        for r in f["model_comparison"]:
            err=y[4:]-expected(y[:4],r["model"],4)
            mae=np.abs(err).mean()
            scored.append((mae,r["model"]))
            np.testing.assert_allclose([r["validation_mae"],r["validation_rmse"]],
                                      [mae,np.sqrt(np.mean(err**2))])
            rolling=[y[i]-expected(y[:i],r["model"],1)[0] for i in range(3,8)]
            np.testing.assert_allclose(r["rolling_one_step_mae"],np.abs(rolling).mean())
        assert f["selected_model"]==min(scored)[1]
        pred=expected(y,f["selected_model"],4)
        maxerror=max(abs(y[4:]-expected(y[:4],f["selected_model"],4)))
        for i,r in enumerate(f["future"]):
            assert r["forecast_orders"]==round(pred[i])
            assert r["scenario_low"]==math.floor(max(0,pred[i]-maxerror))
            assert r["scenario_high"]==math.ceil(pred[i]+maxerror)
            assert r["start_date"]==(pd.Timestamp("2026-11-23")+pd.Timedelta(weeks=i)).strftime("%Y-%m-%d")
        assert f["total_forecast_orders"]==sum(r["forecast_orders"] for r in f["future"])==14152
        cube,repeats=load_snapshot(ROOT/"dashboard_data")
        ask=lambda q:answer_question(q,cube,repeats,experiment,bonus)
        for q,scope,key,fmt in [
            (EXAMPLES[0],("Mumbai","night","All",(9,12)),"orders",lambda v:f"{v:,}"),
            (EXAMPLES[1],("Bengaluru","night","control",(9,16)),"aov",lambda v:f"₹{v:,.2f}"),
            (EXAMPLES[3],("All","night","free_delivery",(9,16)),"repeat_rate_pct",lambda v:f"{v:.2f}%"),
            ("Net GMV for Hyderabad day weeks 13-16",("Hyderabad","day","All",(13,16)),"net_gmv",lambda v:f"₹{v:,.2f}")
        ]:
            expected_value=fmt(sql_expected(conn,*scope)[key])
            assert expected_value in ask(q),(q,ask(q),expected_value)
        assert "Hyderabad" in ask(EXAMPLES[2])
        assert "14.855%" in ask(EXAMPLES[4])
        assert "3.4391" in ask(EXAMPLES[5])
        assert "14,152" in ask(EXAMPLES[6])
        assert "not supported" in ask("How many night orders in Pune?")
        assert "not supported" in ask("Forecast in Pune")
        assert "not supported" in ask("worst city for Pune")
        assert "one city" in ask("GMV in Mumbai and Bengaluru")
        assert "9 through 16" in ask("GMV week 22")
        assert "full randomized population" in ask("experiment lift in Mumbai")
        assert "aggregate analytics" in ask("show raw order IDs")
        assert "Ask one supported metric" in ask("tell me a joke")
        # Never substitute frequency for conversion or silently widen a filter.
        conversion = ask("What is the free delivery conversion lift?")
        assert "+0.35 percentage points" in conversion and "14.855%" not in conversion
        assert "0.746706 vs control 0.650129" in ask("How many night orders per assigned user?")
        assert "5,061" in ask("How many night orders in Hyd?")
        assert "not supported" in ask("Pune night AOV")
        assert "contiguous" in ask("How many night orders in week 9, 11?")
        assert "night demand" in ask("Forecast day demand")
        assert "ranking supports" in ask("Worst city for on-time delivery")
        assert "Experiment readout" in ask("Free delivery AOV lift")
    # Verify mandatory operations interactions still work after adding tabs.
    ui=check_app()
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    assert not app.exception
    assert [t.label for t in app.tabs]==["Operations","Experiment readout","Bonus analysis","Ask the data"]
    app.chat_input(key="ask_input").set_value(EXAMPLES[0]).run()
    assert not app.exception
    assert any("4,555" in x.value and "Source:" in x.value for x in app.markdown)
    return {"cohort_counts_and_metrics_validated":True,"randomized_cross_channel_effects_checked":4,
            "forecast_models_recomputed":3,"forecast_horizon_and_dates_verified":True,
            "chat_sql_questions_checked":4,"chat_other_verified_answers":7,"chat_refusal_cases":13,
            "chat_ui_test_passed":True,"mandatory_dashboard_regression":ui,"passed":True}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("database",type=Path)
    args=parser.parse_args()
    result=verify(args.database)
    (ROOT/"reports/day05_validation.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
