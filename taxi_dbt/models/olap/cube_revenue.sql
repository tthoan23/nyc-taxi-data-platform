{{ config(materialized='table', schema='olap', tags=['olap']) }}

-- Cube minh họa OLAP theo Topic 3 (khác agg_*: CÓ dòng tổng 'ALL', không nối vào mô hình Power BI để tránh cộng trùng).
-- Chiều thời gian phân cấp năm → quý → tháng → ngày (ngày đón) dùng ROLLUP; borough đón và Vendor là các chiều tự do dùng CUBE.
-- Nguồn là agg_pickup_daily (đã cộng sẵn theo ngày × zone × Vendor), tổng của tổng nên bằng Fact. Measure chỉ là tổng (mục 6.5).
-- date_level cho biết mức gộp thời gian; borough / vendor_name = 'ALL' là đã gộp chiều đó; grouping_id là mặt nạ GROUPING của
-- (year, quarter, month, day, borough, vendor_name), bit 1 = chiều đã gộp.
with base as (
    select
        d.calendar_year as year, d.quarter_number as quarter, d.month_number as month, d.day_of_month as day,
        l.borough_name as borough, v.vendor_name,
        a.*
    from {{ ref('agg_pickup_daily') }} a
    join {{ ref('dim_date') }} d on d.date_key = a.date_key
    join {{ ref('dim_location') }} l on l.location_key = a.location_key
    join {{ ref('dim_vendor') }} v on v.vendor_key = a.vendor_key
)
select
    case when grouping(day) = 0 then 'Day'
         when grouping(month) = 0 then 'Month'
         when grouping(quarter) = 0 then 'Quarter'
         when grouping(year) = 0 then 'Year'
         else 'All' end as date_level,
    year, quarter, month, day,
    coalesce(borough, 'ALL') as borough,
    coalesce(vendor_name, 'ALL') as vendor_name,
    {{ sum_pickup_daily_measures() }},
    grouping_id(year, quarter, month, day, borough, vendor_name) as grouping_id
from base
group by rollup (year, quarter, month, day),    -- phân cấp thời gian
         cube (borough, vendor_name)            -- các chiều tự do
