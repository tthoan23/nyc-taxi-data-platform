-- Đối soát bảng tổng hợp với Fact (mục 7.1): tổng cột đếm và doanh thu của mỗi bảng agg_* phải bằng Fact.
-- Mỗi dòng trả về là một chỉ tiêu lệch; không có dòng nào thì đạt.
with f as (
    select sum(recorded_trip_count) as recorded, sum(valid_trip_count) as valid, sum(revenue_eligible_count) as revenue_n,
           sum(total_amount * revenue_eligible_count) as revenue_amount, sum(pickup_eligible_count) as pickup_n,
           sum(dropoff_eligible_count) as dropoff_n, sum(total_amount) as recorded_amount
    from {{ ref('fact_taxi_trip') }}
),
a as (
    select 'agg_pickup_daily' as model, sum(recorded_trip_count) as recorded, sum(valid_trip_count) as valid, sum(revenue_eligible_count) as revenue_n,
           sum(revenue_amount) as revenue_amount, sum(pickup_eligible_count) as pickup_n, sum(dropoff_eligible_count) as dropoff_n, sum(recorded_amount) as recorded_amount
    from {{ ref('agg_pickup_daily') }}
    union all
    select 'agg_pickup_hourly', sum(recorded_trip_count), sum(valid_trip_count), sum(revenue_eligible_count),
           sum(revenue_amount), sum(pickup_eligible_count), sum(dropoff_eligible_count), sum(recorded_amount)
    from {{ ref('agg_pickup_hourly') }}
    union all
    select 'agg_dropoff_hourly', sum(recorded_trip_count), null, null, null, null, sum(dropoff_eligible_count), null
    from {{ ref('agg_dropoff_hourly') }}
    union all
    select 'agg_od_monthly', sum(recorded_trip_count), sum(valid_trip_count), sum(revenue_eligible_count), sum(revenue_amount), null, null, null
    from {{ ref('agg_od_monthly') }}
    union all
    select 'agg_profile_monthly', sum(recorded_trip_count), sum(valid_trip_count), sum(revenue_eligible_count),
           sum(revenue_amount), sum(pickup_eligible_count), sum(dropoff_eligible_count), sum(recorded_amount)
    from {{ ref('agg_profile_monthly') }}
    union all
    select 'agg_quality_monthly', sum(recorded_trip_count), null, null, null, null, null, null
    from {{ ref('agg_quality_monthly') }}
)
select a.model, 'recorded' as metric, f.recorded as fact_value, a.recorded as agg_value from a, f where a.recorded <> f.recorded
union all select a.model, 'valid', f.valid, a.valid from a, f where a.valid <> f.valid
union all select a.model, 'revenue_eligible', f.revenue_n, a.revenue_n from a, f where a.revenue_n <> f.revenue_n
union all select a.model, 'revenue_amount', f.revenue_amount, a.revenue_amount from a, f where a.revenue_amount <> f.revenue_amount
union all select a.model, 'pickup_eligible', f.pickup_n, a.pickup_n from a, f where a.pickup_n <> f.pickup_n
union all select a.model, 'dropoff_eligible', f.dropoff_n, a.dropoff_n from a, f where a.dropoff_n <> f.dropoff_n
union all select a.model, 'recorded_amount', f.recorded_amount, a.recorded_amount from a, f where a.recorded_amount <> f.recorded_amount
