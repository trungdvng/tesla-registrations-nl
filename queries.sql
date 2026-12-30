-- Step 3: the analysis. All queries read the clean table "vehicles".


-- 1. Registrations per month and per model
select year, month, model, count(*) as registrations
from vehicles
where year >= 2023
group by year, month, model
order by year, month, model;


-- 2. Share of each quarter that falls in its last month
--    Even months would give about 33%.
--    month % 3 = 0 is true for March, June, September and December.
select
  year,
  quarter,
  count(*) as registrations,
  sum(month % 3 = 0) as last_month,
  round(100.0 * sum(month % 3 = 0) / count(*), 1) as last_month_share
from vehicles
where year >= 2023
group by year, quarter
order by year, quarter;


-- 3. Growth compared with the same quarter last year
--    lag() looks at the row before. "partition by quarter" puts all first
--    quarters together, so the row before Q1 2026 is Q1 2025.
with quarters as (
  select year, quarter, count(*) as registrations
  from vehicles
  where year >= 2018
  group by year, quarter
),
compared as (
  select
    *,
    lag(registrations) over (partition by quarter order by year) as last_year
  from quarters
)
select
  year,
  quarter,
  registrations,
  last_year,
  round(100.0 * (registrations - last_year) / last_year, 1) as growth_percent
from compared
where year >= 2023
order by year, quarter;


-- 4. The same results for new cars only: this is the main result
with quarters as (
  select
    year,
    quarter,
    count(*) as registrations,
    sum(month % 3 = 0) as last_month
  from vehicles
  where year >= 2018 and origin = 'new'
  group by year, quarter
),
compared as (
  select
    *,
    lag(registrations) over (partition by quarter order by year) as last_year
  from quarters
)
select
  year,
  quarter,
  registrations,
  last_month,
  round(100.0 * last_month / registrations, 1) as last_month_share,
  round(100.0 * (registrations - last_year) / last_year, 1) as growth_percent
from compared
where year >= 2023
order by year, quarter;
