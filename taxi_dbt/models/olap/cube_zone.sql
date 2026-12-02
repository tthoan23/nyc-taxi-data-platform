{{ config(materialized='table', schema='olap', tags=['olap']) }}

-- Cube minh họa OLAP theo Topic 3, có dòng tổng 'ALL'. Hai phân cấp độc lập, nhân chéo bằng ROLLUP × ROLLUP:
-- địa lý (nhóm vùng → borough → zone, theo zone ĐÓN) và thời gian (năm → quý → tháng).
-- Tên zone bị trùng (TV15: một số LocationID dùng chung tên) được thêm mã vào ngoặc để không gộp nhầm các zone khác nhau.
-- geo_level và date_level cho biết mức gộp; grouping_id là mặt nạ GROUPING của
-- (location_group, borough, zone_name, year, quarter, month), bit 1 = chiều đã gộp.
with zones as (
    select
        location_key, location_group, borough_name as borough,
        case when count(*) over (partition by zone_name) > 1
             then zone_name || ' (' || location_id::varchar || ')' else zone_name end as zone_name
    from {{ ref('dim_location') }}
),
base as (
    select
        d.calendar_year as year, d.quarter_number as quarter, d.month_number as month,
        z.location_group, z.borough, z.zone_name,
        a.*
    from {{ ref('agg_pickup_daily') }} a
    join {{ ref('dim_date') }} d on d.date_key = a.date_key
    join zones z on z.location_key = a.location_key
)
select
    case when grouping(zone_name) = 0 then 'Zone'
         when grouping(borough) = 0 then 'Borough'
         when grouping(location_group) = 0 then 'Location Group'
         else 'All' end as geo_level,
    case when grouping(month) = 0 then 'Month'
         when grouping(quarter) = 0 then 'Quarter'
         when grouping(year) = 0 then 'Year'
         else 'All' end as date_level,
    coalesce(location_group, 'ALL') as location_group,
    coalesce(borough, 'ALL') as borough,
    coalesce(zone_name, 'ALL') as zone_name,
    year, quarter, month,
    {{ sum_pickup_daily_measures() }},
    grouping_id(location_group, borough, zone_name, year, quarter, month) as grouping_id
from base
group by rollup (location_group, borough, zone_name),   -- phân cấp địa lý
         rollup (year, quarter, month)                  -- phân cấp thời gian
