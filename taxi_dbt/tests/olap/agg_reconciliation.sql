-- Đối soát schema olap với Fact (mục 7.1): tổng cột đếm và tiền của mỗi bảng agg_* phải bằng Fact.
-- Mỗi dòng trả về là một chỉ tiêu lệch; không có dòng nào thì đạt. Chỉ so measure mà bảng đó có.
with f as (
    select sum(recorded_trip_count) as recorded, sum(valid_trip_count) as valid, sum(revenue_eligible_count) as revenue_n,
           sum(total_amount * revenue_eligible_count) as revenue_amount, sum(pickup_eligible_count) as pickup_n,
           sum(dropoff_eligible_count) as dropoff_n, sum(total_amount) as recorded_amount,
           sum(pickup_eligible_count) filter (where is_pickup_mappable) as pickup_mappable,
           sum(dropoff_eligible_count) filter (where is_dropoff_mappable) as dropoff_mappable,
           sum(passenger_eligible_count) as passenger_n, sum(speed_eligible_count) as speed_n, sum(tip_eligible_count) as tip_n,
           sum(amount_residual * revenue_eligible_count) as revenue_residual
    from {{ ref('fact_taxi_trip') }}
),
a as (
    select 'agg_pickup_daily' as model, sum(recorded_trip_count) as recorded, sum(valid_trip_count) as valid, sum(revenue_eligible_count) as revenue_n,
           sum(revenue_amount) as revenue_amount, sum(pickup_eligible_count) as pickup_n, null::bigint as dropoff_n, sum(recorded_amount) as recorded_amount,
           sum(pickup_mappable_count) as pickup_mappable, null::bigint as dropoff_mappable,
           sum(passenger_eligible_count) as passenger_n, sum(speed_eligible_count) as speed_n, sum(tip_eligible_count) as tip_n,
           sum(revenue_residual) as revenue_residual
    from {{ ref('agg_pickup_daily') }}
    union all
    select 'agg_pickup_hourly', sum(recorded_trip_count), null, sum(revenue_eligible_count), sum(revenue_amount), sum(pickup_eligible_count), null,
           sum(recorded_amount), sum(pickup_mappable_count), null, null, null, null, null
    from {{ ref('agg_pickup_hourly') }}
    union all
    select 'agg_dropoff_hourly', sum(recorded_trip_count), null, null, null, null, sum(dropoff_eligible_count), null, null,
           sum(dropoff_mappable_count), null, null, null, null
    from {{ ref('agg_dropoff_hourly') }}
    union all
    select 'agg_od_monthly', sum(recorded_trip_count), sum(valid_trip_count), null, null, null, null, null, null, null, null, null, null, null
    from {{ ref('agg_od_monthly') }}
    union all
    select 'agg_profile_monthly', sum(recorded_trip_count), sum(valid_trip_count), null, null, null, null, null, null, null,
           sum(passenger_eligible_count), sum(speed_eligible_count), sum(tip_eligible_count), null
    from {{ ref('agg_profile_monthly') }}
    union all
    select 'agg_quality_monthly', sum(recorded_trip_count), sum(valid_trip_count), null, null, null, null, null, null, null, null, null, null, null
    from {{ ref('agg_quality_monthly') }}
)
select a.model, 'recorded' as metric, f.recorded as fact_value, a.recorded as agg_value from a, f where a.recorded <> f.recorded
union all select a.model, 'valid', f.valid, a.valid from a, f where a.valid <> f.valid
union all select a.model, 'revenue_eligible', f.revenue_n, a.revenue_n from a, f where a.revenue_n <> f.revenue_n
union all select a.model, 'revenue_amount', f.revenue_amount, a.revenue_amount from a, f where a.revenue_amount <> f.revenue_amount
union all select a.model, 'pickup_eligible', f.pickup_n, a.pickup_n from a, f where a.pickup_n <> f.pickup_n
union all select a.model, 'dropoff_eligible', f.dropoff_n, a.dropoff_n from a, f where a.dropoff_n <> f.dropoff_n
union all select a.model, 'recorded_amount', f.recorded_amount, a.recorded_amount from a, f where a.recorded_amount <> f.recorded_amount
union all select a.model, 'pickup_mappable', f.pickup_mappable, a.pickup_mappable from a, f where a.pickup_mappable <> f.pickup_mappable
union all select a.model, 'dropoff_mappable', f.dropoff_mappable, a.dropoff_mappable from a, f where a.dropoff_mappable <> f.dropoff_mappable
union all select a.model, 'passenger_eligible', f.passenger_n, a.passenger_n from a, f where a.passenger_n <> f.passenger_n
union all select a.model, 'speed_eligible', f.speed_n, a.speed_n from a, f where a.speed_n <> f.speed_n
union all select a.model, 'tip_eligible', f.tip_n, a.tip_n from a, f where a.tip_n <> f.tip_n
union all select a.model, 'revenue_residual', f.revenue_residual, a.revenue_residual from a, f where a.revenue_residual <> f.revenue_residual
