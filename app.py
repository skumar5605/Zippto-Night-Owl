"""Zippto Night Owl — public-safe Streamlit dashboard."""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard_metrics import (ALL, filter_orders, get_metrics,
                                   grouped_metrics, load_snapshot)
from src.ask_data import answer_question, EXAMPLES

ROOT = Path(__file__).resolve().parent
DATA = ROOT/"dashboard_data"
COLORS = {"day":"#007F77","night":"#5748B6","free_delivery":"#5748B6","control":"#007F77"}
LABELS = {ALL:"All", "day":"Day (04:00–24:00)", "night":"Night (00:00–04:00)",
          "free_delivery":"Free delivery","control":"Control"}
st.set_page_config(page_title="Zippto Night Owl",page_icon="🌙",layout="wide")
st.markdown("""<style>
[data-testid="stMetric"] {background:#F7F8FC; border:1px solid #E1E5EE; border-radius:12px; padding:16px;}
.block-container {padding-top:2rem; padding-bottom:2rem; max-width:1440px;}
[data-testid="stSidebar"] {border-right:1px solid #E1E5EE;}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    return (*load_snapshot(DATA),json.loads((ROOT/"reports/experiment.json").read_text()))


def label(value):
    return LABELS.get(value,value)


def money(value, short=False):
    if value is None or pd.isna(value):
        return "—"
    sign = "−" if value < 0 else ""
    value = abs(value)
    if short and value >= 1e7:
        return f"{sign}₹{value/1e7:.2f} Cr"
    if short and value >= 1e5:
        return f"{sign}₹{value/1e5:.2f} L"
    return f"{sign}₹{value:,.2f}"


def percent(value):
    return "—" if value is None or pd.isna(value) else f"{value:.2f}%"


def finish(fig, height=320):
    fig.update_layout(template="plotly_white",height=height,
                      margin=dict(l=10,r=12,t=15,b=20),
                      legend=dict(orientation="h",y=1.14,x=0),
                      font=dict(family="Arial, sans-serif",size=12,color="#26334D"),
                      paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)")
    return fig


def display_table(frame, columns):
    config = {"orders":st.column_config.NumberColumn("Orders",format="%d"),
              "gmv":st.column_config.NumberColumn("GMV (₹)",format="%,.2f"),
              "net_gmv":st.column_config.NumberColumn("Net GMV (₹)",format="%,.2f"),
              "aov":st.column_config.NumberColumn("AOV (₹)",format="%,.2f"),
              "store_cost":st.column_config.NumberColumn("Store cost (₹)",format="%,.2f"),
              "margin":st.column_config.NumberColumn("Contribution (₹)",format="%,.2f"),
              "margin_per_order":st.column_config.NumberColumn("Margin / order (₹)",format="%,.2f"),
              "on_time_pct":st.column_config.NumberColumn("On-time %",format="%.2f%%")}
    st.dataframe(frame[columns],column_config=config,hide_index=True,width="stretch")


def operations(cube,repeats,city,band,group,weeks):
    selected=filter_orders(cube,city,band,group,weeks)
    m=get_metrics(cube,repeats,city,band,group,weeks)
    row1=st.columns(3)
    row1[0].metric("Delivered orders",f"{m['orders']:,}")
    row1[1].metric("Gross GMV",money(m["gmv"],short=True),help=f"Exact gross GMV: {money(m['gmv'])}; net GMV: {money(m['net_gmv'])}")
    row1[2].metric("Average order value",money(m["aov"]),help="Gross GMV / delivered orders.")
    row2=st.columns(3)
    row2[0].metric("Contribution / order",money(m["margin_per_order"]),help="Net revenue minus rider, packaging and allocated store cost, divided by orders.")
    row2[1].metric("Repeat rate",percent(m["repeat_rate_pct"]),help=f"{m['repeat_customers']:,} repeat customers / {m['customers']:,} customers with at least one order within the complete selected slice.")
    row2[2].metric("On-time delivery",percent(m["on_time_pct"]),help="Delivered minutes <= promised minutes.")
    st.caption(f"Net GMV: {money(m['net_gmv'])}  ·  Total contribution: {money(m['margin'])}  ·  Store costs: {money(m['store_cost'])}  ·  Refunded GMV: {percent(m['refund_rate_pct'])}")
    if selected.empty:
        st.info("No orders or store costs match the selected filters.")
        return
    a,b=st.columns([1.05,1])
    with a:
        st.subheader("Weekly order volume")
        weekly=grouped_metrics(selected,["week","hour_band"])
        fig=px.line(weekly,x="week",y="orders",color="hour_band",markers=True,
                    color_discrete_map=COLORS,labels={"week":"Dataset week","orders":"Delivered orders","hour_band":"Hour band"})
        fig.update_xaxes(dtick=1)
        st.plotly_chart(finish(fig),width="stretch",key="weekly_volume")
    with b:
        st.subheader("Contribution per order by city")
        cities=grouped_metrics(selected,["city","hour_band"])
        fig=px.bar(cities,x="margin_per_order",y="city",color="hour_band",orientation="h",
                   barmode="group",color_discrete_map=COLORS,
                   labels={"margin_per_order":"Margin / order (₹)","city":"","hour_band":"Hour band"},
                   hover_data={"orders":True,"margin":":.2f"})
        fig.add_vline(x=0,line_color="#8D97A8",line_width=1)
        st.plotly_chart(finish(fig),width="stretch",key="city_margin")
    a,b=st.columns(2)
    with a:
        st.subheader("Contribution trend")
        fig=px.line(weekly,x="week",y="margin_per_order",color="hour_band",markers=True,
                    color_discrete_map=COLORS,labels={"week":"Dataset week","margin_per_order":"Margin / order (₹)","hour_band":"Hour band"})
        fig.add_hline(y=0,line_dash="dot",line_color="#8D97A8")
        fig.update_xaxes(dtick=1)
        st.plotly_chart(finish(fig),width="stretch",key="margin_trend")
    with b:
        st.subheader("Revenue and cost breakdown")
        totals=selected[["net_revenue","rider_cost","packaging_cost","store_cost"]].sum()
        breakdown=pd.DataFrame({"component":["Net revenue","Rider cost","Packaging","Store cost","Contribution"],
                                "amount":[totals.net_revenue,-totals.rider_cost,-totals.packaging_cost,-totals.store_cost,m["margin"]]})
        fig=px.bar(breakdown,x="amount",y="component",orientation="h",
                   color=breakdown.amount.ge(0),color_discrete_map={True:"#007F77",False:"#C84C51"},
                   labels={"amount":"INR","component":""})
        fig.update_layout(showlegend=False)
        fig.update_yaxes(autorange="reversed")
        fig.add_vline(x=0,line_color="#8D97A8",line_width=1)
        st.plotly_chart(finish(fig),width="stretch",key="cost_breakdown")

    st.subheader("Drill down · city to store")
    st.caption("All rows respect the four filters above. Store selection below narrows the weekly detail only.")
    store_rows=grouped_metrics(selected,["city","store_id"]).sort_values("margin_per_order",ascending=True,na_position="last")
    display_table(store_rows,["city","store_id","orders","gmv","aov","margin_per_order","margin","on_time_pct"])
    store=st.selectbox("Store detail",["All stores"]+sorted(selected.store_id.unique()),key="drill_store")
    detail=selected if store=="All stores" else selected[selected.store_id.eq(store)]
    st.markdown("**Weekly detail**")
    detail_rows=grouped_metrics(detail,["week","hour_band"])
    display_table(detail_rows,["week","hour_band","orders","gmv","net_gmv","margin","margin_per_order","store_cost","on_time_pct"])
    st.download_button("Download filtered weekly detail",detail_rows.to_csv(index=False).encode("utf-8"),
                       file_name="zippto_filtered_weekly_summary.csv",mime="text/csv")
    with st.expander("Metric definitions"):
        st.markdown("""
- Orders: genuine delivered orders only, post launch (IST).
- Night: 00:00 inclusive to 04:00 exclusive. GMV is gross basket value; net GMV subtracts refunds.
- AOV = gross GMV / orders. On-time = delivered within promised minutes / delivered orders.
- Repeat rate = customers with at least two orders / customers with at least one order **in the entire selected slice**. Unique-customer counts are not summed across weeks.
- Contribution = 22% × (GMV − discounts) + delivery fees − rider costs − packaging − fixed night-store costs. Fixed costs are allocated across delivered night orders; any empty-night cost is split across groups by assigned-user share.
- No customer or order records are included in the public dashboard snapshot.
""")


def experiment_view(experiment):
    st.subheader("Full-population experiment readout")
    st.caption("28 September–22 November 2026 · All 42,000 assigned users. This experiment view is intentionally independent of the operations filters.")
    e=experiment["effects"]
    a,b,c=st.columns(3)
    a.metric("Night orders per user lift",f"{e['night_orders']['relative_lift_pct']:+.3f}%")
    b.metric("Conversion difference",f"{e['converted']['difference']:+.2f} pp")
    c.metric("Variable contribution / user",money(e["variable_margin"]["difference"]))
    st.markdown("Free delivery increased frequency but reduced contribution per assigned user. Conversion and AOV effects were not statistically clear.")
    rows=[]
    names={"converted":"Conversion (%, difference in pp)","night_orders":"Orders / assigned user",
           "night_gmv":"GMV / assigned user (₹)","aov":"AOV (₹)",
           "variable_margin":"Variable margin / assigned user (₹)","full_margin":"Full margin / assigned user (₹)",
           "full_margin_per_order":"Full margin / order (₹)"}
    for key,v in e.items():
        rows.append({"Metric":names[key],"Free":f"{v['treatment']:.4f}","Control":f"{v['control']:.4f}",
                     "Difference":f"{v['difference']:+.4f}","95% CI":f"[{v['ci_low']:+.4f}, {v['ci_high']:+.4f}]",
                     "p-value":f"{v['p_value']:.3g}"})
    st.dataframe(pd.DataFrame(rows),hide_index=True,width="stretch")
    st.subheader("Weekly frequency lift")
    weekly=pd.DataFrame(experiment["weekly"])
    fig=px.line(weekly,x="week",y="relative_lift_pct",markers=True,
                labels={"week":"Dataset week","relative_lift_pct":"Lift (%)"})
    fig.update_traces(line_color=COLORS["night"])
    fig.update_xaxes(dtick=1)
    fig.add_hline(y=0,line_dash="dot",line_color="#8D97A8")
    st.plotly_chart(finish(fig),width="stretch",key="experiment_novelty")
    st.caption("Exploratory weekly comparisons; the decline is compatible with novelty decay, not proof of its cause. AOV and per-order margin ratios use user-clustered uncertainty.")


def bonus_view(bonus):
    st.subheader("Daytime behavior")
    b=bonus["behavior"]
    rows=pd.DataFrame(b["cohorts"])
    n=rows.loc[rows.cohort.eq("night_user")].iloc[0]
    c=rows.loc[rows.cohort.eq("no_night_order")].iloc[0]
    a,d=st.columns(2)
    a.metric("Night users · day orders/user",f"{n.post_day_orders_per_user:.4f}")
    d.metric("Non-night users · day orders/user",f"{c.post_day_orders_per_user:.4f}")
    st.caption("Post-launch cohorts; descriptive, not causal. All assigned users are included.")
    show=rows[["cohort","users","pre_day_orders_per_user","post_day_orders_per_user","change_day_orders_per_user"]].copy()
    st.dataframe(show,hide_index=True,width="stretch")
    st.subheader("Night demand forecast")
    f=bonus["forecast"]
    st.caption("Forecast from the dataset cutoff (22 Nov 2026), not current live demand. Selected by 4-week validation MAE.")
    st.metric("Four-week forecast",f"{f['total_forecast_orders']:,} orders")
    h=pd.DataFrame(f["historical"]).rename(columns={"night_orders":"orders"})
    h["series"]="Observed"
    pred=pd.DataFrame(f["future"]).rename(columns={"forecast_orders":"orders"})
    pred["series"]="Forecast"
    chart=pd.concat([h[["week","orders","series"]],pred[["week","orders","series"]]])
    fig=px.line(chart,x="week",y="orders",color="series",markers=True,
                color_discrete_map={"Observed":"#007F77","Forecast":"#5748B6"},
                labels={"week":"Dataset week","orders":"Night orders","series":""})
    fig.add_vline(x=16.5,line_dash="dot",line_color="#8D97A8")
    fig.update_xaxes(dtick=1)
    st.plotly_chart(finish(fig),width="stretch",key="bonus_forecast")
    st.dataframe(pd.DataFrame(f["future"]),hide_index=True,width="stretch")
    st.caption("Scenario low/high are historical maximum-error bands, not calibrated 95% prediction intervals.")

def ask_view(cube,repeats,experiment,bonus):
    st.subheader("Ask the data")
    st.caption("A rule-based, read-only helper for supported business questions, not an LLM. Default scope: all cities, bands, groups, weeks 9–16. It never reads raw data or executes SQL.")
    with st.expander("Example questions",expanded=True):
        for example in EXAMPLES:
            st.markdown("- "+example)
    if "ask_history" not in st.session_state:
        st.session_state.ask_history=[]
    if st.button("Clear conversation",key="clear_ask"):
        st.session_state.ask_history=[]
    for role,message in st.session_state.ask_history:
        with st.chat_message(role):
            st.markdown(message)
    if question:=st.chat_input("Ask a supported analytics question",key="ask_input"):
        answer=answer_question(question,cube,repeats,experiment,bonus)
        st.session_state.ask_history=(st.session_state.ask_history+[("user",question),("assistant",answer)])[-20:]
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            st.markdown(answer)

cube,repeats,experiment=load_data()
bonus=json.loads((ROOT/"reports/bonus.json").read_text())
st.title("Zippto Night Owl")
st.markdown("**Is midnight grocery delivery creating value?**")
st.caption("Delivered orders since launch · 28 Sep–22 Nov 2026 · IST · INR")
with st.sidebar:
    st.header("Filters")
    city=st.selectbox("City",[ALL]+sorted(cube.city.unique()),key="filter_city")
    band=st.selectbox("Hour band",[ALL,"night","day"],index=1,format_func=label,key="filter_band")
    weeks=st.slider("Dataset week",9,16,(9,16),key="filter_weeks")
    group=st.selectbox("Experiment group",[ALL,"free_delivery","control"],format_func=label,key="filter_group")
    st.caption("The four filters apply to the Operations tab, including its KPIs, charts and drill-down.")
    st.divider()
    st.caption("Public aggregate snapshot • No login or raw ZIP needed to run this app.")
ops,exp,bonus_tab,ask_tab=st.tabs(["Operations","Experiment readout","Bonus analysis","Ask the data"])
with ops:
    st.markdown(f"**{label(city)} cities**" if city==ALL else f"**{city}**")
    st.caption(f"{label(band)} · Weeks {weeks[0]}–{weeks[1]} · {label(group)} experiment group")
    operations(cube,repeats,city,band,group,weeks)
with exp:
    experiment_view(experiment)

with bonus_tab:
    bonus_view(bonus)
with ask_tab:
    ask_view(cube,repeats,experiment,bonus)
