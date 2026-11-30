"""Regional prices: compare only like currencies, show discounts separately."""
import pandas as pd
import plotly.express as px
import streamlit as st
from api_client import load_selected
from charts import COLORS, polish
from common import REGIONS, format_price


def render(selected_ids: list[int]):
    st.subheader("💰 Regional price comparison")
    prices = load_selected("prices", selected_ids)
    if prices.empty:
        st.info("No price observations. Select paid games and click Update prices.")
        return
    prices["price"] = pd.to_numeric(prices["final_price"], errors="coerce") / 100
    prices["discount_percent"] = pd.to_numeric(prices["discount_percent"], errors="coerce").fillna(0)
    prices["region_name"] = prices["region"].map(REGIONS).fillna(prices["region"])
    prices["game_label"] = prices["name"].fillna("Unknown") + " (" + prices["app_id"].astype(str) + ")"
    prices["Current price"] = prices.apply(lambda r: format_price(r["final_price"], r["currency"]), axis=1)
    prices["Original price"] = prices.apply(lambda r: format_price(r["initial_price"], r["currency"]), axis=1)
    prices["Discount"] = prices["discount_percent"].map(lambda x: f"{x:.0f}%")
    st.dataframe(prices[["game_label", "region_name", "Current price", "Original price", "Discount", "collected_at"]].rename(columns={"game_label":"Game", "region_name":"Region", "collected_at":"Collected at"}), use_container_width=True, hide_index=True)

    st.markdown("#### Compare prices")
    metric = st.radio("Display", ["Current price", "Discount (%)"], horizontal=True)
    currencies = sorted(prices["currency"].dropna().unique().tolist())
    currency = st.selectbox("Currency (compare within one currency)", currencies)
    subset = prices.loc[prices["currency"] == currency].dropna(subset=["price"] if metric == "Current price" else ["discount_percent"]).copy()
    if subset.empty:
        st.info("No observations for this currency.")
        return
    value = "price" if metric == "Current price" else "discount_percent"
    # One row per game + region; latest values come from the backend report.
    subset = subset.sort_values("collected_at").drop_duplicates(["game_label", "region_name"], keep="last")
    fig = px.bar(subset.sort_values(value), x=value, y="game_label", color="game_label",
                 orientation="h", barmode="group", text=value,
                 color_discrete_sequence=COLORS,
                 labels={"game_label":"Game", "region_name":"Region", value:"Price" if metric == "Current price" else "Discount"})
    fig.update_traces(showlegend=False, texttemplate="%{x:,.2f}" if metric == "Current price" else "%{x:.0f}%",
                      textposition="outside", cliponaxis=False)
    fig.update_yaxes(title=None, automargin=True)
    fig.update_layout(title="Each color = one game", title_font_size=17)
    fig.update_xaxes(title=f"Price ({currency})" if metric == "Current price" else "Discount (%)")
    fig = polish(fig, height=max(380, min(800, 180 + subset["game_label"].nunique()*65)))
    if metric == "Discount (%)":
        fig.update_xaxes(range=[0, 105], ticksuffix="%")
    else:
        fig.update_xaxes(tickprefix={"USD":"$", "EUR":"€", "JPY":"¥"}.get(currency, ""))
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Prices are compared only within the selected currency. No FX conversion is applied. Free games may have no price record.")

    st.markdown("#### Price summary by currency")
    stats = prices.groupby("currency").agg(games=("app_id","nunique"), observations=("price","count"),
        minimum_price=("price","min"), maximum_price=("price","max"),
        average_price=("price","mean"), average_discount=("discount_percent","mean")).reset_index()
    st.dataframe(stats, use_container_width=True, hide_index=True)
