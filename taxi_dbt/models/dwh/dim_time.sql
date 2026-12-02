-- Dim Time (mục 5.3): một dòng mỗi phút trong ngày. time_key = phút trong ngày + 1; khóa 0 là Missing.
-- 5 khung giờ; time_period_order dùng làm cột sắp xếp. Type 0.
with minutes as (
    select unnest(generate_series(0, 1439))::integer as minute_of_day
)
select
    0::integer as time_key,
    null::integer as minute_of_day,
    null::time as full_time,
    null::integer as hour_number,
    null::integer as minute_number,
    'Missing' as time_period,
    0::integer as time_period_order
union all
select
    minute_of_day + 1,
    minute_of_day,
    make_time(minute_of_day // 60, minute_of_day % 60, 0),
    minute_of_day // 60,
    minute_of_day % 60,
    case
        when minute_of_day < 360 then 'Early Morning'    -- 00:00-05:59
        when minute_of_day < 720 then 'Morning'          -- 06:00-11:59
        when minute_of_day < 1020 then 'Afternoon'       -- 12:00-16:59
        when minute_of_day < 1260 then 'Evening'         -- 17:00-20:59
        else 'Night'                                     -- 21:00-23:59
    end,
    case
        when minute_of_day < 360 then 1
        when minute_of_day < 720 then 2
        when minute_of_day < 1020 then 3
        when minute_of_day < 1260 then 4
        else 5
    end
from minutes
