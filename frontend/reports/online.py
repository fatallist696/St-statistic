"""Player-count comparisons and time series with a shared, legible visual style."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from api_client import load_selected
from charts import COLORS, polish, shorten_label, vertical_bars



def _build_facet_timeline(df: pd.DataFrame):
    facet = px.line(
        df.sort_values("collected_at"),
        x="collected_at",
        y="player_count",
        facet_row="game_short",
        facet_row_spacing=0.06,
        markers=True,
        color="game_short",
        color_discrete_sequence=COLORS,
        custom_data=["game", "player_count"],
    )
    facet.update_traces(
        showlegend=False,
        line_width=3,
        marker_size=6,
        hovertemplate="<b>%{customdata[0]}</b><br>%{x|%d %b %Y %H:%M UTC}<br>%{y:,.0f} players<extra></extra>",
    )
    facet.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1], font=dict(size=12)))
    facet.update_xaxes(title=None, showgrid=True, gridcolor="rgba(140,155,180,0.13)")
    facet.update_yaxes(title=None, tickformat=",", showgrid=False)
    return polish(facet, height=max(420, 180 * df["game_short"].nunique()))



def _build_overlay_timeline(df: pd.DataFrame):
    fig = px.line(
        df.sort_values("collected_at"),
        x="collected_at",
        y="player_count",
        color="game_short",
        color_discrete_sequence=COLORS,
        markers=True,
        custom_data=["game"],
    )
    fig.update_traces(
        line_width=3,
        marker_size=6,
        hovertemplate="<b>%{customdata[0]}</b><br>%{x|%d %b %Y %H:%M UTC}<br>%{y:,.0f} players<extra></extra>",
    )
    fig.update_xaxes(title=None)
    fig.update_yaxes(title="Players", tickformat=",")
    return polish(fig, height=500)



@st.fragment(run_every="5m")
def render(selected_ids: list[int]):
    st.subheader("👥 Players online")
    online = load_selected("online", selected_ids)
    if online.empty:
        st.info("No online observations yet. Click Update online to collect data.")
        return

    online["player_count"] = pd.to_numeric(online["player_count"], errors="coerce")
    online["collected_at"] = pd.to_datetime(online["collected_at"], utc=True, errors="coerce")
    online = online.dropna(subset=["player_count", "collected_at"])
    if online.empty:
        st.info("No valid player observations.")
        return

    online["game"] = online["name"].fillna("Unknown") + " (" + online["app_id"].astype(str) + ")"
    online["game_short"] = online["game"].map(lambda x: shorten_label(x, 30))

    latest = online.sort_values("collected_at").groupby("app_id").tail(1).copy()
    latest = latest.sort_values("player_count", ascending=False)
    top = latest.iloc[0]

    c1, c2, c3 = st.columns(3)
    c1.metric("Games compared", len(latest))
    c2.metric("Highest latest online", f"{int(top['player_count']):,}")
    c3.metric("Observations", f"{len(online):,}")
    st.caption(f"Highest right now: {top['name']} · snapshots may be collected at slightly different times")

    st.markdown("#### Latest measured player count")
    st.plotly_chart(
        vertical_bars(latest, label="game", value="player_count", title="Current online comparison"),
        use_container_width=True,
    )

    if online["collected_at"].nunique() < 2:
        st.info("Only one timestamp is available. Collect more snapshots to see trends.")
        return

    st.markdown("#### Online over time")
    view_mode = st.radio(
        "Display mode",
        ["Separate chart for each game", "All games on one chart"],
        horizontal=True,
        key="online_view_mode",
    )

    if view_mode == "Separate chart for each game":
        fig = _build_facet_timeline(online)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("This mode is easier to read when games have very different online counts.")
    else:
        fig = _build_overlay_timeline(online)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("This mode is useful when games have similar player counts.")

    st.markdown("#### Latest snapshot table")
    latest_table = latest[["name", "player_count", "collected_at"]].copy()
    latest_table.columns = ["Game", "Players", "Collected at"]
    st.dataframe(latest_table, use_container_width=True, hide_index=True)
    st.caption("These are collected snapshots, not a continuous Steam historical feed.")
