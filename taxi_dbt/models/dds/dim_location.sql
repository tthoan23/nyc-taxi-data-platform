-- Nhận: bảng stage.taxi_zone (265 vùng từ taxi_zone_lookup.csv).
-- Làm:  tạo Dim Location theo SCD Type 1 (tên zone đổi thì ghi đè, khóa giữ nguyên = LocationID) kèm khóa 0 Missing (báo cáo 5.4, TV14, TV15).
-- Trả:  266 dòng trong dds.dim_location.
{{ config(materialized='incremental', unique_key='location_key', schema='dds') }}

select
    LocationID::integer as location_key,   -- khóa = mã nguồn nên chạy lại không đổi
    LocationID::integer as location_id,
    Zone as zone_name,
    Borough as borough_name,
    service_zone,
    case
        when Borough in ('Manhattan', 'Brooklyn', 'Queens', 'Bronx', 'Staten Island') then 'NYC'
        when Borough = 'EWR'     then 'EWR'
        when Borough = 'Unknown' then 'Unknown'
        else 'Outside NYC'
    end as location_group,
    (LocationID::integer in (1, 132, 138))::integer as is_airport,
    (LocationID::integer <= 263)::integer as has_geometry,   -- TV15
    current_timestamp as dw_updated_at
from {{ source('stage', 'taxi_zone') }}

union all
-- Khóa 0: chuyến thiếu mã vùng hoặc mã không tra được (TV13)
select 0, null, 'Missing', 'Missing', 'Missing', 'Missing', 0, 0, current_timestamp
