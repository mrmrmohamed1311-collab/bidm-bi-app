from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Egypt Retail BI Dashboard", page_icon="📊", layout="wide")

RATING_TARGET = 4.0
MARGIN_TARGET = 24.0


@st.cache_data
def load_data():
    df = pd.read_csv(Path(__file__).parent / "data" / "egypt_retail_sales.csv", parse_dates=["Date"])
    df["YearMonth"] = df["Date"].dt.to_period("M").astype(str)
    return df


def pct_change(new, old):
    if old is None or old == 0:
        return None
    return (new - old) / old * 100


df = load_data()

# ---------- sidebar filters ----------
st.sidebar.header("Filters")
branches = st.sidebar.multiselect("Branch", sorted(df["Branch"].unique()), default=sorted(df["Branch"].unique()))
categories = st.sidebar.multiselect("Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
channels = st.sidebar.multiselect("Channel", sorted(df["Channel"].unique()), default=sorted(df["Channel"].unique()))

months = sorted(df["YearMonth"].unique())
start_m, end_m = st.sidebar.select_slider("Period", options=months, value=(months[0], months[-1]))

filtered = df[
    df["Branch"].isin(branches)
    & df["Category"].isin(categories)
    & df["Channel"].isin(channels)
    & (df["YearMonth"] >= start_m)
    & (df["YearMonth"] <= end_m)
]

st.title("Egypt Retail Executive Dashboard")
st.caption(f"Jan 2025 – Jun 2026  |  Showing {start_m} to {end_m}")

if filtered.empty:
    st.warning("No data for the selected filters. Please widen your selection.")
    st.stop()

# ---------- KPIs ----------
rev = filtered["Revenue_EGP"].sum()
profit = filtered["Profit_EGP"].sum()
margin = profit / rev * 100
rating = filtered["Rating"].mean()
orders = filtered["Orders"].sum()

# YoY: same selection, same months one year earlier
prev_start = str(pd.Period(start_m) - 12)
prev_end = str(pd.Period(end_m) - 12)
prev = df[
    df["Branch"].isin(branches)
    & df["Category"].isin(categories)
    & df["Channel"].isin(channels)
    & (df["YearMonth"] >= prev_start)
    & (df["YearMonth"] <= prev_end)
]
if prev.empty:
    rev_d = profit_d = None
else:
    rev_d = pct_change(rev, prev["Revenue_EGP"].sum())
    profit_d = pct_change(profit, prev["Profit_EGP"].sum())

fmt = lambda v: "n/a" if v is None else f"{v:+.1f}% YoY"

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Revenue", f"EGP {rev/1e6:.2f}M", fmt(rev_d))
k2.metric("Net Profit", f"EGP {profit/1e6:.2f}M", fmt(profit_d))
k3.metric("Profit Margin", f"{margin:.1f}%", f"{margin - MARGIN_TARGET:+.1f} pts vs {MARGIN_TARGET:.0f}% target")
k4.metric("Avg Rating", f"{rating:.2f} / 5", f"{rating - RATING_TARGET:+.2f} vs {RATING_TARGET:.1f} target")
k5.metric("Orders", f"{orders:,.0f}")

# ---------- visual 1: category bar ----------
cat = (
    filtered.groupby("Category", as_index=False)
    .agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
    .sort_values("Revenue")
)
cat["Margin"] = cat["Profit"] / cat["Revenue"] * 100

fig1 = px.bar(
    cat, x="Revenue", y="Category", orientation="h",
    color="Margin", color_continuous_scale="Tealgrn",
    text_auto=".3s", template="plotly_dark",
    title="Revenue by Category (colored by margin %)",
)

# ---------- visual 2: dual-axis trend ----------
monthly = (
    filtered.groupby("YearMonth", as_index=False)
    .agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
)
monthly["Margin_Pct"] = monthly["Profit"] / monthly["Revenue"] * 100

fig2 = make_subplots(specs=[[{"secondary_y": True}]])
fig2.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Revenue"], name="Revenue (EGP)", marker_color="#3B82F6"), secondary_y=False)
fig2.add_trace(go.Scatter(x=monthly["YearMonth"], y=monthly["Margin_Pct"], name="Margin %", mode="lines+markers",
                          line=dict(color="#10B981", width=3)), secondary_y=True)
fig2.update_layout(hovermode="x unified", template="plotly_dark", title="Monthly Revenue and Profit Margin %")
fig2.update_yaxes(title_text="Revenue (EGP)", secondary_y=False)
fig2.update_yaxes(title_text="Margin %", secondary_y=True)

# ---------- visual 3: marketing ROAS scatter ----------
roas = filtered.groupby(["Branch", "Category", "YearMonth"], as_index=False).agg(
    Marketing_Spend_EGP=("Marketing_Spend_EGP", "sum"),
    Revenue_EGP=("Revenue_EGP", "sum"),
    Profit_EGP=("Profit_EGP", "sum"),
)
roas["Profit_EGP"] = roas["Profit_EGP"].clip(lower=1)

fig3 = px.scatter(
    roas, x="Marketing_Spend_EGP", y="Revenue_EGP", size="Profit_EGP", color="Category",
    hover_name="Branch", trendline="ols", template="plotly_dark",
    title="Marketing Spend vs Revenue (bubble = profit)",
)

# ---------- visual 4: sunburst drilldown ----------
fig4 = px.sunburst(
    filtered, path=["Branch", "Category", "Channel"], values="Revenue_EGP",
    template="plotly_dark", title="Revenue Drilldown: Branch > Category > Channel",
)

c1, c2 = st.columns(2)
c1.plotly_chart(fig1, use_container_width=True)
c2.plotly_chart(fig2, use_container_width=True)
c3, c4 = st.columns(2)
c3.plotly_chart(fig3, use_container_width=True)
c4.plotly_chart(fig4, use_container_width=True)

# ---------- branch scorecard ----------
st.subheader("Branch Scorecard")
score = (
    filtered.groupby("Branch")
    .agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"), Avg_Rating=("Rating", "mean"))
    .reset_index()
)
score["Margin"] = score["Profit"] / score["Revenue"] * 100
score["Revenue"] = score["Revenue"] / 1e6

trend = filtered.pivot_table(index="Branch", columns="YearMonth", values="Revenue_EGP", aggfunc="sum").fillna(0)
last6 = trend.iloc[:, -6:]
score["Monthly_Trend"] = score["Branch"].map(lambda b: (last6.loc[b] / 1e6).round(2).tolist())
score = score.drop(columns="Profit").sort_values("Revenue", ascending=False)

st.dataframe(
    score,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Revenue": st.column_config.ProgressColumn("Revenue (EGP)", format="EGP %.1fM", min_value=0, max_value=float(score["Revenue"].max())),
        "Margin": st.column_config.NumberColumn("Margin %", format="%.1f%%"),
        "Avg_Rating": st.column_config.NumberColumn("CSAT", format="⭐ %.2f"),
        "Monthly_Trend": st.column_config.LineChartColumn("6-Mo Trend"),
    },
)

# ---------- automated insight ----------
st.subheader("Insights")
low = (
    filtered.groupby(["Branch", "Category"], as_index=False)
    .agg(Rating=("Rating", "mean"), Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
)
low["Margin"] = low["Profit"] / low["Revenue"] * 100
worst = low.sort_values("Rating").iloc[0]

if worst["Rating"] < RATING_TARGET:
    st.warning(
        f"⚠️ Action needed: {worst['Branch']} – {worst['Category']} rating is {worst['Rating']:.2f} "
        f"at a {worst['Margin']:.1f}% margin. Check fulfillment and warranty quality."
    )
else:
    st.success("✅ All branch and category groups meet the customer rating target.")

top = score.iloc[0]
share = top["Revenue"] * 1e6 / rev * 100
st.info(f"🏆 Top performer: {top['Branch']} leads with EGP {top['Revenue']:.2f}M ({share:.1f}% of revenue).")

# ---------- download ----------
st.download_button(
    "Download filtered data (CSV)",
    data=filtered.drop(columns="YearMonth").to_csv(index=False).encode("utf-8"),
    file_name="filtered_retail_sales.csv",
    mime="text/csv",
)
