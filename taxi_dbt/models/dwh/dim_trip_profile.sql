-- Dim Trip Profile (mục 5.7, 5.8): junk dimension 4 x 6 x 3 = 72 tổ hợp và khóa 0 Missing. Type 0.
-- trip_profile_key = (passenger_order - 1) * 18 + (distance_order - 1) * 3 + saf_order, từ 1 đến 72.
-- Các cột *_order cũng là cột sắp xếp trong Power BI.
with passenger(passenger_order, passenger_group) as (
    values (1, 'Solo'), (2, 'Small Group'), (3, 'Large Group'), (4, 'Unknown')
),
distance(distance_order, distance_band) as (
    values (1, 'Short'), (2, 'Medium'), (3, 'Long'), (4, 'Very Long'), (5, 'Outlier'), (6, 'Invalid')
),
saf(saf_order, store_and_forward) as (
    values (1, 'Y'), (2, 'N'), (3, 'Unknown')
)
select 0::integer as trip_profile_key,
       'Missing' as passenger_group, 0::integer as passenger_order,
       'Missing' as distance_band, 0::integer as distance_order,
       'Missing' as store_and_forward, 0::integer as saf_order
union all
select
    ((p.passenger_order - 1) * 18 + (d.distance_order - 1) * 3 + s.saf_order)::integer,
    p.passenger_group, p.passenger_order::integer,
    d.distance_band, d.distance_order::integer,
    s.store_and_forward, s.saf_order::integer
from passenger p cross join distance d cross join saf s
