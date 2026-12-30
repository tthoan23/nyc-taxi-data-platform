-- Nhận: không có nguồn bảng (tích Đề-các 4 x 6 x 3 tổ hợp cố định).
-- Làm:  tạo junk dimension Dim Trip Profile với khóa cố định theo công thức (không dùng ROW_NUMBER) và khóa 0 Missing (báo cáo 5.7, 5.8, Type 0).
-- Trả:  73 dòng trong dds.dim_trip_profile.
{{ config(materialized='table', schema='dds') }}

with pax(p_idx, passenger_group) as (
    values (0, 'Solo'), (1, 'Small Group'), (2, 'Large Group'), (3, 'Unknown')
),
dist(d_idx, distance_band) as (
    values (0, 'Short'), (1, 'Medium'), (2, 'Long'), (3, 'Very Long'), (4, 'Outlier'), (5, 'Invalid')
),
saf(s_idx, store_and_fwd_flag) as (
    values (0, 'N'), (1, 'Y'), (2, 'Unknown')
)
select
    0::integer as trip_profile_key,
    'Missing' as passenger_group,
    'Missing' as distance_band,
    'Missing' as store_and_fwd_flag

union all

select
    (p.p_idx * 18 + d.d_idx * 3 + s.s_idx + 1)::integer as trip_profile_key,
    p.passenger_group,
    d.distance_band,
    s.store_and_fwd_flag
from pax p
cross join dist d
cross join saf s
