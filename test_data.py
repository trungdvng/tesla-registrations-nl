"""Step 4: check that the numbers are right. Run with: pytest"""

import json
import sqlite3
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from analysis import quarter_table, suggestions

DUTCH_DATE = "datum_eerste_tenaamstelling_in_nederland_dt"

needs_database = pytest.mark.skipif(
    not Path("tesla.db").exists(),
    reason="tesla.db is not on GitHub. Run download.py and build.py first.",
)


@pytest.fixture
def database():
    connection = sqlite3.connect("tesla.db")
    yield connection
    connection.close()


@pytest.fixture
def monthly():
    return pd.read_csv("data/monthly_totals.csv")


@pytest.fixture
def summary():
    return json.loads(Path("data/summary.json").read_text())


# The clean table

@needs_database
def test_no_duplicate_plates(database):
    rows, plates = database.execute(
        "select count(*), count(distinct kenteken) from vehicles"
    ).fetchone()
    assert rows == plates


@needs_database
def test_no_cars_lost_in_cleaning(database):
    raw = database.execute("select count(*) from raw_vehicles").fetchone()
    clean = database.execute("select count(*) from vehicles").fetchone()
    assert raw == clean


@needs_database
def test_no_unknown_model_names(database):
    models = {row[0] for row in database.execute("select distinct model from vehicles")}
    assert models == {"Model 3", "Model S", "Model X", "Model Y", "Roadster"}


@needs_database
@pytest.mark.parametrize("model", ["Model 3", "Model S", "Model X", "Model Y", "Roadster"])
def test_model_name_matches_the_raw_name(database, model):
    """Finds a wrong label, such as a Model S that is counted as a Model 3."""
    labels = database.execute(
        """select distinct vehicles.model
           from vehicles join raw_vehicles using (kenteken)
           where raw_vehicles.handelsbenaming like '%' || ? || '%'""",
        [model],
    ).fetchall()
    assert labels == [(model,)]


# The exported totals

@needs_database
def test_monthly_totals_equal_yearly_totals(database, monthly):
    from_raw_data = dict(database.execute(
        f"""select cast(substr({DUTCH_DATE}, 1, 4) as integer), count(*)
            from raw_vehicles where {DUTCH_DATE} is not null group by 1"""
    ).fetchall())
    from_export = monthly.groupby("year")["registrations"].sum().to_dict()
    assert from_export == from_raw_data


@needs_database
def test_missing_dates_are_counted(database, summary):
    missing = database.execute(
        f"select count(*) from raw_vehicles where {DUTCH_DATE} is null"
    ).fetchone()[0]
    assert summary["cars_without_date"] == missing


def test_every_car_is_shown_or_reported(monthly, summary):
    shown = monthly["registrations"].sum()
    assert shown + summary["cars_without_date"] == summary["total_cars"]


def test_export_has_no_license_plates(monthly):
    assert list(monthly.columns) == [
        "year", "quarter", "month", "month_start", "model", "origin", "registrations",
    ]


# The calculations in the app

@needs_database
def test_app_numbers_equal_the_sql_query(database, monthly, summary):
    """Query 4 in queries.sql and quarter_table() must give the same answer."""
    query = Path("queries.sql").read_text().split(";")[3]
    from_sql = database.execute(query).fetchall()

    new_cars = monthly[monthly["origin"] == "new"]
    table = quarter_table(new_cars, summary["last_registration_date"])
    table = table[table["year"] >= 2023]
    columns = ["year", "quarter", "registrations", "last_month", "last_month_share", "growth"]
    from_app = table[columns].values.tolist()

    assert len(from_app) == len(from_sql)
    for app_row, sql_row in zip(from_app, from_sql):
        assert app_row == pytest.approx(sql_row, abs=0.051)  # SQL rounds to 1 decimal


def test_quarter_table_with_a_small_example():
    example = pd.DataFrame({
        "year": [2025, 2026, 2026, 2026, 2026],
        "quarter": [1, 1, 1, 1, 2],
        "month": [3, 1, 2, 3, 4],
        "registrations": [50, 20, 20, 60, 10],
    })
    table = quarter_table(example, "2026-04-10")
    # Q2 2026 is left out, because June has not started yet
    assert table[["year", "quarter"]].values.tolist() == [[2025, 1], [2026, 1]]
    assert table["last_month_share"].tolist() == [100, 60]
    assert table["growth"].iloc[1] == pytest.approx(100)
    assert table["complete"].all()


def test_suggestions_follow_the_data():
    peak = suggestions(58, 2.8, 15, {2023: 52, 2026: 67})
    assert len(peak) == 3
    assert "2.8×" in peak[0][1] and "15%" in peak[1][1]
    assert "grew" in peak[2][0] and "52% in 2023 to 67% in 2026" in peak[2][1]

    # A small change between the years is not worth an action
    assert len(suggestions(58, 2.8, 15, {2023: 57, 2026: 59})) == 2

    no_peak = suggestions(34, 1.0, 36, {2023: 31, 2026: 35})
    assert len(no_peak) == 1 and "no clear peak" in no_peak[0][1]


@pytest.mark.parametrize("model", ["All models", "Model 3", "Roadster"])
@pytest.mark.parametrize("origin", ["New cars", "Used cars from abroad", "Both"])
def test_app_runs_with_every_filter(model, origin):
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.selectbox[0].set_value(model)
    app.radio[0].set_value(origin)
    app.run()
    assert not app.exception
