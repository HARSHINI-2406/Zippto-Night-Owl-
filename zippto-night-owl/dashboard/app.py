from pathlib import Path
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="Zippto Night Owl | CFO Analytics",page_icon="🌙",layout="wide")
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data/processed/launch_delivered_orders.csv.gz"
@st.cache_data
def load():
    d=pd.read_csv(DATA,compression="gzip",parse_dates=["created_at_ist"])
    d["week"]=d["week"].astype(str)
    return d
df=load()
st.title("🌙 Zippto Night Owl")
st.caption("Late-night unit economics, customer behaviour and free-delivery experiment | IST | Launch cohort from 28 Sep 2026")
with st.sidebar:
    st.header("Filters")
    cities=st.multiselect("City",sorted(df.city.unique()),default=sorted(df.city.unique()))
    bands=st.multiselect("Hour band",["Night","Day"],default=["Night","Day"])
    weeks=st.multiselect("Week",sorted(df.week.unique()),default=sorted(df.week.unique()))
    groups=st.multiselect("Experiment group",["free_delivery","control"],default=["free_delivery","control"])
f=df[df.city.isin(cities)&df.hour_band.isin(bands)&df.week.isin(weeks)&df.experiment_group.isin(groups)].copy()
# Store-night costs include empty enabled store-nights. Recompute the cost pool for selected cities/weeks,
# then allocate it over all (unfiltered experiment group) night orders in the selected city/week scope.
scope=df[df.city.isin(cities)&df.week.isin(weeks)&df.hour_band.eq("Night")]
all_scope_night=len(scope)
selected_calendar_dates=set()
for wk in weeks:
    start,end=wk.split("/")
    selected_calendar_dates.update(pd.date_range(start,end,freq="D").date)
selected_dates=len(selected_calendar_dates)
store_meta=pd.read_csv(ROOT/"data/processed/stores.csv")
enabled=store_meta[(store_meta.night_enabled==True)&store_meta.city.isin(cities)]
fixed_cost=len(enabled)*selected_dates*2300
fixed_per_order=fixed_cost/all_scope_night if all_scope_night else 0
f["dashboard_margin"]=f.net_revenue-f.rider_cost-f.packaging_cost-np.where(f.hour_band.eq("Night"),fixed_per_order,0)
orders=len(f); gmv=f.gmv.sum(); aov=f.gmv.mean() if orders else 0
margin=f.dashboard_margin.sum()/orders if orders else 0
repeat_base=f[f.hour_band.eq("Night")].groupby("customer_id").size()
repeat=(repeat_base.ge(2).mean()*100) if len(repeat_base) else 0
ontime=f.on_time.mean()*100 if orders else 0
c1,c2,c3,c4,c5,c6=st.columns(6)
c1.metric("Delivered orders",f"{orders:,}")
c2.metric("GMV",f"₹{gmv/100000:.2f}L")
c3.metric("AOV",f"₹{aov:,.0f}")
c4.metric("Contribution / order",f"₹{margin:,.2f}")
c5.metric("Night repeat rate",f"{repeat:.1f}%")
c6.metric("On-time",f"{ontime:.1f}%")
st.divider()
left,right=st.columns(2)
with left:
    agg=f.groupby("hour_band",as_index=False).agg(orders=("order_id","count"),gmv=("gmv","sum"))
    st.subheader("Orders and GMV by hour band")
    st.plotly_chart(px.bar(agg,x="hour_band",y="orders",color="hour_band",text_auto=True),use_container_width=True)
with right:
    weekly=f.groupby(["week","hour_band"],as_index=False).size()
    st.subheader("Weekly order trend")
    st.plotly_chart(px.line(weekly,x="week",y="size",color="hour_band",markers=True),use_container_width=True)
left,right=st.columns(2)
with left:
    city=f.groupby("city",as_index=False).agg(orders=("order_id","count"),gmv=("gmv","sum"),margin=("dashboard_margin","sum"))
    city["margin_per_order"]=city.margin/city.orders
    st.subheader("City economics")
    st.plotly_chart(px.bar(city,x="city",y="margin_per_order",color="city",text_auto=".1f"),use_container_width=True)
with right:
    exp=f.groupby("experiment_group",as_index=False).agg(orders=("order_id","count"),customers=("customer_id","nunique"),aov=("gmv","mean"),margin=("dashboard_margin","sum"))
    st.subheader("Experiment group snapshot")
    st.dataframe(exp,use_container_width=True,hide_index=True)
st.subheader("Order-level drill-down")
cols=["order_id","customer_id","city","created_at_ist","hour_band","experiment_group","gmv","refund_gmv","on_time","dashboard_margin"]
st.dataframe(f[cols].sort_values("created_at_ist",ascending=False),use_container_width=True,hide_index=True)
st.caption("Margin allocates all enabled-store fixed night costs (including empty store-nights) across all night orders in the selected city/week scope before applying the experiment-group filter.")
