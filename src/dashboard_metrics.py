"""Filter and aggregate the public dashboard snapshot. No Streamlit dependency."""
from pathlib import Path
import pandas as pd

ALL = "All"
SUMS = ["orders", "gmv", "net_gmv", "refunds", "net_revenue", "rider_cost",
        "packaging_cost", "store_cost", "on_time_orders"]


def load_snapshot(folder):
    folder = Path(folder)
    return pd.read_csv(folder/"order_summary.csv"), pd.read_csv(folder/"repeat_lookup.csv")


def filter_orders(cube, city=ALL, band=ALL, group=ALL, weeks=(9,16)):
    selected = cube[cube.week.between(*weeks)]
    for column,value in [("city",city),("hour_band",band),("experiment_group",group)]:
        if value != ALL:
            selected = selected[selected[column].eq(value)]
    return selected.copy()


def divide(numerator, denominator):
    return float(numerator/denominator) if denominator else None


def get_metrics(cube, repeats, city=ALL, band=ALL, group=ALL, weeks=(9,16)):
    selected = filter_orders(cube,city,band,group,weeks)
    total = selected[SUMS].sum()
    lookup = repeats[(repeats.city == city) & (repeats.hour_band == band)
                     & (repeats.experiment_group == group)
                     & (repeats.week_start == weeks[0]) & (repeats.week_end == weeks[1])]
    if len(lookup) != 1:
        raise ValueError("Repeat-rate lookup missing or duplicated for current filters.")
    customers, repeat = lookup[["customers","repeat_customers"]].iloc[0]
    margin = total.net_revenue-total.rider_cost-total.packaging_cost-total.store_cost
    return {"orders":int(total.orders),"gmv":float(total.gmv),"net_gmv":float(total.net_gmv),
            "aov":divide(total.gmv,total.orders),"margin":float(margin),
            "margin_per_order":divide(margin,total.orders),
            "customers":int(customers),"repeat_customers":int(repeat),
            "repeat_rate_pct":divide(100*repeat,customers),
            "on_time_pct":divide(100*total.on_time_orders,total.orders),
            "refund_rate_pct":divide(100*total.refunds,total.gmv),
            "store_cost":float(total.store_cost)}


def grouped_metrics(selected, dimensions):
    grouped = selected.groupby(dimensions,as_index=False)[SUMS].sum()
    grouped["margin"] = grouped.net_revenue-grouped.rider_cost-grouped.packaging_cost-grouped.store_cost
    grouped["margin_per_order"] = grouped.margin/grouped.orders.where(grouped.orders.ne(0))
    grouped["aov"] = grouped.gmv/grouped.orders.where(grouped.orders.ne(0))
    grouped["on_time_pct"] = 100*grouped.on_time_orders/grouped.orders.where(grouped.orders.ne(0))
    return grouped
