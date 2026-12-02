{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='source_file_id',
    on_schema_change='fail',
    pre_hook="set preserve_insertion_order = true",
    post_hook="{{ reconcile_suspected_duplicates() }}"
) }}

-- Fact Taxi Trip (báo cáo 4.2, 4.5, 4.6, 6.2). Grain: một chuyến có giờ đón trong 2024-2025 (TV03) sau khi
-- loại dòng trùng toàn bộ (TV01). Giữ cả dòng lỗi và gắn cờ (TV04). rule_version = {{ var('rule_version') }}.
--
-- Incremental theo source_file_id, không theo mốc thời gian: mỗi lần xử lý một tập file rồi xóa các dòng cũ của
-- chúng và chèn lại. Tập file lấy từ --vars '{"source_file_ids": [...]}' (do block run_dbt_dds truyền); không có
-- vars thì tự chọn các file mà batch trong staging khác batch trong Fact. Dòng chèn theo thứ tự pickup_ts để
-- zonemap của DuckDB lọc theo ngày hiệu quả.
{% set ids = var('source_file_ids', []) %}
with pending as (
{%- if ids | length > 0 %}
    select unnest([{{ ids | join(', ') }}])::integer as source_file_id
{%- elif is_incremental() %}
    select s.source_file_id
    from (select source_file_id, max(source_batch_id) as batch_id
          from {{ source('staging', 'yellow_trips') }} where source_file_id > 0 group by 1) s
    left join (select source_file_id, max(source_batch_id) as batch_id from {{ this }} group by 1) f
        using (source_file_id)
    where f.batch_id is distinct from s.batch_id
{%- else %}
    select distinct source_file_id from {{ source('staging', 'yellow_trips') }} where source_file_id > 0
{%- endif %}
),

kept as (  -- TV03 (giờ đón trong kỳ) và TV01 (bỏ bản trùng toàn bộ, đã ghi ở audit.duplicate_log)
    select s.*
    from {{ source('staging', 'yellow_trips') }} s
    anti join {{ ref('duplicate_log') }} d
        on d.source_file_id = s.source_file_id and d.source_row_number = s.source_row_number
    where s.source_file_id in (select source_file_id from pending)
      and {{ pickup_in_scope('s.tpep_pickup_datetime') }}
),

typed as (  -- tiền DECIMAL(18,2) (mục 6.3); giá trị trống giữ NULL, không điền 0 (mục 1.3)
    select
        source_file_id, source_row_number, record_hash, source_batch_id,
        tpep_pickup_datetime as pickup_ts, tpep_dropoff_datetime as dropoff_ts,
        VendorID, RatecodeID, PULocationID, DOLocationID, payment_type,
        upper(trim(store_and_fwd_flag)) as store_and_fwd,
        passenger_count::integer as passenger_count,
        trip_distance,
        date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) as trip_duration_seconds,
        fare_amount::decimal(18,2) as fare_amount,
        extra::decimal(18,2) as extra_amount,
        mta_tax::decimal(18,2) as mta_tax,
        tip_amount::decimal(18,2) as tip_amount,
        tolls_amount::decimal(18,2) as tolls_amount,
        improvement_surcharge::decimal(18,2) as improvement_surcharge,
        congestion_surcharge::decimal(18,2) as congestion_surcharge,
        Airport_fee::decimal(18,2) as airport_fee,
        cbd_congestion_fee::decimal(18,2) as cbd_congestion_fee,     -- TV17: NULL ở các dòng 2024 (file không có cột)
        total_amount::decimal(18,2) as total_amount
    from kept
),

derived as (
    select
        *,
        -- TV10: tốc độ mph; NULL khi không tính được (thời lượng <= 0 hoặc thiếu quãng đường)
        case when trip_duration_seconds > 0 and trip_distance is not null
             then 3600.0 * trip_distance / trip_duration_seconds end as trip_speed_mph,
        -- TV08: khoản trống tính 0
        (coalesce(fare_amount, 0) + coalesce(extra_amount, 0) + coalesce(mta_tax, 0) + coalesce(tip_amount, 0)
         + coalesce(tolls_amount, 0) + coalesce(improvement_surcharge, 0) + coalesce(congestion_surcharge, 0)
         + coalesce(airport_fee, 0) + coalesce(cbd_congestion_fee, 0))::decimal(18,2) as known_component_sum,
        pickup_ts >= timestamp '2025-01-05' as cbd_applicable                                    -- TV17
    from typed
),

measured as (
    select
        *,
        (total_amount - known_component_sum)::decimal(18,2) as amount_residual,                  -- TV08
        -- Có khoản thành phần trống (CBD không xét khi chưa áp dụng); dùng cho is_total_inconsistent
        (fare_amount is null or extra_amount is null or mta_tax is null or tip_amount is null
         or tolls_amount is null or improvement_surcharge is null or congestion_surcharge is null
         or airport_fee is null or (cbd_applicable and cbd_congestion_fee is null)) as component_missing,
        -- Tập Valid (mục 4.6; TV04, TV09, TV10)
        coalesce(trip_duration_seconds > 0 and trip_duration_seconds <= 86400
                 and trip_distance > 0 and trip_distance <= 100
                 and fare_amount >= 0 and total_amount > 0, false) as in_valid
    from derived
),

flagged as (
    select
        *,
        -- Cờ loại Mô tả (mục 4.5)
        coalesce(payment_type = 0, false) as is_flex_fare,                                       -- TV13
        cbd_applicable as is_cbd_applicable,                                                     -- TV17
        case when PULocationID is null then null else PULocationID between 1 and 263 end as is_pickup_mappable,   -- TV15
        case when DOLocationID is null then null else DOLocationID between 1 and 263 end as is_dropoff_mappable,  -- TV15
        -- Cờ loại Lỗi: NULL khi thiếu dữ liệu để đánh giá
        fare_amount < 0 as is_negative_fare,                                                     -- TV05
        total_amount < 0 as is_negative_total,                                                   -- TV05
        case when pickup_ts is null or dropoff_ts is null then null
             else trip_duration_seconds <= 0 or trip_duration_seconds > 86400 end as is_invalid_duration,   -- TV10
        trip_distance > 100 as is_distance_outlier,                                              -- TV09
        trip_speed_mph > 80 as is_speed_outlier,                                                 -- TV10
        (passenger_count is null or passenger_count = 0 or passenger_count > 6) as is_passenger_unknown,   -- TV12
        case when total_amount is null or component_missing then null
             else abs(amount_residual) > 0.01 end as is_total_inconsistent,                      -- TV08
        (congestion_surcharge is null or airport_fee is null
         or (cbd_applicable and cbd_congestion_fee is null)) as is_fee_component_missing,        -- TV13
        false as is_suspected_duplicate,                       -- TV02: macro reconcile_suspected_duplicates đặt sau khi chèn
        -- Các tập dòng tính KPI (mục 4.6), cột đếm 0/1
        coalesce(in_valid and passenger_count between 1 and 6, false) as in_passenger,           -- TV12 (cột đếm không NULL)
        coalesce(in_valid and trip_duration_seconds >= 60 and trip_distance >= 0.1 and trip_speed_mph <= 80, false) as in_speed,   -- TV10
        coalesce(in_valid and payment_type = 1 and fare_amount >= 3 and tip_amount >= 0, false) as in_tip,      -- TV11
        coalesce(total_amount > 0 and total_amount <= 1000 and fare_amount >= 0 and fare_amount <= 1000
                 and coalesce(payment_type, -1) not in (3, 4), false) as in_revenue              -- TV05, TV06, TV07
    from measured
)

select
    -- Khóa
    {{ trip_key() }} as trip_key,
    case when pickup_ts is null or pickup_ts::date not between date '2024-01-01' and date '2026-01-01' then 0
         else year(pickup_ts) * 10000 + month(pickup_ts) * 100 + day(pickup_ts) end as pickup_date_key,
    case when dropoff_ts is null or dropoff_ts::date not between date '2024-01-01' and date '2026-01-01' then 0
         else year(dropoff_ts) * 10000 + month(dropoff_ts) * 100 + day(dropoff_ts) end as dropoff_date_key,
    case when pickup_ts is null then 0 else hour(pickup_ts) * 60 + minute(pickup_ts) + 1 end as pickup_time_key,
    case when dropoff_ts is null then 0 else hour(dropoff_ts) * 60 + minute(dropoff_ts) + 1 end as dropoff_time_key,
    coalesce(pl.location_key, 0) as pickup_location_key,
    coalesce(dl.location_key, 0) as dropoff_location_key,
    coalesce(v.vendor_key, 0) as vendor_key,
    coalesce(r.rate_code_key, 0) as rate_code_key,
    coalesce(p.payment_type_key, 0) as payment_type_key,
    -- trip_profile_key = (passenger_order - 1) * 18 + (distance_order - 1) * 3 + saf_order  (mục 5.8; TV09, TV12)
    ((case when passenger_count = 1 then 1 when passenger_count between 2 and 4 then 2
           when passenger_count between 5 and 6 then 3 else 4 end) - 1) * 18
    + ((case when trip_distance is null or trip_distance <= 0 then 6 when trip_distance < 2 then 1
             when trip_distance < 5 then 2 when trip_distance < 10 then 3 when trip_distance <= 100 then 4
             else 5 end) - 1) * 3
    + (case when store_and_fwd = 'Y' then 1 when store_and_fwd = 'N' then 2 else 3 end) as trip_profile_key,
    -- Thời điểm gốc
    pickup_ts, dropoff_ts,
    -- Truy vết
    source_file_id, source_row_number, lower(lpad(hex(record_hash), 32, '0')) as record_hash, source_batch_id,
    {{ var('rule_version') }}::integer as rule_version,
    timestamp '{{ run_started_at.strftime("%Y-%m-%d %H:%M:%S.%f") }}' as dw_created_at,
    timestamp '{{ run_started_at.strftime("%Y-%m-%d %H:%M:%S.%f") }}' as dw_updated_at,
    -- Vận tải
    trip_distance, passenger_count, trip_duration_seconds, trip_speed_mph,
    -- Tiền
    fare_amount, extra_amount, mta_tax, tip_amount, tolls_amount, improvement_surcharge,
    congestion_surcharge, airport_fee, cbd_congestion_fee, total_amount, known_component_sum, amount_residual,
    case when in_tip then 100.0 * tip_amount / fare_amount end as tip_percentage,                -- TV11 (A15)
    -- Cột đếm 0/1
    1::tinyint as recorded_trip_count,                                                            -- TV04
    in_valid::tinyint as valid_trip_count,                                                        -- TV04, TV09, TV10
    in_revenue::tinyint as revenue_eligible_count,                                                -- TV05, TV06, TV07
    in_passenger::tinyint as passenger_eligible_count,                                            -- TV12
    in_speed::tinyint as speed_eligible_count,                                                    -- TV10
    in_tip::tinyint as tip_eligible_count,                                                        -- TV11
    1::tinyint as pickup_eligible_count,                                                          -- TV04
    coalesce(dropoff_ts > pickup_ts, false)::tinyint as dropoff_eligible_count,                   -- TV10 (A11)
    -- Cờ chất lượng
    is_flex_fare, is_cbd_applicable, is_pickup_mappable, is_dropoff_mappable,
    is_negative_fare, is_negative_total, is_invalid_duration, is_distance_outlier, is_speed_outlier,
    is_passenger_unknown, is_total_inconsistent, is_fee_component_missing, is_suspected_duplicate,
    -- Số quy tắc loại Lỗi đang vi phạm (TV16); is_suspected_duplicate cộng thêm sau khi đối soát TV02
    (coalesce(is_negative_fare, false)::integer + coalesce(is_negative_total, false)::integer
     + coalesce(is_invalid_duration, false)::integer + coalesce(is_distance_outlier, false)::integer
     + coalesce(is_speed_outlier, false)::integer + coalesce(is_passenger_unknown, false)::integer
     + coalesce(is_total_inconsistent, false)::integer + coalesce(is_fee_component_missing, false)::integer
     )::tinyint as quality_issue_count
from flagged f
left join {{ ref('dim_location') }} pl on pl.location_id = f.PULocationID
left join {{ ref('dim_location') }} dl on dl.location_id = f.DOLocationID
left join {{ ref('dim_vendor') }} v on v.vendor_id = f.VendorID
left join {{ ref('dim_rate_code') }} r on r.rate_code_id = f.RatecodeID
left join {{ ref('dim_payment_type') }} p on p.payment_type_id = f.payment_type
order by pickup_ts, source_row_number
