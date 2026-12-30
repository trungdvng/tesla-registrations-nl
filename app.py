"""Step 5: the Streamlit app. It reads monthly totals only, never license plates."""

import json

import altair as alt
import pandas as pd
import streamlit as st

from analysis import (
    STRONG_PEAK, last_month_share, quarter_table, suggestions, times_as_many,
)

# The app follows the light or dark setting of the viewer (see .streamlit/config.toml).
# The gray and the box colors are see-through, so they work on both backgrounds.
RED = "#e03a3e"
GRAY = "rgba(128, 134, 142, 0.5)"
LAST = "Last month of the quarter"
OTHER = "Other months"

# The name on the screen, and the value in the data
ORIGINS = {"New cars": "new", "Used cars from abroad": "imported"}

# Colors for the text boxes. The last line hides the link icon next to each title.
STYLE = """
<style>
.st-key-unofficial {border: 2px solid #e03a3e; border-radius: 8px; padding: 0.6rem 1rem;
                    width: fit-content;}
.blocks {display: flex; flex-wrap: wrap; gap: 0.75rem;}
.block {flex: 1 1 7.5rem; padding: 0.9rem 1.1rem; border-radius: 8px;
        background: rgba(128, 134, 142, 0.13);}
.block b {display: block; font-size: 1.7rem; line-height: 1.3;}
.block.red b {color: #e03a3e;}
.action {flex: 1 1 16rem; padding: 0.9rem 1.1rem; border-radius: 8px;
         border: 1px solid rgba(128, 134, 142, 0.35); border-left: 5px solid #e03a3e;}
.action b {display: block; font-size: 1.1rem; margin-bottom: 0.3rem;}
.big .block {flex-basis: 13rem;}
.big .block b {font-size: 2.6rem;}
.big .block.red, .big .block.red b {background: #d13438; color: white;}
.st-key-limits {background: rgba(242, 166, 0, 0.12);
                border-radius: 8px; padding: 1.25rem 1.5rem;}
[data-testid="stHeaderActionElements"] {display: none;}
</style>
"""

st.set_page_config(page_title="Tesla registrations in the Netherlands", layout="wide")
st.html(STYLE)

monthly = pd.read_csv("data/monthly_totals.csv", parse_dates=["month_start"])
with open("data/summary.json") as file:
    summary = json.load(file)
last_date = pd.Timestamp(summary["last_registration_date"])
last_date_text = f"{last_date.day} {last_date:%B %Y}"

st.title("Tesla's end of quarter peak in the Netherlands")
st.markdown(
    "Are more Teslas registered in **March, June, September and December** "
    "than in other months, and how many more?"
)
with st.container(key="unofficial"):
    st.markdown("**Unofficial personal project, not connected to Tesla**")
st.caption(f"Car registrations up to {last_date_text}.")

# Filters
year_column, model_column, origin_column = st.columns(3)
first_year, last_year = int(monthly["year"].min()), int(monthly["year"].max())
years = year_column.slider("Years", first_year, last_year, (2023, last_year))
model = model_column.selectbox("Model", ["All models"] + sorted(monthly["model"].unique()))
origin = origin_column.radio(
    "New or used", [*ORIGINS, "Both"], horizontal=True,
    help="**New:** not registered anywhere before.\n\n"
    "**Used from abroad:** first registered in another country, "
    "later brought to the Netherlands.",
)

same_model = monthly if model == "All models" else monthly[monthly["model"] == model]
selection = same_model if origin == "Both" else same_model[same_model["origin"] == ORIGINS[origin]]


def quarters_in_chosen_years(rows):
    """Calculate growth on all years first, then keep the chosen years."""
    table = quarter_table(rows, last_date)
    return table[table["year"].between(*years)]


quarters = quarters_in_chosen_years(selection)
selection = selection[selection["year"].between(*years)]

if quarters.empty:
    st.info("There are no registrations for this choice. Try other filters.")
    st.stop()



def show_blocks(blocks, size=""):
    """Show blocks next to each other. Each block is (number, text, important)."""
    html = "".join(
        f'<div class="block {"red" if important else ""}"><b>{number}</b>{text}</div>'
        for number, text, important in blocks
    )
    st.html(f'<div class="blocks {size}">{html}</div>')


def share_blocks(shares):
    """One block per name. The highest share is red, if it is a clear peak."""
    highest = max(shares.values())
    return [
        (f"{share:.0f}%", name, share == highest and share >= STRONG_PEAK)
        for name, share in shares.items()
    ]


# What this shows: every number is calculated from the selection
period = str(years[0]) if years[0] == years[1] else f"{years[0]} to {years[1]}"
share = last_month_share(quarters)
times = times_as_many(quarters)
st.subheader(f"What this shows, {period}")
show_blocks([
    (f"{share:.0f}%", "registered in the last month of a quarter. Equal months would give 33%.",
     share >= STRONG_PEAK),
    (f"{times:.1f}×" if times else "–",
     "as many registrations in the last month as in another month, on average", False),
    (f"{selection['registrations'].sum():,}", "registrations in total", False),
], size="big")

by_year = {year: last_month_share(rows) for year, rows in quarters.groupby("year")}
new_or_used = {
    name: last_month_share(table)
    for name, value in ORIGINS.items()
    if not (table := quarters_in_chosen_years(same_model[same_model["origin"] == value])).empty
}
year_side, origin_side = st.columns([3, 2])
with year_side:
    st.markdown("**Share of the last month, by year**")
    show_blocks(share_blocks(by_year))
with origin_side:
    st.markdown("**Share of the last month, new or used**")
    show_blocks(share_blocks(new_or_used))

# What a sales team could do: the text comes from suggestions() in analysis.py
first_month = selection.loc[selection["month"] % 3 == 1, "registrations"].sum()
first_month_share = 100 * first_month / selection["registrations"].sum()
st.subheader("What a sales team could do")
st.html('<div class="blocks">' + "".join(
    f'<div class="action"><b>{action}</b>{reason}</div>'
    for action, reason in suggestions(share, times, first_month_share, by_year)
) + "</div>")
st.caption(
    "These are suggestions based on registrations only. "
    "Check them with order and delivery data before you act."
)

# Monthly chart
st.subheader("Registrations per month")
chart_data = selection.groupby(["month_start", "month"], as_index=False)["registrations"].sum()
chart_data["type"] = (chart_data["month"] % 3 == 0).map({True: LAST, False: OTHER})
few_years = years[1] - years[0] < 2
label = "timeFormat(datum.value, '%b %Y')" if few_years else (
    "month(datum.value) == 0 ? timeFormat(datum.value, '%Y') : ''"
)
chart = (
    alt.Chart(chart_data)
    .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
    .encode(
        x=alt.X("yearmonth(month_start):O", title=None,
                axis=alt.Axis(labelExpr=label, labelAngle=-45 if few_years else 0,
                              labelOverlap=False, ticks=False)),
        y=alt.Y("registrations:Q", title="Registrations", axis=alt.Axis(tickCount=5)),
        color=alt.Color("type:N", title=None, legend=alt.Legend(orient="top", direction="vertical"),
                        scale=alt.Scale(domain=[LAST, OTHER], range=[RED, GRAY])),
        tooltip=[
            alt.Tooltip("month_start:T", title="Month", format="%B %Y"),
            alt.Tooltip("registrations:Q", title="Registrations", format=","),
            alt.Tooltip("type:N", title="Type"),
        ],
    )
    .properties(height=360)
)
st.altair_chart(chart, width="stretch")
highest = chart_data.loc[chart_data["registrations"].idxmax()]
st.caption(
    f"Highest month: {highest['month_start']:%B %Y}, "
    f"with {highest['registrations']:,} registrations."
)

# Table per quarter
st.subheader("Share of the last month, per quarter")
newest_first = quarters.sort_values(["year", "quarter"], ascending=False)
star = newest_first["complete"].map({True: "", False: " *"})
st.dataframe(
    pd.DataFrame({
        "Quarter": newest_first["year"].astype(str)
        + " Q" + newest_first["quarter"].astype(str) + star,
        "Registrations": newest_first["registrations"],
        "In the last month": newest_first["last_month"],
        "Share of the last month": newest_first["last_month_share"],
        "Growth vs same quarter last year": newest_first["growth"],
    }),
    hide_index=True,
    width="stretch",
    column_config={
        "Registrations": st.column_config.NumberColumn(format="localized"),
        "In the last month": st.column_config.NumberColumn(format="localized"),
        "Share of the last month": st.column_config.NumberColumn(format="%.1f%%"),
        "Growth vs same quarter last year": st.column_config.NumberColumn(format="%+.1f%%"),
    },
)
above = int((quarters["last_month_share"] > 100 / 3).sum())
st.caption(
    f"The last month has more than 33% of the registrations in {above} of {len(quarters)} quarters."
)
if not quarters["complete"].all():
    st.caption(f"\\* Not complete: the data runs to {last_date_text}.")

# Limits
with st.container(key="limits"):
    st.markdown(
        "#### Limits of this data\n"
        "- **Registrations are not sales.** A car can be ordered weeks before it is registered, "
        "and the data does not say who sold it.\n"
        "- **The data can show a peak, but not explain it.** Delivery planning, ship arrivals and "
        "quarterly targets are possible reasons, but this data cannot prove any of them.\n"
        "- **Older years are too low.** Exported cars are removed two years after export.\n"
        f"- **{summary['cars_without_date']:,} of {summary['total_cars']:,} cars** have no Dutch "
        "registration date. They are counted here but not shown in the chart.\n"
        "- **New or used is our own rule.** We call a car used from abroad if it was first "
        "registered more than 30 days before its first Dutch registration."
    )
st.caption("Source: Dutch public vehicle registration data (open data, CC0).")
