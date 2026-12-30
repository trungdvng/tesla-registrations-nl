-- Step 2: make the clean table "vehicles", with one row per car

drop table if exists vehicles;

create table vehicles as
select
  kenteken,

  -- Model: turn 45 spellings into five names
  case
    when handelsbenaming like '%MODEL 3%' or handelsbenaming in ('MODEL3', '003') then 'Model 3'
    when handelsbenaming like '%MODEL Y%' or handelsbenaming in ('MODELY', 'Y') then 'Model Y'
    when handelsbenaming like '%MODEL S%' or handelsbenaming in ('MODELS', 'S 75 D') then 'Model S'
    when handelsbenaming like '%MODEL X%' or handelsbenaming in ('MODELX', '90X') then 'Model X'
    when handelsbenaming like '%ROADSTER%' or handelsbenaming in ('TESLA RAODSTER', 'TYPE 001') then 'Roadster'
    else 'Unknown'
  end as model,

  -- The Dutch registration date looks like this: 2026-09-15T00:00:00.000
  -- substr(text, start, length) cuts out a piece of the text.
  -- Cars without this date get an empty year, quarter and month.
  cast(substr(datum_eerste_tenaamstelling_in_nederland_dt, 1, 4) as integer) as year,
  (cast(substr(datum_eerste_tenaamstelling_in_nederland_dt, 6, 2) as integer) + 2) / 3 as quarter,
  cast(substr(datum_eerste_tenaamstelling_in_nederland_dt, 6, 2) as integer) as month,
  substr(datum_eerste_tenaamstelling_in_nederland_dt, 1, 10) as registration_date,

  -- New or imported. Our rule: a car is imported if it was first registered
  -- somewhere in the world more than 30 days before its first Dutch registration.
  case
    when datum_eerste_tenaamstelling_in_nederland_dt is null then 'unknown'
    when julianday(datum_eerste_tenaamstelling_in_nederland_dt)
       - julianday(datum_eerste_toelating_dt) > 30 then 'imported'
    else 'new'
  end as origin
from raw_vehicles;
