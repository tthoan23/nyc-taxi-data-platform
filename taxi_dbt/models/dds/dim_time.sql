-- Nhận: không có nguồn bảng (tự sinh 1.440 phút trong ngày 0..1439).
-- Làm:  tạo Dim Time với time_key = minute_of_day + 1, khung giờ 5 nhóm và khóa 0 Missing (báo cáo 5.3, Type 0).
-- Trả:  1.441 dòng trong dds.dim_time.
{{ config(materialized='table', schema='dds') }}

with minutes as (
    select unnest(generate_series(0, 1439))::integer as minute_of_day
)
select
    0::integer as time_key,
    null::integer as minute_of_day,
    'Missing' as full_time,
    null::integer as hour_number,
    null::integer as minute_number,
    'Missing' as time_period

union all

select
    minute_of_day + 1 as time_key,
    minute_of_day,
    lpad((minute_of_day // 60)::varchar, 2, '0') || ':' || lpad((minute_of_day % 60)::varchar, 2, '0') as full_time,
    (minute_of_day // 60)::integer as hour_number,
    (minute_of_day % 60)::integer as minute_number,
    case
        when minute_of_day // 60 between 0 and 5   then 'Early Morning'
        when minute_of_day // 60 between 6 and 11  then 'Morning'
        when minute_of_day // 60 between 12 and 16 then 'Afternoon'
        when minute_of_day // 60 between 17 and 20 then 'Evening'
        else 'Night'
    end as time_period
from minutes
