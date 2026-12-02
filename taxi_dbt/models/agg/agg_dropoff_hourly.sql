{{ config(materialized='table', schema='dwh', tags=['agg']) }}

-- A14, mục 7.1: ngày trả × giờ trả × zone trả (BQ04 lượt trả, BQ12). Dòng giờ trả ngoài 2024-2025 có dropoff_date_key = 0 (A18).
-- Chỉ có hai tập dòng gắn với vai trò trả: Recorded và Drop-off Eligible (dropoff_ts > pickup_ts, A11).
select
    dropoff_date_key,
    hour(dropoff_ts)::tinyint as dropoff_hour,
    dropoff_location_key,
    sum(recorded_trip_count)::bigint as recorded_trip_count,
    sum(dropoff_eligible_count)::bigint as dropoff_eligible_count
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3
