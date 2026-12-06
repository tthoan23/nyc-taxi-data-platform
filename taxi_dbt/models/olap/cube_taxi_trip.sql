-- Nhận: bảng dds.fact_taxi_trip và 5 dimension (dim_date, dim_location, dim_vendor, dim_payment_type, dim_rate_code).
-- Làm:  tạo 1 bảng OLAP tổng hợp theo ROLLUP thời gian (năm/quý/tháng) và CUBE 4 chiều (borough, vendor, payment, rate_code); chỉ lưu tử số và mẫu số.
-- Trả:  bảng olap.cube_taxi_trip phục vụ trực tiếp BQ01-BQ03, BQ07-BQ11, BQ13, BQ14.
{{ config(materialized='table', schema='olap') }}

with base as (
    select
        d.calendar_year,
        d.quarter_number,
        d.month_number,
        l.borough_name,
        v.vendor_label,
        p.payment_type_name,
        r.rate_code_name,
        f.recorded_trip_count,
        f.valid_trip_count,
        f.revenue_eligible_count,
        f.passenger_eligible_count,
        f.speed_eligible_count,
        f.tip_eligible_count,
        f.pickup_eligible_count,
        f.dropoff_eligible_count,
        coalesce(f.passenger_count, 0) * f.passenger_eligible_count            as passenger_sum,
        coalesce(f.trip_distance, 0) * f.valid_trip_count                      as distance_sum,
        coalesce(f.trip_duration_seconds, 0) * f.valid_trip_count              as duration_seconds_sum,
        coalesce(f.trip_speed_mph, 0) * f.speed_eligible_count                 as speed_sum,
        coalesce(f.tip_percentage, 0) * f.tip_eligible_count                   as tip_pct_sum,
        coalesce(f.tip_amount, 0) * f.tip_eligible_count                       as tip_amount_tip_sum,
        coalesce(f.fare_amount, 0) * f.tip_eligible_count                      as fare_amount_tip_sum,
        f.total_amount                                                         as recorded_amount,
        case when f.total_amount < 0 then f.total_amount else 0 end            as negative_amount,
        f.total_amount * f.revenue_eligible_count                              as revenue_amount,
        coalesce(f.fare_amount, 0) * f.revenue_eligible_count                  as revenue_fare_amount,
        coalesce(f.extra_amount, 0) * f.revenue_eligible_count                 as revenue_extra_amount,
        coalesce(f.mta_tax, 0) * f.revenue_eligible_count                      as revenue_mta_tax,
        coalesce(f.tip_amount, 0) * f.revenue_eligible_count                   as revenue_tip_amount,
        coalesce(f.tolls_amount, 0) * f.revenue_eligible_count                 as revenue_tolls_amount,
        coalesce(f.improvement_surcharge, 0) * f.revenue_eligible_count        as revenue_improvement_surcharge,
        coalesce(f.congestion_surcharge, 0) * f.revenue_eligible_count         as revenue_congestion_surcharge,
        coalesce(f.airport_fee, 0) * f.revenue_eligible_count                  as revenue_airport_fee,
        coalesce(f.cbd_congestion_fee, 0) * f.revenue_eligible_count           as revenue_cbd_congestion_fee,
        coalesce(f.amount_residual, 0) * f.revenue_eligible_count              as revenue_residual,
        case when f.quality_issue_count > 0 then 1 else 0 end                  as trips_with_issue_count,
        f.is_flex_fare                                                         as flex_fare_count
    from {{ ref('fact_taxi_trip') }} f
    join {{ ref('dim_date') }} d         on d.date_key = f.pickup_date_key
    join {{ ref('dim_location') }} l     on l.location_key = f.pickup_location_key
    join {{ ref('dim_vendor') }} v       on v.vendor_key = f.vendor_key
    join {{ ref('dim_payment_type') }} p on p.payment_type_key = f.payment_type_key
    join {{ ref('dim_rate_code') }} r    on r.rate_code_key = f.rate_code_key
)
select
    case
        when grouping(calendar_year) = 1 then 'All'
        when grouping(quarter_number) = 1 then 'Year'
        when grouping(month_number) = 1 then 'Quarter'
        else 'Month'
    end as time_level,
    calendar_year,
    quarter_number,
    month_number,
    case when grouping(borough_name) = 1      then 'ALL' else borough_name      end as borough_name,
    case when grouping(vendor_label) = 1      then 'ALL' else vendor_label      end as vendor_label,
    case when grouping(payment_type_name) = 1 then 'ALL' else payment_type_name end as payment_type_name,
    case when grouping(rate_code_name) = 1    then 'ALL' else rate_code_name    end as rate_code_name,
    sum(recorded_trip_count)           as recorded_trip_count,
    sum(valid_trip_count)              as valid_trip_count,
    sum(revenue_eligible_count)        as revenue_eligible_count,
    sum(passenger_eligible_count)      as passenger_eligible_count,
    sum(speed_eligible_count)          as speed_eligible_count,
    sum(tip_eligible_count)            as tip_eligible_count,
    sum(pickup_eligible_count)         as pickup_eligible_count,
    sum(dropoff_eligible_count)        as dropoff_eligible_count,
    sum(passenger_sum)                 as passenger_sum,
    round(sum(distance_sum), 4)        as distance_sum,
    sum(duration_seconds_sum)          as duration_seconds_sum,
    round(sum(speed_sum), 4)           as speed_sum,
    round(sum(tip_pct_sum), 4)         as tip_pct_sum,
    round(sum(tip_amount_tip_sum), 2)  as tip_amount_tip_sum,
    round(sum(fare_amount_tip_sum), 2) as fare_amount_tip_sum,
    round(sum(recorded_amount), 2)     as recorded_amount,
    round(sum(negative_amount), 2)     as negative_amount,
    round(sum(revenue_amount), 2)      as revenue_amount,
    round(sum(revenue_fare_amount), 2)            as revenue_fare_amount,
    round(sum(revenue_extra_amount), 2)           as revenue_extra_amount,
    round(sum(revenue_mta_tax), 2)                as revenue_mta_tax,
    round(sum(revenue_tip_amount), 2)             as revenue_tip_amount,
    round(sum(revenue_tolls_amount), 2)           as revenue_tolls_amount,
    round(sum(revenue_improvement_surcharge), 2)  as revenue_improvement_surcharge,
    round(sum(revenue_congestion_surcharge), 2)   as revenue_congestion_surcharge,
    round(sum(revenue_airport_fee), 2)            as revenue_airport_fee,
    round(sum(revenue_cbd_congestion_fee), 2)     as revenue_cbd_congestion_fee,
    round(sum(revenue_residual), 2)               as revenue_residual,
    sum(trips_with_issue_count)        as trips_with_issue_count,
    sum(flex_fare_count)               as flex_fare_count
from base
group by
    rollup (calendar_year, quarter_number, month_number),
    cube (borough_name, vendor_label, payment_type_name, rate_code_name)
