# Tesla registrations in the Netherlands

**[Open the live app](https://tesla-registrations-nl.streamlit.app/)** | **[See the chart in Tableau Public](https://public.tableau.com/app/profile/trung.dang3340/viz/TeslaendofquarterpeakintheNetherlands/NewTeslasregisteredpermonthinNetherlandsunofficialpersonalproject)**

**Question:** how strong is the end of quarter peak in Tesla registrations?

**Answer:** strong, and only for new cars. From 2023 to 2026, 58% of new Tesla registrations fell in the last month of a quarter. If all months were equal, this would be 33%.

| Year | New cars registered | Share in the last month of a quarter |
|---|---|---|
| 2023 | 19,251 | 52% |
| 2024 | 29,974 | 57% |
| 2025 | 16,701 | 59% |
| 2026 (up to 29 December) | 17,376 | 67% |

Used cars from abroad show no peak: 34% in the same years.

**What a sales team could do with this:**

- Plan extra people and transport for March, June, September and December. These months have 2.8 times as many registrations as other months.
- Compare a quarter with the same quarter last year. The first month of a quarter has only 15% of the registrations, so it looks weak right after a peak.
- Find out why the peak grew from 52% to 67%. This needs order and delivery dates, which this data does not have.

![Screenshot of the app](images/app.png)

This is an unofficial personal project. It is not connected to Tesla.

## Definitions

- **Registration:** the first time a car is registered in the Netherlands. Each car counts once. A registration is not the same as a sale.
- **Last month of a quarter:** March, June, September or December.
- **Used car from abroad:** the car was first registered somewhere in the world more than 30 days before its first Dutch registration. The data calls this `imported`. All other cars are **new**.
- **Share over several years:** all registrations in the last months of the quarters, divided by all registrations. It is not an average of the yearly percentages.
- **Growth:** compared with the same quarter one year earlier.

## Limits

- The data can show a peak, but it cannot explain it.
- The data does not say who sold the car, and a car can be ordered weeks before it is registered.
- Older years are too low, because exported cars are removed two years after export. The data description does not say what happens to scrapped cars.
- 527 of 144,523 cars have no Dutch registration date. They are counted, but not shown in the chart.
- The fourth quarter of 2026 is not complete. The data runs to 29 December 2026.

## How it works

| File | What it does |
|---|---|
| `download.py` | Downloads all Tesla rows into a local SQLite database |
| `checks.sql` | First checks on the raw data |
| `clean.sql` | Makes one clean row per car |
| `build.py` | Runs `clean.sql` and exports monthly totals to `data/` |
| `queries.sql` | The analysis in SQL |
| `analysis.py` and `app.py` | The calculations and the Streamlit app |
| `test_data.py` | The tests |

The database contains license plates, so it stays on my computer. This repository holds monthly totals only.

## How to run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

To get new data and run all tests:

```bash
python download.py
python build.py
pytest
```

Without the database, `pytest` skips the tests that need it.

## How I used Claude Code

I wrote the brief: the question, the data source, the definitions I needed and the rules for the project. I wrote the first SQL checks and most of the model name rules myself. Claude Code wrote the rest of the code, tested it, and suggested the 30 day rule for used cars from abroad and the actions for a sales team. I built the Tableau chart myself, with step by step help from Claude Code.

It also found problems I had missed. The brand has a second spelling in the data (5,208 cars), and the data source sometimes serves two versions at the same time, which could mix up a download.

## Source

Dutch public vehicle registration data (open data, CC0).
