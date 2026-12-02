{{ config(materialized='table', schema='audit', tags=['acceptance']) }}

-- Nghiệm thu đối soát profiling (GĐ4). Chạy một lần trên 24 tháng; pipeline thường bỏ qua tag acceptance.
-- Mỗi dòng: một số liệu trong báo cáo (expected) với số đo trên staging (dữ liệu thô, trước TV01/TV03) và trên Fact.
-- status so Fact với expected (số chỉ đo được ở staging thì so staging). Báo cáo profiling chạy trên dữ liệu thô nên số lệch vì TV01/TV03 sẽ khớp ở cột
-- actual_staging; cột explanation ghi rõ điều đó.
with s as (
    select
        count(*) as n,
        count(*) filter (where not coalesce({{ pickup_in_scope('tpep_pickup_datetime') }}, false)) as out_of_scope,
        count(*) filter (where fare_amount < 0) as fare_neg,
        count(*) filter (where trip_distance <= 0) as dist_le0,
        count(*) filter (where trip_distance <= 0 and total_amount > 0) as dist_le0_total_pos,
        count(*) filter (where trip_distance > 100) as dist_gt100,
        count(*) filter (where date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) > 0
                           and 3600.0 * trip_distance / date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) > 80) as speed_gt80,
        count(*) filter (where tpep_dropoff_datetime < tpep_pickup_datetime) as drop_before_pick,
        count(*) filter (where PULocationID in (264, 265)) as pu_264_265,
        count(*) filter (where DOLocationID in (264, 265)) as do_264_265,
        count(*) filter (where payment_type = 0) as flex,
        count(*) filter (where passenger_count is null and RatecodeID is null and store_and_fwd_flag is null
                           and congestion_surcharge is null and Airport_fee is null) as five_null,
        count(*) filter (where passenger_count is null or passenger_count = 0 or passenger_count > 6) as pax_unknown,
        count(*) filter (where RatecodeID = 99) as rate99,
        count(*) filter (where payment_type = 5) as pay5
    from {{ source('staging', 'yellow_trips') }}
),

f as (
    select
        count(*) as n,
        count(*) filter (where amount_residual <> 0) as res_ne0,
        count(*) filter (where abs(amount_residual) > 0.01) as res_gt001,
        count(*) filter (where abs(amount_residual) = 0.01) as res_eq001,
        count(*) filter (where is_total_inconsistent) as inconsistent,
        count(*) filter (where amount_residual <> 0 and not is_flex_fare) as res_ne0_nonflex,
        count(*) filter (where amount_residual <> 0 and is_flex_fare) as res_ne0_flex,
        count(*) filter (where is_negative_fare) as fare_neg,
        count(*) filter (where trip_distance <= 0) as dist_le0,
        count(*) filter (where trip_distance <= 0 and total_amount > 0) as dist_le0_total_pos,
        count(*) filter (where is_distance_outlier) as dist_gt100,
        count(*) filter (where is_speed_outlier) as speed_gt80,
        count(*) filter (where dropoff_ts < pickup_ts) as drop_before_pick,
        count(*) filter (where is_pickup_mappable = false) as pu_264_265,
        count(*) filter (where is_dropoff_mappable = false) as do_264_265,
        count(*) filter (where is_flex_fare) as flex,
        count(*) filter (where is_passenger_unknown) as pax_unknown,
        count(*) filter (where rate_code_key = (select rate_code_key from {{ ref('dim_rate_code') }} where rate_code_id = 99)) as rate99,
        count(*) filter (where payment_type_key = (select payment_type_key from {{ ref('dim_payment_type') }} where payment_type_id = 5)) as pay5,
        count(*) filter (where is_suspected_duplicate) as tv02_rows,
        count(*) filter (where revenue_eligible_count = 1 and trip_distance <= 0) as rev_dist_le0_rows,
        coalesce(sum(total_amount) filter (where revenue_eligible_count = 1 and trip_distance <= 0), 0) as rev_dist_le0_usd
    from {{ ref('fact_taxi_trip') }}
),

tv02_groups as (
    select count(*) as n from (
        select 1 from {{ ref('fact_taxi_trip') }} where is_suspected_duplicate
        group by vendor_key, pickup_ts, dropoff_ts, pickup_location_key, dropoff_location_key, fare_amount, total_amount
    )
),

tv01 as (select count(*) as n from {{ ref('duplicate_log') }})

select code, report_ref, description, expected::decimal(18,2) as expected,
       actual_staging::decimal(18,2) as actual_staging, actual_fact::decimal(18,2) as actual_fact,
       case when coalesce(actual_fact, actual_staging) = expected then 'OK' else 'WARN' end as status,
       case when coalesce(actual_fact, actual_staging) = expected then ''
            when actual_staging = expected then 'Khớp trên dữ liệu thô; Fact lệch do loại TV01/TV03'
            else 'Chưa giải thích' end as explanation
from (
    select 'N01' as code, '3.1' as report_ref, 'Số dòng staging' as description, 89892322 as expected, (select n from s) as actual_staging, null::bigint as actual_fact
    union all select 'N02', '4.4', 'Số dòng Fact', 89892258, null, (select n from f)
    union all select 'N03', '3.2 (TV03)', 'Giờ đón ngoài 2024-2025 (không vào Fact)', 59, (select out_of_scope from s), null
    union all select 'N04', '4.4 (TV01)', 'Dòng bản trùng toàn bộ bị loại (duplicate_log)', 5, null, (select n from tv01)
    union all select 'N05', '4.4 (TV02)', 'Dòng gắn is_suspected_duplicate', 22, null, (select tv02_rows from f)
    union all select 'N06', '4.4 (TV02)', 'Nhóm trùng 7 cột sau khi loại TV01', 11, null, (select n from tv02_groups)
    union all select 'T01', '4.5 (TV08)', 'amount_residual khác 0', 28849324, null, (select res_ne0 from f)
    union all select 'T02', '4.5 (TV08)', 'amount_residual lệch quá 0,01 USD', 28848620, null, (select res_gt001 from f)
    union all select 'T03', '4.5 (TV08)', 'amount_residual lệch đúng 0,01 USD', 704, null, (select res_eq001 from f)
    union all select 'T04', '4.5 (TV08)', 'is_total_inconsistent = 1', 15497906, null, (select inconsistent from f)
    union all select 'T05', '4.5 (TV08)', 'residual khác 0, không Flex', 15498166, null, (select res_ne0_nonflex from f)
    union all select 'T06', '4.5 (TV08)', 'residual khác 0, Flex', 13351158, null, (select res_ne0_flex from f)
    union all select 'P01', '3.2', 'fare_amount âm', 3579644, (select fare_neg from s), (select fare_neg from f)
    union all select 'P02', '3.2', 'Quãng đường <= 0', 2179263, (select dist_le0 from s), (select dist_le0 from f)
    union all select 'P03', '2.2, 3.2', 'Quãng đường <= 0 và total_amount > 0', 2049664, (select dist_le0_total_pos from s), (select dist_le0_total_pos from f)
    union all select 'P04', '3.2', 'Quãng đường > 100 dặm', 4483, (select dist_gt100 from s), (select dist_gt100 from f)
    union all select 'P05', '3.2', 'Tốc độ > 80 mph', 26945, (select speed_gt80 from s), (select speed_gt80 from f)
    union all select 'P06', '3.2', 'Giờ trả trước giờ đón', 3810, (select drop_before_pick from s), (select drop_before_pick from f)
    union all select 'P07', '3.2', 'Lượt đón ở zone 264/265', 249244, (select pu_264_265 from s), (select pu_264_265 from f)
    union all select 'P08', '3.2', 'Lượt trả ở zone 264/265', 694524, (select do_264_265 from s), (select do_264_265 from f)
    union all select 'P09', '3.2', 'Flex Fare (payment_type = 0)', 15703126, (select flex from s), (select flex from f)
    union all select 'P10', '3.2', '5 cột trống đồng loạt', 15703126, (select five_null from s), null
    union all select 'P11', '3.2', 'Số khách trống, 0 hoặc > 6', 16364972, (select pax_unknown from s), (select pax_unknown from f)
    union all select 'P12', '3.2', 'RatecodeID 99', 1271371, (select rate99 from s), (select rate99 from f)
    union all select 'P13', '3.2', 'Payment Type 5', 7, (select pay5 from s), (select pay5 from f)
    union all select 'R01', '2.2 (TV07)', 'Dòng Revenue Eligible có quãng đường <= 0', 1705185, null, (select rev_dist_le0_rows from f)
    union all select 'R02', '2.2 (TV07)', 'Tổng total_amount của các dòng đó (triệu USD)', 58.58, null, (select round(rev_dist_le0_usd / 1000000, 2) from f)
)
order by code
