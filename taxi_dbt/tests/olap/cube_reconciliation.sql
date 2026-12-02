-- Đối soát cube với Fact. Mỗi tập nhóm (grouping set) của ROLLUP/CUBE chia toàn bộ dữ liệu thành các nhóm rời nhau,
-- nên với mỗi grouping_id tổng recorded_trip_count và revenue_amount phải bằng Fact. Dòng trả về là tập nhóm lệch.
with f as (
    select sum(recorded_trip_count) as recorded, sum(total_amount * revenue_eligible_count) as revenue_amount
    from {{ ref('fact_taxi_trip') }}
)
select 'cube_revenue' as model, grouping_id, sum(recorded_trip_count) as recorded, sum(revenue_amount) as revenue_amount
from {{ ref('cube_revenue') }} group by grouping_id
having sum(recorded_trip_count) <> (select recorded from f) or sum(revenue_amount) <> (select revenue_amount from f)
union all
select 'cube_zone', grouping_id, sum(recorded_trip_count), sum(revenue_amount)
from {{ ref('cube_zone') }} group by grouping_id
having sum(recorded_trip_count) <> (select recorded from f) or sum(revenue_amount) <> (select revenue_amount from f)
