"""The calculations behind the app. The tests compare them with queries.sql."""

import pandas as pd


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
