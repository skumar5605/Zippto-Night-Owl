"""Day 5: descriptive daytime behavior and a small, auditable demand forecast."""
import argparse
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from analyze_experiment import welch_effect, T, C

ROOT=Path(__file__).resolve().parents[1]
MODELS=["last_week","mean_last_three","linear_trend"]


def behavior(conn):
    users=pd.read_sql_query((ROOT/"sql/bonus_behavior.sql").read_text(),conn)
    if not users.customer_id.is_unique:
        raise ValueError("Expected one row per assigned person")
    users["cohort"]=np.where(users.night_orders>0,"night_user","no_night_order")
    users["day_order_change"]=users.post_day_orders-users.pre_day_orders
    cohorts=[]
    for name,g in users.groupby("cohort",sort=True):
        cohorts.append({"cohort":name,"users":len(g),
                        "pre_day_orders":int(g.pre_day_orders.sum()),
                        "post_day_orders":int(g.post_day_orders.sum()),
                        "pre_day_orders_per_user":float(g.pre_day_orders.mean()),
                        "post_day_orders_per_user":float(g.post_day_orders.mean()),
                        "change_day_orders_per_user":float(g.day_order_change.mean()),
                        "post_day_gmv_per_user":float(g.post_day_gmv.mean()),
                        "post_day_conversion_pct":float(100*g.post_day_orders.gt(0).mean())})
    # The cohort is defined by post-launch behavior: descriptive, not causal.
    n=next(x for x in cohorts if x["cohort"]=="night_user")
    o=next(x for x in cohorts if x["cohort"]=="no_night_order")
    # Exploratory randomized cross-channel guardrail, preserving assigned users.
    effects={}
    for metric in ["post_day_orders","day_order_change","day_variable_margin","total_variable_margin"]:
        t=users.loc[users.experiment_group.eq(T),metric]
        c=users.loc[users.experiment_group.eq(C),metric]
        effects[metric]=welch_effect(t,c)
    return {"cohorts":cohorts,"post_day_orders_per_user_gap":n["post_day_orders_per_user"]-o["post_day_orders_per_user"],
            "change_gap":n["change_day_orders_per_user"]-o["change_day_orders_per_user"],
            "randomized_exploratory":effects,
            "caveat":"Night-user cohorts are defined using post-launch purchases; differences and changes are descriptive, not causal. Randomized cross-channel effects use all assigned users, nominal secondary tests."}


def predict(history,model,horizon=1):
    y=np.asarray(history,dtype=float)
    if len(y)<3:
        raise ValueError("At least three observed weeks required")
    if model=="last_week":
        pred=np.repeat(y[-1],horizon)
    elif model=="mean_last_three":
        pred=np.repeat(y[-3:].mean(),horizon)
    elif model=="linear_trend":
        slope,intercept=np.polyfit(np.arange(len(y)),y,1)
        pred=intercept+slope*np.arange(len(y),len(y)+horizon)
    else:
        raise ValueError("Unknown model")
    return np.maximum(0,pred)


def forecast(conn):
    historical=pd.read_sql_query("""
        SELECT week,COUNT(*) AS night_orders
        FROM post_launch_orders WHERE hour_band='night' GROUP BY week ORDER BY week
    """,conn)
    if historical.week.tolist()!=list(range(9,17)):
        raise ValueError("Expected eight consecutive launch weeks")
    y=historical.night_orders.to_numpy(dtype=float)
    # Fixed origin: first four weeks train, last four are the validation
    # horizon. Also report 1-step rolling-origin MAE as a diagnostic.
    scores=[]
    for model in MODELS:
        validation=predict(y[:4],model,4)
        errors=y[4:]-validation
        rolling=[y[i]-predict(y[:i],model)[0] for i in range(3,len(y))]
        scores.append({"model":model,"validation_mae":float(np.mean(np.abs(errors))),
                       "validation_rmse":float(np.sqrt(np.mean(errors**2))),
                       "rolling_one_step_mae":float(np.mean(np.abs(rolling))),
                       "validation_predictions":validation.tolist(),
                       "validation_errors":errors.tolist()})
    # Match model selection to the requested four-week horizon.
    best=min(scores,key=lambda x:x["validation_mae"])
    points=predict(y,best["model"],4)
    # A transparent empirical scenario band, NOT a confidence interval.
    # Four held-out observed errors are insufficient to estimate coverage.
    max_error=float(max(abs(e) for e in best["validation_errors"]))
    first=pd.Timestamp("2026-11-23")
    future=[]
    for i,v in enumerate(points):
        start=first+pd.Timedelta(weeks=i)
        future.append({"week":17+i,"start_date":start.strftime("%Y-%m-%d"),
                       "end_date":(start+pd.Timedelta(days=6)).strftime("%Y-%m-%d"),
                       "forecast_orders":int(round(v)),
                       "scenario_low":int(np.floor(max(0,v-max_error))),
                       "scenario_high":int(np.ceil(v+max_error))})
    return {"historical":historical.to_dict(orient="records"),"model_comparison":scores,
            "selected_model":best["model"],"scenario_half_width":max_error,
            "future":future,"total_forecast_orders":sum(x["forecast_orders"] for x in future),
            "caveat":"Historical forecast from the dataset cutoff (22 Nov 2026), not a forecast from today's date. Four-week holdout selected the model, not an independent final test. Only eight observations; scenario bounds are historical max-error bands, not 95% prediction intervals."}


def table(headers,rows):
    return "\n".join(["| "+" | ".join(headers)+" |","|"+"|".join(["---"]*len(headers))+"|"]+
                     ["| "+" | ".join(map(str,row))+" |" for row in rows])


def write_report(result,output):
    b,f=result["behavior"],result["forecast"]
    lines=["# Day 5 — Customer behavior and night demand forecast","",
           "## Daytime behavior by observed night-use cohort",
           "Equal 8-week pre-launch and post-launch periods, delivered orders, all assigned customers including zeros.", "",
           table(["Cohort","Users","Pre day orders/user","Post day orders/user","Change","Post day GMV/user (₹)","Post day conversion"],
                 [[x["cohort"],x["users"],f"{x['pre_day_orders_per_user']:.4f}",f"{x['post_day_orders_per_user']:.4f}",
                   f"{x['change_day_orders_per_user']:+.4f}",f"{x['post_day_gmv_per_user']:.2f}",f"{x['post_day_conversion_pct']:.2f}%"] for x in b["cohorts"]]),"",
           f"Post-launch daytime order-frequency gap (night users minus no-night-order users): {b['post_day_orders_per_user_gap']:+.4f} orders/user. "
           f"Difference in pre/post changes: {b['change_gap']:+.4f} orders/user.",
           b["caveat"],"",
           "## Randomized cross-channel guardrail (exploratory)",
           table(["Outcome","Free","Control","Difference","95% CI","p"],
                 [[k,f"{v['treatment']:.4f}",f"{v['control']:.4f}",f"{v['difference']:+.4f}",
                   f"[{v['ci_low']:+.4f}, {v['ci_high']:+.4f}]",f"{v['p_value']:.3g}"] for k,v in b["randomized_exploratory"].items()]),"",
           "Variable margin uses the supplied revenue formula before shared night fixed costs. The total variable outcome combines night and day orders per assigned user. These are additional nominal comparisons, not the primary frequency endpoint.","",
           "## Four-week forecast",
           "Model selection uses weeks 9–12 as training and weeks 13–16 as the four-week validation horizon; the winner is refit on weeks 9–16.", "",
           table(["Model","4-week validation MAE","4-week validation RMSE","Rolling 1-week MAE"],
                 [[x["model"],f"{x['validation_mae']:.2f}",f"{x['validation_rmse']:.2f}",f"{x['rolling_one_step_mae']:.2f}"] for x in f["model_comparison"]]),"",
           f"Selected model: **{f['selected_model']}**.","",
           table(["Week","Start","End","Forecast night orders","Scenario low","Scenario high"],
                 [[x["week"],x["start_date"],x["end_date"],x["forecast_orders"],x["scenario_low"],x["scenario_high"]] for x in f["future"]]),"",
           f"Total 4-week point forecast: {f['total_forecast_orders']:,} orders.",
           f"Scenario half-width from the selected model's maximum absolute validation error: {f['scenario_half_width']:.2f} orders.",
           f["caveat"],""]
    (output/"bonus.md").write_text("\n".join(lines))
    (output/"bonus.json").write_text(json.dumps(result,indent=2,allow_nan=False))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("database",type=Path)
    parser.add_argument("--output",type=Path,default=ROOT/"reports")
    args=parser.parse_args()
    if not args.database.exists():
        raise SystemExit("Run the Day 2 database builder first.")
    args.output.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(args.database) as conn:
        result={"behavior":behavior(conn),"forecast":forecast(conn)}
    write_report(result,args.output)
    print("Aggregate bonus results written.")


if __name__=="__main__":
    main()
