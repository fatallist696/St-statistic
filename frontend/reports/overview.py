"""Overview dashboard tab (moved out of the original 1315-line app.py)."""
import pandas as pd
import streamlit as st

from api_client import load_selected


def render(selected_ids: list[int]):
    st.subheader("Game characteristics")

    details = load_selected("overview", selected_ids)

    if details.empty:
        st.info("Select games.")
    else:
        st.dataframe(
            details,
            use_container_width=True,
            hide_index=True
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Selected games",
            len(selected_ids)
        )

        c2.metric(
            "Games with details",
            int(details["app_type"].notna().sum())
        )

        c3.metric(
            "Metacritic scores",
            int(
                details["metacritic_score"]
                .notna()
                .sum()
            )
        )
