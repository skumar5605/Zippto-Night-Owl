"""Cross-check the experiment against cleaned orders and independent SciPy tests."""
import argparse
import json
import math
import sqlite3
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy import stats

T, C = "free_delivery", "control"


def same(actual, expected, atol=1e-7):
    np.testing.assert_allclose(actual, expected, rtol=1e-7, atol=atol)


def verify(zip_path, folder):
    report = json.loads((folder/"experiment.json").read_text())
    with sqlite3.connect(folder/"zippto.sqlite") as conn:
        orders = pd.read_sql_query("SELECT * FROM orders", conn)
    with ZipFile(zip_path) as z:
        assignment = pd.read_csv(z.open("experiment_assignment.csv")).set_index("customer_id")
        costs = json.load(z.open("cost_sheet.json"))
        riders = pd.read_csv(z.open("cost_rider_by_hour.csv")).set_index("hour")
        stores = pd.read_csv(z.open("stores.csv"))
        customers = pd.read_csv(z.open("customers.csv")).set_index("customer_id")
    assert assignment.index.is_unique and len(assignment) == 42000
    local_time = pd.to_datetime(orders.created_at_ist)
    night = orders.loc[local_time.ge("2026-09-28") & local_time.dt.hour.lt(4)].copy()
    night["local_date"] = pd.to_datetime(night.created_at_ist).dt.date
    night["variable"] = (
        costs["gross_margin_on_goods"]*(night.gmv-night.discount) + night.delivery_fee
        - pd.to_datetime(night.created_at_ist).dt.hour.map(riders.rider_cost_per_order)
        - costs["packaging_cost_per_order"]
    )
    store_count = night.groupby(["store_id","local_date"]).order_id.transform("size")
    night["allocated"] = costs["night_store_cost_per_store_per_night_inr"]/store_count
    total_store_cost = int(stores.night_enabled.sum())*56*costs["night_store_cost_per_store_per_night_inr"]
    empty_cost = total_store_cost-night.allocated.sum()
    same(empty_cost, report["empty_night_cost_inr"])
    # Assign outcomes by ID (not by purchaser-only grouping).
    for name, by_id in {
        "orders": night.groupby("customer_id").order_id.size(),
        "gmv": night.groupby("customer_id").gmv.sum(),
        "fees": night.groupby("customer_id").delivery_fee.sum(),
        "variable": night.groupby("customer_id").variable.sum(),
        "allocated": night.groupby("customer_id").allocated.sum(),
    }.items():
        assignment[name] = by_id.reindex(assignment.index).fillna(0)
    assignment["converted"] = assignment.orders.gt(0).astype(float)
    assignment["full"] = assignment.variable-assignment.allocated-empty_cost/len(assignment)
    grp = assignment.groupby("experiment_group")
    arm_results = {r["group"]:r for r in report["arm_summary"]}
    q12 = json.loads((folder/"answers.json").read_text())[11]["rows"][0]
    for k,g in grp:
        a = arm_results[k]
        assert a["assigned_users"] == len(g)
        assert a["converted_users"] == int(g.converted.sum())
        assert a["night_orders"] == int(g.orders.sum())
        same(a["aov_inr"], g.gmv.sum()/g.orders.sum())
        same(a["fee_per_order_inr"], g.fees.sum()/g.orders.sum())
        actual_fees = night.loc[night.customer_id.isin(g.index), "delivery_fee"]
        same(a["zero_fee_order_pct"], 100*actual_fees.eq(0).mean())
        same(a["variable_margin_total"], g.variable.sum())
        same(a["allocated_store_cost_total"], g.allocated.sum())
        same(a["full_margin_total"], g.full.sum())
        prefix = "free" if k == T else "control"
        same(a["orders_per_user"], q12[prefix+"_orders_per_user"], atol=5.1e-7)
    same(assignment.full.sum(), -631513.43, atol=.01)
    same(assignment.allocated.sum()+empty_cost, total_store_cost, atol=.01)

    # Independent library implementation of the Welch effect and interval.
    effects = report["effects"]
    def check_welch(t, c, result, scale=1.0):
        check = stats.ttest_ind(t, c, equal_var=False)
        ci = check.confidence_interval(confidence_level=.95)
        same(result["treatment"], np.mean(t)*scale)
        same(result["control"], np.mean(c)*scale)
        same(result["difference"], (np.mean(t)-np.mean(c))*scale)
        same([result["ci_low"], result["ci_high"]], [ci.low*scale, ci.high*scale])
        assert math.isclose(result["p_value"], check.pvalue, rel_tol=1e-5, abs_tol=0.0)
    for name,col,scale in [
        ("converted","converted",100), ("night_orders","orders",1),
        ("night_gmv","gmv",1), ("variable_margin","variable",1), ("full_margin","full",1)
    ]:
        check_welch(grp.get_group(T)[col], grp.get_group(C)[col], effects[name], scale)

    # Check ratios with the covariance form of the delta method instead of
    # the original influence-vector calculation.
    for key, col in [("aov","gmv"), ("full_margin_per_order","full")]:
        ratios, variance = [], []
        for g in [grp.get_group(T),grp.get_group(C)]:
            x,y = g.orders.to_numpy(),g[col].to_numpy()
            ratio=y.sum()/x.sum()
            covariance=np.cov(y,x,ddof=1)
            var=((covariance[0,0] + ratio**2*covariance[1,1] -
                  2*ratio*covariance[0,1])/x.mean()**2/len(x))
            variance.append(var)
            ratios.append(ratio)
        diff=ratios[0]-ratios[1]
        se=math.sqrt(sum(variance))
        effect=effects[key]
        same([effect["treatment"],effect["control"]],ratios)
        same(effect["difference"],diff)
        same([effect["ci_low"],effect["ci_high"]], [diff-stats.norm.ppf(.975)*se,diff+stats.norm.ppf(.975)*se])
        assert math.isclose(effect["p_value"],2*stats.norm.sf(abs(diff)/se),rel_tol=1e-5,abs_tol=0.0)
    same(effects["night_orders"]["relative_lift_pct"], q12["lift_pct"], atol=5.1e-5)
    # Independent relative-lift CI on log(mean_T / mean_C).
    tt,cc=grp.get_group(T).orders,grp.get_group(C).orders
    log_ratio=np.log(tt.mean())-np.log(cc.mean())
    log_variance=tt.var()/len(tt)/tt.mean()**2 + cc.var()/len(cc)/cc.mean()**2
    ci=100*(np.exp(log_ratio + np.array([-1,1])*1.96*np.sqrt(log_variance))-1)
    same([effects["night_orders"]["relative_lift_ci_low"],
          effects["night_orders"]["relative_lift_ci_high"]],ci)

    # Check randomization diagnostics independently using raw user dimensions.
    counts=assignment.experiment_group.value_counts()
    chi=stats.chisquare([counts[T],counts[C]],f_exp=[len(assignment)/2]*2)
    same(report["balance"]["srm_p"],chi.pvalue)
    cities=customers.city.reindex(assignment.index)
    same(report["balance"]["city_chi2_p"],
         stats.chi2_contingency(pd.crosstab(cities,assignment.experiment_group)).pvalue)
    pre=orders.loc[local_time.lt("2026-09-28")]
    baseline=pd.DataFrame(index=assignment.index)
    baseline["pre_orders"]=pre.groupby("customer_id").size().reindex(baseline.index).fillna(0)
    baseline["pre_gmv"]=pre.groupby("customer_id").gmv.sum().reindex(baseline.index).fillna(0)
    baseline["pre_active"]=baseline.pre_orders.gt(0).astype(float)
    baseline["signup_tenure_days"]=(pd.Timestamp("2026-09-28")-pd.to_datetime(customers.signup_date.reindex(baseline.index))).dt.days
    for city in cities.unique():
        baseline["city_"+city]=cities.eq(city).astype(float)
    for row in report["balance"]["metrics"]:
        t=baseline.loc[assignment.experiment_group.eq(T),row["metric"]]
        c=baseline.loc[assignment.experiment_group.eq(C),row["metric"]]
        same([row["treatment"],row["control"]],[t.mean(),c.mean()])
        same(row["smd"],(t.mean()-c.mean())/math.sqrt((t.var()+c.var())/2))

    # Weekly counts, conversion, CIs and repeated-user early/late contrast.
    tmask=assignment.experiment_group.eq(T)
    cmask=assignment.experiment_group.eq(C)
    panel=[]
    for row in report["weekly"]:
        x=night.loc[night.week.eq(row["week"])].groupby("customer_id").order_id.size()
        full=x.reindex(assignment.index).fillna(0)
        panel.append(full)
        t,c=full[tmask],full[cmask]
        assert row["free_orders"]==int(t.sum()) and row["control_orders"]==int(c.sum())
        same([row["free_conversion_pct"],row["control_conversion_pct"]],
             [100*t.gt(0).mean(),100*c.gt(0).mean()])
        same(row["relative_lift_pct"],100*(t.mean()/c.mean()-1))
        check_welch(t,c,row)
    total=pd.concat(panel,axis=1).sum(axis=1)
    same(total.to_numpy(),assignment.orders.to_numpy())
    early=sum(panel[:4])/4
    late=sum(panel[4:])/4
    change=late-early
    check_welch(change[tmask],change[cmask],report["novelty_late_minus_early_effect"])
    return {"assigned_users":len(assignment), "night_orders":len(night),
            "arm_counts_and_costs_reconciled":True,"randomization_diagnostics_checked":True,
            "welch_user_effects_cross_checked":5,"clustered_ratio_effects_cross_checked":2,
            "weekly_intervals_cross_checked":8,"paired_user_novelty_contrast_checked":True,
            "q12_reconciled":True,"day2_margin_reconciled":True,"passed":True}


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("zip_path",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=verify(args.zip_path,args.output)
    (args.output/"day03_validation.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
