"""Step 2: clean the data, then export monthly totals for the app and Tableau.

The two files in data/ hold totals only, never license plates.
"""

import csv
import json
import sqlite3
from pathlib import Path

DATABASE = "tesla.db"
DATA_FOLDER = Path("data")

MONTHLY_TOTALS = """
    select
      year,
      quarter,
      month,
      substr(registration_date, 1, 7) || '-01' as month_start,
      model,
      origin,
      count(*) as registrations
    from vehicles
    where registration_date is not null
    group by year, quarter, month, month_start, model, origin
    order by year, month, model, origin
"""

SUMMARY = """
    select
      max(registration_date) as last_registration_date,
      count(*) as total_cars,
      sum(registration_date is null) as cars_without_date
    from vehicles
"""


def main():
    DATA_FOLDER.mkdir(exist_ok=True)
    connection = sqlite3.connect(DATABASE)
    connection.executescript(Path("clean.sql").read_text())

    result = connection.execute(MONTHLY_TOTALS)
    column_names = [column[0] for column in result.description]
    with open(DATA_FOLDER / "monthly_totals.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(column_names)
        writer.writerows(result)

    result = connection.execute(SUMMARY)
    names = [column[0] for column in result.description]
    summary = dict(zip(names, result.fetchone()))
    (DATA_FOLDER / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    connection.close()
    print(summary)


if __name__ == "__main__":
    main()
