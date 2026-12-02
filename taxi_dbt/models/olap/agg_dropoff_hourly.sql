{{ config(materialized='table', schema='olap', tags=['olap']) }}

-- Mục 7.1, A21: ngày trả × giờ trả × zone trả. Phục vụ BQ04 (lượt trả), BQ12.
-- Giờ trả ngoài 2024-2025 có date_key = 0 (A18). Chỉ có hai tập gắn với vai trò trả: Recorded và Drop-off Eligible (A11).
select
    dropoff_date_key::integer as date_key,
    {{ hour_key('dropoff_ts') }} as time_key,
    dropoff_location_key as location_key,
    sum(recorded_trip_count)::bigint as recorded_trip_count,
    sum(dropoff_eligible_count)::bigint as dropoff_eligible_count,                                    -- BQ04
    (sum(dropoff_eligible_count) filter (where is_dropoff_mappable))::bigint as dropoff_mappable_count  -- Spatial Eligible, BQ12
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3
