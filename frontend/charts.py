"""Shared Plotly styling for readable comparisons in Steam Analytics."""
import plotly.express as px
import plotly.graph_objects as go

COLORS = [
    "#55A6FF", "#39D5B0", "#FFBE69", "#BA8AFF", "#FF789E",
    "#52D7E9", "#D9E36A", "#FF926C", "#95D58D", "#F19DE1",
]
PAPER_BG = "#151E2D"
GRID = "rgba(140,155,180,0.13)"


def shorten_label(value: str, max_length: int = 32) -> str:
    text = str(value)
    if len(text) <= max_length:
        return text
    return text[: max_length - 1] + "…"



def polish(fig, *, height=440, percent=False, currency=None):
    fig.update_layout(
        height=height,
        template="plotly_dark",
        colorway=COLORS,
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=PAPER_BG,
        margin=dict(l=20, r=40, t=55, b=40),
        font=dict(family="Arial, sans-serif", size=13, color="#E6EDF8"),
        hoverlabel=dict(bgcolor="#27384F", font_size=13),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="left",
            x=0,
            title_text="",
        ),
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID, zeroline=False, automargin=True)
    fig.update_yaxes(showgrid=False, zeroline=False, automargin=True)
    if percent:
        fig.update_xaxes(ticksuffix="%", range=[0, 100])
    elif currency:
        fig.update_xaxes(tickprefix={"USD": "$", "EUR": "€", "JPY": "¥"}.get(currency, ""))
    return fig



def horizontal_bars(data, *, label, value, color=None, suffix="", title=None, height=None):
    """Sorted horizontal comparison with visible value labels."""
    ordered = data.sort_values(value, ascending=True).copy()
    ordered["_short_label"] = ordered[label].map(shorten_label)
    fig = px.bar(
        ordered,
        x=value,
        y="_short_label",
        color=label if color is None else color,
        orientation="h",
        color_discrete_sequence=COLORS,
        text=value,
        title=title,
        custom_data=[label],
    )
    fig.update_traces(
        showlegend=False,
        texttemplate="%{x:,.1f}" + suffix,
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{customdata[0]}: %{x:,.2f}" + suffix + "<extra></extra>",
    )
    fig.update_yaxes(title=None, categoryorder="array", categoryarray=ordered["_short_label"].tolist())
    fig.update_xaxes(title=None)
    return polish(fig, height=height or max(330, min(740, 90 + len(ordered) * 47)))



def vertical_bars(data, *, label, value, title=None, suffix="", height=None):
    """Vertical bars with shortened labels and full names in hover."""
    ordered = data.sort_values(value, ascending=False).copy()
    ordered["_short_label"] = ordered[label].map(lambda x: shorten_label(x, 24))
    fig = px.bar(
        ordered,
        x="_short_label",
        y=value,
        color="_short_label",
        color_discrete_sequence=COLORS,
        text=value,
        title=title,
        custom_data=[label],
    )
    fig.update_traces(
        showlegend=False,
        texttemplate="%{y:,.0f}" + suffix,
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{customdata[0]}<br>%{y:,.0f}" + suffix + "<extra></extra>",
    )
    fig.update_xaxes(title=None, tickangle=-18)
    fig.update_yaxes(title=None, tickformat=",")
    fig.update_layout(uniformtext_minsize=10, uniformtext_mode="hide")
    return polish(fig, height=height or 430)
