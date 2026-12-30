-- Step 1 checks on the table raw_vehicles

-- 1. How many rows are there in total?
select count(*) from raw_vehicles;

-- 2. Are there license plates (kenteken) that appear more than once?
--    Show only how many, never the plates themselves.
select count(*) - count(distinct kenteken) from raw_vehicles;

-- 3. How many rows have no first registration date in the Netherlands
--    (datum_eerste_tenaamstelling_in_nederland_dt)?
select count(*) from raw_vehicles where datum_eerste_tenaamstelling_in_nederland_dt is null;


select handelsbenaming, count(*) as cars
from raw_vehicles
group by handelsbenaming
order by cars desc;