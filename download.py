"""Step 1: download all Tesla rows from the RDW open data API into SQLite."""

import sqlite3
import time
from email.utils import parsedate_to_datetime

import requests

URL = "https://opendata.rdw.nl/resource/m9d7-ebf2.json"
TESLA_ONLY = "merk in('TESLA', 'TESLA MOTORS')"
DATABASE = "tesla.db"
PAGE_SIZE = 50_000

COLUMNS = [
    "kenteken",
    "merk",
    "voertuigsoort",
    "handelsbenaming",
    "datum_eerste_toelating_dt",
    "datum_eerste_tenaamstelling_in_nederland_dt",
    "catalogusprijs",
]


# Piece 1: ask RDW one question
def ask_rdw(params):
    """Return the rows RDW sends back, and the version of the data they come from."""
    response = requests.get(URL, params=params, timeout=120)
    response.raise_for_status()  # stop if RDW returns an error
    version = parsedate_to_datetime(response.headers["X-SODA2-Truth-Last-Modified"])
    return response.json(), version


# Piece 2: find the newest version and how many Teslas it has
def find_newest_version():
    """RDW can serve an old and a new version at the same time.
    Ask 10 times and keep the newest."""
    answers = []
    for _ in range(10):
        rows, version = ask_rdw({"$select": "count(*) as total", "$where": TESLA_ONLY})
        answers.append((version, int(rows[0]["total"])))
    return max(answers)


# Piece 3: get the rows page by page
def download_page(offset, wanted_version):
    """Get one page. Ask again if it comes from another version."""
    for _ in range(30):
        rows, version = ask_rdw({
            "$select": ", ".join(COLUMNS),
            "$where": TESLA_ONLY,
            "$order": "kenteken",
            "$limit": PAGE_SIZE,
            "$offset": offset,
        })
        if version == wanted_version:
            return rows
        time.sleep(1)
    raise SystemExit("RDW kept sending another version. Nothing saved, try again later.")


# Piece 4: save everything in SQLite
def save(rows):
    """Replace the table raw_vehicles with the new rows."""
    connection = sqlite3.connect(DATABASE)
    connection.execute("DROP TABLE IF EXISTS raw_vehicles")
    connection.execute("""
        CREATE TABLE raw_vehicles (
            kenteken TEXT,
            merk TEXT,
            voertuigsoort TEXT,
            handelsbenaming TEXT,
            datum_eerste_toelating_dt TEXT,
            datum_eerste_tenaamstelling_in_nederland_dt TEXT,
            catalogusprijs INTEGER
        )
    """)
    # RDW leaves empty fields out. row.get() then gives None, which becomes NULL.
    values = [[row.get(column) for column in COLUMNS] for row in rows]
    connection.executemany("INSERT INTO raw_vehicles VALUES (?, ?, ?, ?, ?, ?, ?)", values)
    connection.commit()
    connection.close()


def main():
    version, total = find_newest_version()
    print(f"RDW has {total:,} Teslas (data version: {version:%d %B %Y %H:%M} UTC)")

    all_rows = []
    for offset in range(0, total, PAGE_SIZE):
        all_rows += download_page(offset, version)
        print(f"Downloaded {len(all_rows):,} rows")

    if len(all_rows) != total:
        raise SystemExit(f"Expected {total:,} rows, got {len(all_rows):,}. Nothing saved.")

    save(all_rows)
    print(f"Saved in {DATABASE}, table raw_vehicles")


if __name__ == "__main__":
    main()
