"""The calculations behind the app. The tests compare them with queries.sql."""

import pandas as pd

STRONG_PEAK = 40  # equal months give 33%, so from 40% we call it a clear peak


def quarter_table(monthly, last_date):
    """Return one row per quarter: registrations, share of the last month, growth.

    monthly:   rows from monthly_totals.csv, already filtered on model and origin
    last_date: the last registration date in the data
    """
    monthly = monthly.copy()
    is_last_month = monthly["month"] % 3 == 0  # March, June, September, December
    monthly["last_month"] = monthly["registrations"].where(is_last_month, 0)
    table = monthly.groupby(["year", "quarter"], as_index=False)[
        ["registrations", "last_month"]
    ].sum()
    table["last_month_share"] = 100 * table["last_month"] / table["registrations"]

    # Growth: put the same quarter of last year next to each quarter
    last_year = table[["year", "quarter", "registrations"]].copy()
    last_year["year"] += 1
    last_year = last_year.rename(columns={"registrations": "last_year"})
    table = table.merge(last_year, on=["year", "quarter"], how="left")
    table["growth"] = 100 * (table["registrations"] / table["last_year"] - 1)

    # Leave out a quarter whose last month has not started, and mark an unfinished one
    last_date = pd.Timestamp(last_date)
    last_month_start = pd.to_datetime(
        {"year": table["year"], "month": table["quarter"] * 3, "day": 1}
    )
    table["complete"] = last_month_start + pd.offsets.MonthEnd(1) <= last_date
    return table[last_month_start <= last_date].reset_index(drop=True)


def last_month_share(table):
    """Share of all registrations that fall in the last month of a quarter, in %."""
    return 100 * table["last_month"].sum() / table["registrations"].sum()


def times_as_many(table):
    """An average last month divided by an average other month."""
    other_months = table["registrations"].sum() - table["last_month"].sum()
    if other_months == 0:
        return None
    # A quarter has two other months, so their average is half of their total
    return table["last_month"].sum() / (other_months / 2)


def suggestions(share, times, first_month_share, by_year):
    """Return actions for a sales team as (action, reason). Every number comes from the data.

    share:             share of the last month in a quarter, in %
    times:             an average last month divided by an average other month
    first_month_share: share of the first month in a quarter, in %
    by_year:           {year: share of the last month}
    """
    if share < STRONG_PEAK:
        return [(
            "No extra planning for the end of a quarter",
            f"There is no clear peak here. The last month has {share:.0f}%, "
            "and equal months would give 33%.",
        )]

    how_many = f"{times:.1f}× as many registrations as other months" if times else "all registrations"
    actions = [
        (
            "Plan extra people and transport for the last month",
            f"March, June, September and December have {how_many}.",
        ),
        (
            "Compare a quarter with the same quarter last year",
            f"The first month of a quarter has only {first_month_share:.0f}% of the "
            "registrations, so it looks weak right after a peak.",
        ),
    ]

    first_year, last_year = min(by_year), max(by_year)
    change = by_year[last_year] - by_year[first_year]
    if abs(change) >= 5:
        actions.append((
            f"Find out why the peak {'grew' if change > 0 else 'became smaller'}",
            f"The last month went from {by_year[first_year]:.0f}% in {first_year} to "
            f"{by_year[last_year]:.0f}% in {last_year}. "
            "Order and delivery dates could show the reason. This data does not have them.",
        ))
    return actions
