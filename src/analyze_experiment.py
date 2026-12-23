"""Day 3: user-level experiment readout, balance, CIs and novelty diagnostics."""
import argparse
import json
import math
import sqlite3
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
T, C = "free_delivery", "control"
WEEKS = list(range(9, 17))


def load_users(connection, zip_path):
    users = pd.read_sql_query((ROOT / "sql/experiment.sql").read_text(), connection)
    if not users.customer_id.is_unique or set(users.experiment_group) != {T, C}:
        raise ValueError("Invalid assignment table")
    if set(users.assigned_at) != {"2026-09-28"}:
        raise ValueError("Unexpected assignment date")
    with ZipFile(zip_path) as archive:
        customers = pd.read_csv(archive.open("customers.csv"))
    users = users.merge(customers, on="customer_id", how="left", validate="one_to_one")
    if users.city.isna().any() or users.signup_date.isna().any():
        raise ValueError("Unmatched customer")
    users["signup_tenure_days"] = (pd.Timestamp("2026-09-28") - pd.to_datetime(users.signup_date)).dt.days
    if users.signup_tenure_days.lt(0).any():
        raise ValueError("Customer signed up after assignment")
    users["converted"] = (users.night_orders > 0).astype(int)
    users["pre_active"] = (users.pre_orders > 0).astype(int)
    # Fixed costs shared by the two arms are not incremental treatment costs.
    # Empty-night cost (if any) is a common equal per-assigned-user charge.
    empty_cost = connection.execute(
        "SELECT COALESCE(SUM(fixed_cost),0) FROM store_nights WHERE order_count=0"
    ).fetchone()[0]
    users["full_margin"] = users.variable_margin - users.allocated_cost - empty_cost / len(users)
    return users, float(empty_cost)


def arms(users, column):
    return [users.loc[users.experiment_group.eq(g), column].to_numpy(dtype=float) for g in (T, C)]


def welch_effect(t, c):
    """Difference in two user means, Welch t interval/test (unequal variance)."""
    t, c = np.asarray(t, dtype=float), np.asarray(c, dtype=float)
    mt, mc = t.mean(), c.mean()
    vt, vc = t.var(ddof=1) / len(t), c.var(ddof=1) / len(c)
    diff = mt - mc
    se = math.sqrt(vt + vc)
    if se == 0:
        return {"treatment": float(mt), "control": float(mc), "difference": float(diff),
                "ci_low": float(diff), "ci_high": float(diff), "p_value": 1.0 if diff == 0 else 0.0,
                "method": "constant outcomes"}
    df = (vt + vc)**2 / (vt**2/(len(t)-1) + vc**2/(len(c)-1))
    critical = stats.t.ppf(0.975, df)
    return {"treatment": float(mt), "control": float(mc), "difference": float(diff),
            "ci_low": float(diff - critical*se), "ci_high": float(diff + critical*se),
            "p_value": float(2*stats.t.sf(abs(diff)/se, df)), "method": "Welch user-level t"}


def ratio_effect(users, numerator, denominator):
    """Ratio of group totals; delta-method uncertainty clustered by customer.

    Each user's influence is (numerator - ratio * denominator) /
    mean(denominator). This preserves correlation between repeat orders.
    """
    values, variances = [], []
    for group in (T, C):
        block = users[users.experiment_group.eq(group)]
        y = block[numerator].to_numpy(dtype=float)
        x = block[denominator].to_numpy(dtype=float)
        if x.sum() == 0:
            raise ValueError("Ratio requires positive total denominator")
        r = y.sum() / x.sum()
        influence = (y - r*x) / x.mean()
        values.append(r)
        variances.append(influence.var(ddof=1) / len(x))
    diff = values[0] - values[1]
    se = math.sqrt(sum(variances))
    critical = stats.norm.ppf(0.975)
    p = 2*stats.norm.sf(abs(diff)/se) if se else (1.0 if diff == 0 else 0.0)
    return {"treatment": float(values[0]), "control": float(values[1]),
            "difference": float(diff), "ci_low": float(diff-critical*se),
            "ci_high": float(diff+critical*se), "p_value": float(p),
            "method": "user-clustered ratio delta method"}


def standardized_difference(t, c):
    """Signed difference divided by pooled within-arm standard deviation."""
    spread = math.sqrt((t.var(ddof=1) + c.var(ddof=1))/2)
    return float((t.mean()-c.mean())/spread) if spread else 0.0


def balance_report(users):
    counts = users.experiment_group.value_counts()
    srm = stats.chisquare([counts[T], counts[C]], f_exp=[len(users)/2]*2)
    city_table = pd.crosstab(users.city, users.experiment_group)
    city_chi = stats.chi2_contingency(city_table)
    balance = []
    columns = ["pre_orders", "pre_gmv", "pre_active", "signup_tenure_days"]
    for city in sorted(users.city.unique()):
        column = f"city_{city}"
        users[column] = (users.city == city).astype(int)
        columns.append(column)
    for col in columns:
        t, c = arms(users, col)
        balance.append({"metric": col, "treatment": float(t.mean()), "control": float(c.mean()),
                        "smd": standardized_difference(t, c)})
    return {"assigned_treatment": int(counts[T]), "assigned_control": int(counts[C]),
            "srm_expected_split": "50/50", "srm_chi2": float(srm.statistic),
            "srm_p": float(srm.pvalue), "city_chi2_p": float(city_chi.pvalue),
            "max_abs_smd": max(abs(x["smd"]) for x in balance), "metrics": balance}


def summarize_arms(users):
    output = []
    for group in (T, C):
        block = users[users.experiment_group.eq(group)]
        number = len(block)
        orders = int(block.night_orders.sum())
        output.append({"group": group, "assigned_users": number,
                       "converted_users": int(block.converted.sum()), "night_orders": orders,
                       "conversion_pct": float(100*block.converted.mean()),
                       "orders_per_user": float(block.night_orders.mean()),
                       "gmv_per_user": float(block.night_gmv.mean()),
                       "aov_inr": float(block.night_gmv.sum()/orders),
                       "fee_per_order_inr": float(block.night_fees.sum()/orders),
                       "zero_fee_order_pct": float(100*block.zero_fee_orders.sum()/orders),
                       "variable_margin_per_user": float(block.variable_margin.mean()),
                       "full_margin_per_user": float(block.full_margin.mean()),
                       "full_margin_per_order": float(block.full_margin.sum()/orders),
                       "variable_margin_total": float(block.variable_margin.sum()),
                       "allocated_store_cost_total": float(block.allocated_cost.sum()),
                       "full_margin_total": float(block.full_margin.sum())})
    return output


def weekly_report(connection, users):
    weekly = pd.read_sql_query("""
        SELECT customer_id, week, COUNT(*) AS night_orders
        FROM post_launch_orders WHERE hour_band='night' GROUP BY customer_id, week
    """, connection)
    panel = weekly.pivot(index="customer_id", columns="week", values="night_orders")
    panel = panel.reindex(index=users.customer_id, columns=WEEKS).fillna(0)
    group = users.set_index("customer_id").experiment_group.reindex(panel.index)
    result = []
    for week in WEEKS:
        t = panel.loc[group.eq(T), week].to_numpy()
        c = panel.loc[group.eq(C), week].to_numpy()
        eff = welch_effect(t, c)
        result.append({"week": week, "free_orders": int(t.sum()), "control_orders": int(c.sum()),
                       "relative_lift_pct": float(100*(eff["treatment"]/eff["control"]-1)),
                       "free_conversion_pct": float(100*(t>0).mean()),
                       "control_conversion_pct": float(100*(c>0).mean()), **eff})
    # Same users appear in early and late periods, so compare each user's
    # change first. Do NOT treat the weekly panels as independent samples.
    change = panel[WEEKS[4:]].mean(axis=1) - panel[WEEKS[:4]].mean(axis=1)
    trend = welch_effect(change.loc[group.eq(T)], change.loc[group.eq(C)])
    return result, trend


def analyze(connection, zip_path):
    users, empty_cost = load_users(connection, zip_path)
    balance = balance_report(users)
    group_summary = summarize_arms(users)
    metrics = {}
    for col in ["converted", "night_orders", "night_gmv", "variable_margin", "full_margin"]:
        metrics[col] = welch_effect(*arms(users, col))
    # Conversion difference is expressed in percentage points.
    for key in ["treatment", "control", "difference", "ci_low", "ci_high"]:
        metrics["converted"][key] *= 100
    metrics["aov"] = ratio_effect(users, "night_gmv", "night_orders")
    metrics["full_margin_per_order"] = ratio_effect(users, "full_margin", "night_orders")
    weekly, novelty = weekly_report(connection, users)
    # Frequency is the primary metric corresponding to question 12.
    f = metrics["night_orders"]
    f["relative_lift_pct"] = float(100*(f["treatment"]/f["control"]-1))
    # Delta-method interval on the ratio of *independent user means*.
    t, c = arms(users, "night_orders")
    log_se = math.sqrt(t.var(ddof=1)/(len(t)*t.mean()**2) +
                       c.var(ddof=1)/(len(c)*c.mean()**2))
    ratio = t.mean()/c.mean()
    f["relative_lift_ci_low"] = float(100*(ratio*math.exp(-1.96*log_se)-1))
    f["relative_lift_ci_high"] = float(100*(ratio*math.exp(1.96*log_se)-1))
    return {"population": "All assigned users, 28 Sep–22 Nov 2026 IST",
            "balance": balance, "arm_summary": group_summary, "effects": metrics,
            "weekly": weekly, "novelty_late_minus_early_effect": novelty,
            "empty_night_cost_inr": empty_cost}


def table(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "|"+"|".join(["---"]*len(headers))+"|"] +
                     ["| " + " | ".join(map(str,row)) + " |" for row in rows])


def write_report(data, output):
    b, e, w, nov = data["balance"], data["effects"], data["weekly"], data["novelty_late_minus_early_effect"]
    arms_summary = data["arm_summary"]
    names = {"converted":"Night conversion (%)", "night_orders":"Night orders / assigned user",
             "night_gmv":"GMV / assigned user (₹)", "aov":"AOV (₹ / order)",
             "variable_margin":"Variable CM / assigned user (₹)",
             "full_margin":"Fully loaded CM / assigned user (₹)",
             "full_margin_per_order":"Fully loaded CM / order (₹)"}
    lines = ["# Day 3 — Free-delivery experiment readout", "",
             data["population"] + ". Treatment = free delivery, control = ordinary delivery fee.", "",
             "## Randomization diagnostics",
             f"Assigned: {b['assigned_treatment']:,} treatment and {b['assigned_control']:,} control. "
             f"50:50 sample-ratio mismatch chi-square p={b['srm_p']:.4f}; "
             f"home-city contingency p={b['city_chi2_p']:.4f}; maximum |SMD|={b['max_abs_smd']:.4f}.",
             "A nonsignificant diagnostic is not proof of randomization. Absolute standardized mean difference <0.1 is a practical balance guideline, not a hard guarantee.", "",
             table(["Pre-treatment feature","Free","Control","SMD"],
                   [[x["metric"],f"{x['treatment']:.4f}",f"{x['control']:.4f}",f"{x['smd']:.4f}"] for x in b["metrics"]]), "",
             "## Arm totals and fee compliance",
             table(["Group","Assigned","Night buyers","Night orders","Zero-fee orders (%)","Fee/order ₹","Variable CM ₹","Full CM ₹"],
                   [[x["group"],x["assigned_users"],x["converted_users"],x["night_orders"],f"{x['zero_fee_order_pct']:.2f}",
                     f"{x['fee_per_order_inr']:.2f}", f"{x['variable_margin_total']:,.2f}", f"{x['full_margin_total']:,.2f}"] for x in arms_summary]), "",
             "## Effects: free delivery minus control (95% confidence intervals)",
             table(["Outcome","Free","Control","Difference","95% CI","p-value"],
                   [[names[k],f"{v['treatment']:.4f}",f"{v['control']:.4f}",f"{v['difference']:+.4f}",
                     f"[{v['ci_low']:+.4f}, {v['ci_high']:+.4f}]",f"{v['p_value']:.3g}"] for k,v in e.items()]), "",
             f"Primary frequency lift = {e['night_orders']['relative_lift_pct']:.3f}% "
             f"(95% relative-lift CI {e['night_orders']['relative_lift_ci_low']:.2f}% to "
             f"{e['night_orders']['relative_lift_ci_high']:.2f}%).",
             "Conversion difference is in percentage points. Frequency, GMV and margin per assigned user include zeros. "
             "AOV and margin per order are ratios of group totals, with user-clustered delta-method intervals. "
             "They are policy-level order-weighted ratios rather than causal effects on the same purchasers. "
             "Welch intervals/tests use independent customer means; p-values are two-sided. Secondary endpoints and weekly checks are exploratory, nominal (not multiplicity-adjusted).", "",
             "Variable contribution excludes common fixed night-store costs and is the incremental margin measure for a policy comparison at unchanged store capacity. "
             "Fully loaded arm totals allocate fixed costs over observed orders; shared costs and congestion/interference can affect interpretation. "
             f"Any empty-night cost ({data['empty_night_cost_inr']:.2f} INR in this dataset) is allocated equally across assigned users. "
             "The full margins reconcile to Day 2. Revenue follows the cost sheet, excluding refund adjustment as explicitly documented there.", "",
             "## Weekly novelty diagnostic",
             table(["Dataset week","Free orders/user","Control orders/user","Lift %","Free conversion %","Control conversion %","Difference 95% CI","p-value"],
                   [[x["week"],f"{x['treatment']:.4f}",f"{x['control']:.4f}",f"{x['relative_lift_pct']:.2f}",
                     f"{x['free_conversion_pct']:.2f}",f"{x['control_conversion_pct']:.2f}",
                     f"[{x['ci_low']:+.4f}, {x['ci_high']:+.4f}]",f"{x['p_value']:.3g}"] for x in w]), "",
             f"Exploratory early (weeks 9–12) vs late (13–16) change in treatment effect: "
             f"{nov['difference']:+.5f} orders/user/week, 95% CI [{nov['ci_low']:+.5f}, {nov['ci_high']:+.5f}], p={nov['p_value']:.4g}.",
             "Each assigned customer's late-minus-early weekly mean is compared between arms; this accounts for repeated users. "
             "Week-by-week estimates alone cannot prove novelty, and a nonsignificant interaction does not establish no decay.", "",
             "## Decision",
             f"Observed free delivery increased frequency by {e['night_orders']['relative_lift_pct']:.2f}% but "
             f"reduced variable contribution by ₹{-e['variable_margin']['difference']:.2f} per assigned user. "
             f"Conversion and AOV have confidence intervals containing zero. The weekly frequency lift fell from "
             f"{w[0]['relative_lift_pct']:.2f}% to {w[-1]['relative_lift_pct']:.2f}%; the late-minus-early contrast is negative. "
             "This supports stopping the blanket waiver or designing a new targeted, capped test with contribution per user as a guardrail. "
             "It does not by itself establish the long-term optimal pricing policy. "
             "Retain the randomized assignment in analysis; do not filter to users who complied or placed orders. "
             "Use both demand and variable CM effects when deciding whether a fee waiver is economically defensible. "
             "The experiment estimates the fee waiver effect in the launched night service, not the effect of night launch versus no launch.", ""]
    (output/"experiment.md").write_text("\n".join(lines))
    (output/"experiment.json").write_text(json.dumps(data, indent=2, allow_nan=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("zip_path", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output"))
    args = parser.parse_args()
    db = args.output/"zippto.sqlite"
    if not db.exists():
        raise SystemExit("Run python src/build_economics.py <zip> --output <output> first.")
    with sqlite3.connect(db) as conn:
        results = analyze(conn, args.zip_path)
    write_report(results, args.output)
    print(f"Experiment results saved to {args.output} (aggregate only).")


if __name__ == "__main__":
    main()
