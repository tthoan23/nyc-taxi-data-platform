{{ config(materialized='table', schema='olap', tags=['olap']) }}

-- Mục 7.1, A21: ngày đón × giờ đón × zone đón × Vendor. Phục vụ BQ02 (theo giờ), BQ04 (lượt đón), BQ13.
-- time_key là khóa của phút đầu giờ (giờ × 60 + 1), nối được với dwh.dim_time.
select
    pickup_date_key::integer as date_key,
    {{ hour_key('pickup_ts') }} as time_key,
    pickup_location_key as location_key,
    vendor_key,
    sum(recorded_trip_count)::bigint as recorded_trip_count,
    sum(pickup_eligible_count)::bigint as pickup_eligible_count,                                      -- BQ04
    (sum(pickup_eligible_count) filter (where is_pickup_mappable))::bigint as pickup_mappable_count,
    sum(revenue_eligible_count)::bigint as revenue_eligible_count,                                    -- BQ02
    sum(total_amount * revenue_eligible_count)::decimal(18,2) as revenue_amount,                      -- BQ02, BQ13
    sum(total_amount)::decimal(18,2) as recorded_amount
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3, 4
