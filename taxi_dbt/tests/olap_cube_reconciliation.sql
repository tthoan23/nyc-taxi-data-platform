-- Đối soát dòng tổng toàn bộ của olap.cube_taxi_trip phải khớp 100% với dds.fact_taxi_trip.
-- Test đạt khi trả về 0 dòng lệch.
with c as (
    select
        recorded_trip_count,
        valid_trip_count,
        revenue_eligible_count,
        passenger_sum,
        revenue_amount
    from {{ ref('cube_taxi_trip') }}
    where time_level = 'All'
      and borough_name = 'ALL'
      and vendor_label = 'ALL'
      and payment_type_name = 'ALL'
      and rate_code_name = 'ALL'
),
f as (
    select
        sum(recorded_trip_count) as recorded_trip_count,
        sum(valid_trip_count) as valid_trip_count,
        sum(revenue_eligible_count) as revenue_eligible_count,
        sum(coalesce(passenger_count, 0) * passenger_eligible_count) as passenger_sum,
        round(sum(total_amount * revenue_eligible_count), 2) as revenue_amount
    from {{ ref('fact_taxi_trip') }}
)
select *
from c, f
where c.recorded_trip_count != f.recorded_trip_count
   or c.valid_trip_count != f.valid_trip_count
   or c.revenue_eligible_count != f.revenue_eligible_count
   or c.passenger_sum != f.passenger_sum
   or abs(c.revenue_amount - f.revenue_amount) > 0.01
