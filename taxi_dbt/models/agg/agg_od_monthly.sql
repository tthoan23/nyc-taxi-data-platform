{{ config(materialized='table', schema='dwh', tags=['agg']) }}

-- A14, mục 7.1: tháng đón × zone đón × zone trả (BQ06). Top N tuyến xếp theo valid_trip_count (mục 6.5).
select
    {{ month_key('pickup_date_key') }} as month_date_key,
    pickup_location_key,
    dropoff_location_key,
    sum(recorded_trip_count)::bigint as recorded_trip_count,
    sum(valid_trip_count)::bigint as valid_trip_count,
    sum(revenue_eligible_count)::bigint as revenue_eligible_count,
    sum(total_amount * revenue_eligible_count) as revenue_amount,
    sum(trip_distance * valid_trip_count) as distance_valid_sum,
    sum(trip_duration_seconds * valid_trip_count)::bigint as duration_valid_seconds_sum
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3
