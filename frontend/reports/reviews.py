"""Readable review comparisons, including sample sizes and playtime."""
import pandas as pd
import streamlit as st
from api_client import load_selected
from charts import horizontal_bars


def render(selected_ids: list[int]):
    st.subheader("⭐ Review comparison")
    reviews = load_selected("reviews", selected_ids)
    if reviews.empty:
        st.info("No review samples yet. Click Update reviews.")
        return
    for column in ("positive_percent", "average_hours", "total"):
        if column in reviews:
            reviews[column] = pd.to_numeric(reviews[column], errors="coerce")
    st.dataframe(reviews, use_container_width=True, hide_index=True)

    st.markdown("#### Positive reviews (%)")
    valid = reviews.dropna(subset=["positive_percent", "name"])
    if not valid.empty:
        fig = horizontal_bars(valid, label="name", value="positive_percent", suffix="%")
        fig.update_xaxes(range=[0, 105], ticksuffix="%")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Average playtime in reviewed games")
    valid = reviews.dropna(subset=["average_hours", "name"])
    if not valid.empty:
        fig = horizontal_bars(valid, label="name", value="average_hours", suffix=" h")
        st.plotly_chart(fig, use_container_width=True)
    st.caption("Review percentage and playtime are calculated from collected review samples, not all Steam reviews.")
