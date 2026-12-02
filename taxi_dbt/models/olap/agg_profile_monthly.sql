{{ config(materialized='table', schema='olap', tags=['olap']) }}

-- Mục 7.1, A21: tháng đón × Rate Code × Trip Profile. Phục vụ BQ05 (số chuyến theo nhóm khách, biểu giá, quãng đường)
-- và BQ08 (tip %, tốc độ theo Rate Code). date_key là ngày 1 của tháng.
select
    {{ month_key('pickup_date_key') }} as date_key,
    rate_code_key,
    trip_profile_key,
    sum(recorded_trip_count)::bigint as recorded_trip_count,                                          -- BQ05
    sum(valid_trip_count)::bigint as valid_trip_count,
    sum(passenger_eligible_count)::bigint as passenger_eligible_count,                                -- độ phủ số khách (TV12)
    sum(speed_eligible_count)::bigint as speed_eligible_count,                                        -- BQ08
    sum(trip_speed_mph * speed_eligible_count) as speed_sum,
    sum(tip_eligible_count)::bigint as tip_eligible_count,
    sum(tip_percentage * tip_eligible_count) as tip_pct_sum,
    sum(tip_amount * tip_eligible_count)::decimal(18,2) as tip_amount_sum,
    sum(fare_amount * tip_eligible_count)::decimal(18,2) as fare_sum_tip
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3
