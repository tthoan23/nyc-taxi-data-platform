{{ config(materialized='table', schema='olap', tags=['olap']) }}

-- Mục 7.1, A21: ngày đón × zone đón × Vendor × Payment Type × Rate Code. Phục vụ BQ01-03, 07-11, 13.
-- Không có dòng tổng. Khóa trùng tên với dimension (date_key, location_key, ...) để Power BI nối thẳng.
-- Tập dòng của từng measure theo mục 4.6; tiền DECIMAL(18,2), số đếm BIGINT.
select
    pickup_date_key::integer as date_key,
    pickup_location_key as location_key,
    vendor_key,
    payment_type_key,
    rate_code_key,
    -- Số dòng của tập
    sum(recorded_trip_count)::bigint as recorded_trip_count,                                          -- BQ01, BQ03
    sum(valid_trip_count)::bigint as valid_trip_count,                                                -- BQ01, BQ09
    sum(revenue_eligible_count)::bigint as revenue_eligible_count,                                    -- BQ02, BQ07 (mẫu số doanh thu mỗi chuyến)
    sum(pickup_eligible_count)::bigint as pickup_eligible_count,                                      -- BQ12
    (sum(pickup_eligible_count) filter (where is_pickup_mappable))::bigint as pickup_mappable_count,    -- Spatial Eligible (TV15), BQ12
    sum(passenger_eligible_count)::bigint as passenger_eligible_count,                                -- BQ01 (TV12)
    sum(speed_eligible_count)::bigint as speed_eligible_count,                                        -- BQ08 (TV10)
    sum(tip_eligible_count)::bigint as tip_eligible_count,                                            -- BQ08 (TV11)
    -- Tiền và tử số
    sum(total_amount * revenue_eligible_count)::decimal(18,2) as revenue_amount,                      -- Doanh thu (TV05-07)
    sum(total_amount)::decimal(18,2) as recorded_amount,                                              -- Tổng tiền ghi nhận
    coalesce(sum(total_amount) filter (where total_amount < 0), 0)::decimal(18,2) as negative_amount, -- TV05
    sum(passenger_count * passenger_eligible_count)::bigint as passenger_sum,                         -- BQ01
    sum(trip_distance * valid_trip_count) as distance_sum,                                            -- tập Valid, dặm
    sum(trip_duration_seconds * valid_trip_count)::bigint as duration_sum,                            -- tập Valid, giây
    sum(trip_speed_mph * speed_eligible_count) as speed_sum,                                          -- BQ08
    sum(tip_percentage * tip_eligible_count) as tip_pct_sum,                                          -- BQ08
    sum(tip_amount * tip_eligible_count)::decimal(18,2) as tip_amount_sum,                            -- chỉ số phụ tip
    sum(fare_amount * tip_eligible_count)::decimal(18,2) as fare_sum_tip,                             -- mẫu số chỉ số phụ tip
    -- BQ10: thành phần tiền trên tập Revenue Eligible; cộng lại bằng revenue_amount
    sum(fare_amount * revenue_eligible_count)::decimal(18,2) as revenue_fare_amount,
    sum(extra_amount * revenue_eligible_count)::decimal(18,2) as revenue_extra_amount,
    sum(mta_tax * revenue_eligible_count)::decimal(18,2) as revenue_mta_tax,
    sum(tip_amount * revenue_eligible_count)::decimal(18,2) as revenue_tip_amount,
    sum(tolls_amount * revenue_eligible_count)::decimal(18,2) as revenue_tolls_amount,
    sum(improvement_surcharge * revenue_eligible_count)::decimal(18,2) as revenue_improvement_surcharge,
    sum(congestion_surcharge * revenue_eligible_count)::decimal(18,2) as revenue_congestion_surcharge,
    sum(airport_fee * revenue_eligible_count)::decimal(18,2) as revenue_airport_fee,
    sum(cbd_congestion_fee * revenue_eligible_count)::decimal(18,2) as revenue_cbd_congestion_fee,
    sum(amount_residual * revenue_eligible_count)::decimal(18,2) as revenue_residual                  -- TV08
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3, 4, 5
