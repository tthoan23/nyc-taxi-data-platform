-- Nhận: bảng stage.clean_trip (chỉ các file của lần chạy này) và 7 dimension trong schema dds.
-- Làm:  tra khóa thay thế cho 7 dimension (thiếu hoặc ngoài phạm vi -> khóa 0 Missing, TV13) và nạp tăng dần theo source_file_id (xóa rồi chèn trong 1 transaction).
-- Trả:  bảng dds.fact_taxi_trip đúng 59 cột theo báo cáo mục 6.2.
{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='source_file_id',
    schema='dds'
) }}

select
    -- Khóa (11 cột)
    c.trip_key,
    coalesce(dp.date_key, 0)         as pickup_date_key,
    coalesce(dd.date_key, 0)         as dropoff_date_key,
    coalesce(tp.time_key, 0)         as pickup_time_key,
    coalesce(td.time_key, 0)         as dropoff_time_key,
    coalesce(lp.location_key, 0)     as pickup_location_key,
    coalesce(ld.location_key, 0)     as dropoff_location_key,
    coalesce(dv.vendor_key, 0)       as vendor_key,
    coalesce(dr.rate_code_key, 0)    as rate_code_key,
    coalesce(dpt.payment_type_key, 0) as payment_type_key,
    coalesce(dtp.trip_profile_key, 0) as trip_profile_key,

    -- Thời điểm gốc (2 cột)
    c.pickup_ts,
    c.dropoff_ts,

    -- Truy vết (7 cột)
    c.source_file_id,
    c.source_row_number,
    c.record_hash,
    c.source_batch_id,
    {{ var('rule_version') }}::integer as rule_version,
    current_timestamp                  as dw_created_at,
    current_timestamp                  as dw_updated_at,

    -- Vận tải (4 cột)
    c.trip_distance,
    c.passenger_count,
    c.trip_duration_seconds,
    c.trip_speed_mph,

    -- Tiền (13 cột)
    c.fare_amount,
    c.extra_amount,
    c.mta_tax,
    c.tip_amount,
    c.tolls_amount,
    c.improvement_surcharge,
    c.congestion_surcharge,
    c.airport_fee,
    c.cbd_congestion_fee,
    c.total_amount,
    c.known_component_sum,
    c.amount_residual,
    c.tip_percentage,

    -- Cột đếm 0/1 (8 cột)
    c.recorded_trip_count,
    c.valid_trip_count,
    c.revenue_eligible_count,
    c.passenger_eligible_count,
    c.speed_eligible_count,
    c.tip_eligible_count,
    c.pickup_eligible_count,
    c.dropoff_eligible_count,

    -- Cờ chất lượng (14 cột)
    c.is_flex_fare,
    c.is_cbd_applicable,
    c.is_pickup_mappable,
    c.is_dropoff_mappable,
    c.is_negative_fare,
    c.is_negative_total,
    c.is_invalid_duration,
    c.is_distance_outlier,
    c.is_speed_outlier,
    c.is_passenger_unknown,
    c.is_total_inconsistent,
    c.is_fee_component_missing,
    c.is_suspected_duplicate,
    c.quality_issue_count

from {{ source('stage', 'clean_trip') }} c
left join {{ ref('dim_date') }} dp
       on dp.full_date = cast(c.pickup_ts as date)
left join {{ ref('dim_date') }} dd
       on dd.full_date = cast(c.dropoff_ts as date)
left join {{ ref('dim_time') }} tp
       on tp.minute_of_day = extract(hour from c.pickup_ts)::integer * 60 + extract(minute from c.pickup_ts)::integer
left join {{ ref('dim_time') }} td
       on td.minute_of_day = extract(hour from c.dropoff_ts)::integer * 60 + extract(minute from c.dropoff_ts)::integer
left join {{ ref('dim_location') }} lp
       on lp.location_id = c.pickup_location_id
left join {{ ref('dim_location') }} ld
       on ld.location_id = c.dropoff_location_id
left join {{ ref('dim_vendor') }} dv
       on dv.vendor_id = c.vendor_id
left join {{ ref('dim_rate_code') }} dr
       on dr.rate_code_id = c.rate_code_id
left join {{ ref('dim_payment_type') }} dpt
       on dpt.payment_type_id = c.payment_type
left join {{ ref('dim_trip_profile') }} dtp
       on dtp.passenger_group = c.passenger_group
      and dtp.distance_band = c.distance_band
      and dtp.store_and_fwd_flag = c.store_and_fwd_group
