"""Genre and platform comparisons without unreadable vertical labels."""
import pandas as pd
import streamlit as st
from api_client import load_selected
from charts import horizontal_bars


def render(selected_ids: list[int]):
    st.subheader("🧩 Genres & platforms")
    genres = load_selected("genres", selected_ids)
    if genres.empty:
        st.info("No genre data.")
    else:
        counts = (genres.groupby("genre", dropna=True)["app_id"]
                  .nunique().rename("games").reset_index()
                  .sort_values("games", ascending=False))
        st.markdown("#### Most common genres in selected games")
        limit = st.slider("Number of genres", 5, 30, 12, key="genre_count")
        fig = horizontal_bars(counts.head(limit), label="genre", value="games")
        fig.update_traces(texttemplate="%{x:,.0f}")
        fig.update_xaxes(tickformat=",", dtick=1)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("Show genre data"):
            st.dataframe(genres, use_container_width=True, hide_index=True)
    st.markdown("#### Supported platforms")
    platforms = load_selected("platforms", selected_ids)
    if platforms.empty:
        st.info("No platform data.")
    else:
        st.dataframe(platforms, use_container_width=True, hide_index=True)
