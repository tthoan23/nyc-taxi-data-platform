{{ config(materialized='table', schema='olap', tags=['olap']) }}

-- Mục 7.1, A21: tháng đón × zone đón × zone trả. Phục vụ BQ06 (Top N tuyến xếp theo valid_trip_count, tỷ trọng tuyến).
-- date_key là ngày 1 của tháng. Có hai vai trò zone nên khóa tên pickup_location_key và dropoff_location_key.
select
    {{ month_key('pickup_date_key') }} as date_key,
    pickup_location_key,
    dropoff_location_key,
    sum(recorded_trip_count)::bigint as recorded_trip_count,
    sum(valid_trip_count)::bigint as valid_trip_count
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3
