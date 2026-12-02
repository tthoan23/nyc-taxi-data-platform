{{ config(materialized='table', schema='olap', tags=['olap']) }}

-- Danh mục schema olap sau mỗi lần dựng: tên bảng, nhóm, số dòng. Nhỏ (8 dòng), nên khối DBT cuối này là khối duy nhất
-- có khối Python phía sau (Mage nạp toàn bộ kết quả của khối DBT cho khối Python liền sau, không nên là bảng triệu dòng).
select 'agg_pickup_daily' as table_name, 'agg' as kind, count(*) as row_count, current_timestamp as built_at from {{ ref('agg_pickup_daily') }}
union all select 'agg_pickup_hourly', 'agg', count(*), current_timestamp from {{ ref('agg_pickup_hourly') }}
union all select 'agg_dropoff_hourly', 'agg', count(*), current_timestamp from {{ ref('agg_dropoff_hourly') }}
union all select 'agg_od_monthly', 'agg', count(*), current_timestamp from {{ ref('agg_od_monthly') }}
union all select 'agg_profile_monthly', 'agg', count(*), current_timestamp from {{ ref('agg_profile_monthly') }}
union all select 'agg_quality_monthly', 'agg', count(*), current_timestamp from {{ ref('agg_quality_monthly') }}
union all select 'cube_revenue', 'cube', count(*), current_timestamp from {{ ref('cube_revenue') }}
union all select 'cube_zone', 'cube', count(*), current_timestamp from {{ ref('cube_zone') }}
