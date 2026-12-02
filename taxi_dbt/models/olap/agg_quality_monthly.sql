{{ config(materialized='table', schema='olap', tags=['olap']) }}

-- Mục 7.1, A21: tháng đón × Vendor, đếm từng cờ chất lượng. Phục vụ BQ14 (tỷ lệ không hợp lệ = (recorded - valid) / recorded).
-- Mỗi cột *_count đếm dòng có cờ = true. Ba cờ có thể NULL có thêm *_evaluated_count làm mẫu số (chỉ dòng cờ không NULL).
select
    {{ month_key('pickup_date_key') }} as date_key,
    vendor_key,
    sum(recorded_trip_count)::bigint as recorded_trip_count,
    sum(valid_trip_count)::bigint as valid_trip_count,
    count(*) filter (where is_flex_fare) as flex_fare_count,                         -- TV13
    count(*) filter (where is_cbd_applicable) as cbd_applicable_count,               -- TV17
    count(*) filter (where is_pickup_mappable) as pickup_mappable_count,             -- TV15
    count(is_pickup_mappable) as pickup_mappable_evaluated_count,
    count(*) filter (where is_dropoff_mappable) as dropoff_mappable_count,           -- TV15
    count(is_dropoff_mappable) as dropoff_mappable_evaluated_count,
    count(*) filter (where is_negative_fare) as negative_fare_count,                 -- TV05
    count(*) filter (where is_negative_total) as negative_total_count,               -- TV05
    count(*) filter (where is_invalid_duration) as invalid_duration_count,           -- TV10
    count(*) filter (where is_distance_outlier) as distance_outlier_count,           -- TV09
    count(*) filter (where is_speed_outlier) as speed_outlier_count,                 -- TV10
    count(*) filter (where is_passenger_unknown) as passenger_unknown_count,         -- TV12
    count(*) filter (where is_total_inconsistent) as total_inconsistent_count,       -- TV08
    count(is_total_inconsistent) as total_inconsistent_evaluated_count,
    count(*) filter (where is_fee_component_missing) as fee_component_missing_count, -- TV13
    count(*) filter (where is_suspected_duplicate) as suspected_duplicate_count,     -- TV02
    count(*) filter (where quality_issue_count > 0) as trips_with_issue_count,
    sum(quality_issue_count)::bigint as quality_issue_total
from {{ ref('fact_taxi_trip') }}
group by 1, 2
