-- Nhận: kho dữ liệu 24 tháng trong schema dds (fact_taxi_trip, 7 dimension, dim_location_geometry).
-- Làm:  chạy 14 truy vấn trả lời BQ01-BQ14 theo công thức báo cáo mục 6.5-6.9.
-- Trả:  14 bảng kết quả tương ứng BQ01 đến BQ14.

-- BQ01: Số chuyến và số hành khách theo ngày, tháng, năm (kèm độ phủ số khách TV18) | Tập dòng: Recorded, Valid, Passenger Eligible.
-- ROLLUP cho đủ 4 mức trong một bảng: từng ngày, tổng tháng, tổng năm, tổng 24 tháng (cột muc_thoi_gian cho biết dòng thuộc mức nào).
select
    case when grouping(d.calendar_year) = 1 then 'Tổng'
         when grouping(d.year_month) = 1    then 'Năm'
         when grouping(d.full_date) = 1     then 'Tháng'
         else 'Ngày' end as muc_thoi_gian,
    d.calendar_year,
    d.year_month,
    d.full_date,
    sum(f.recorded_trip_count) as recorded_trips,
    sum(f.valid_trip_count) as valid_trips,
    sum(coalesce(f.passenger_count, 0) * f.passenger_eligible_count) as total_passengers,
    round(100.0 * sum(f.passenger_eligible_count) / nullif(sum(f.valid_trip_count), 0), 4) as passenger_coverage_pct
from dds.fact_taxi_trip f
join dds.dim_date d on f.pickup_date_key = d.date_key
group by rollup (d.calendar_year, d.year_month, d.full_date)
order by d.calendar_year nulls last, d.year_month nulls last, d.full_date nulls last;

-- BQ02: Doanh thu và doanh thu mỗi chuyến theo borough và Vendor (CMT, VTS và nhóm khác) theo năm, tháng, ngày, giờ | Tập dòng: Revenue Eligible.
-- ROLLUP cho đủ các mức thời gian; muốn xem một thời điểm thì lọc full_date và hour_number.
select
    case when grouping(d.calendar_year) = 1 then 'Tổng'
         when grouping(d.year_month) = 1    then 'Năm'
         when grouping(d.full_date) = 1     then 'Tháng'
         when grouping(t.hour_number) = 1   then 'Ngày'
         else 'Giờ' end as muc_thoi_gian,
    d.calendar_year,
    d.year_month,
    d.full_date,
    t.hour_number,
    l.borough_name,
    v.vendor_label,
    v.is_assignment_vendor,
    sum(f.revenue_eligible_count) as revenue_trips,
    round(sum(f.total_amount * f.revenue_eligible_count), 2) as revenue,
    round(sum(f.total_amount * f.revenue_eligible_count) / nullif(sum(f.revenue_eligible_count), 0), 4) as revenue_per_trip
from dds.fact_taxi_trip f
join dds.dim_date d on f.pickup_date_key = d.date_key
join dds.dim_time t on f.pickup_time_key = t.time_key
join dds.dim_location l on f.pickup_location_key = l.location_key
join dds.dim_vendor v on f.vendor_key = v.vendor_key
group by l.borough_name, v.vendor_label, v.is_assignment_vendor,
         rollup (d.calendar_year, d.year_month, d.full_date, t.hour_number)
order by d.calendar_year nulls last, d.year_month nulls last, d.full_date nulls last, t.hour_number nulls last, revenue desc;

-- BQ03: Số chuyến và tỷ trọng hình thức thanh toán ở mỗi borough theo năm | Tập dòng: Recorded (TV06).
with base as (
    select
        d.calendar_year,
        l.borough_name,
        p.payment_type_name,
        sum(f.recorded_trip_count) as trips
    from dds.fact_taxi_trip f
    join dds.dim_date d on f.pickup_date_key = d.date_key
    join dds.dim_location l on f.pickup_location_key = l.location_key
    join dds.dim_payment_type p on f.payment_type_key = p.payment_type_key
    group by 1, 2, 3
)
select
    calendar_year,
    borough_name,
    payment_type_name,
    trips,
    round(100.0 * trips / nullif(sum(trips) over (partition by calendar_year, borough_name), 0), 4) as payment_share_pct
from base
order by calendar_year, borough_name, trips desc;

-- BQ04: Lượt đón và lượt trả tập trung vào khung giờ và thứ nào (tách riêng theo thời điểm đón/trả, mục 2.3) | Tập dòng: Pickup Eligible, Drop-off Eligible.
with pu as (
    select
        'Pickup' as event_type,
        t.time_period,
        d.day_of_week_number,
        d.day_of_week_name,
        sum(f.pickup_eligible_count) as event_count
    from dds.fact_taxi_trip f
    join dds.dim_date d on f.pickup_date_key = d.date_key
    join dds.dim_time t on f.pickup_time_key = t.time_key
    group by 1, 2, 3, 4
),
do_ as (
    select
        'Drop-off' as event_type,
        t.time_period,
        d.day_of_week_number,
        d.day_of_week_name,
        sum(f.dropoff_eligible_count) as event_count
    from dds.fact_taxi_trip f
    join dds.dim_date d on f.dropoff_date_key = d.date_key
    join dds.dim_time t on f.dropoff_time_key = t.time_key
    where f.dropoff_eligible_count = 1
    group by 1, 2, 3, 4
)
select * from pu
union all
select * from do_
order by event_type, event_count desc;

-- BQ05: Số chuyến theo nhóm hành khách (Solo, Small Group, Large Group, Unknown), Rate Code và khoảng cách | Tập dòng: Valid.
select
    tp.passenger_group,
    r.rate_code_name,
    tp.distance_band,
    sum(f.valid_trip_count) as valid_trips
from dds.fact_taxi_trip f
join dds.dim_trip_profile tp on f.trip_profile_key = tp.trip_profile_key
join dds.dim_rate_code r on f.rate_code_key = r.rate_code_key
where f.valid_trip_count = 1
group by 1, 2, 3
order by valid_trips desc;

-- BQ06: Top 10 tuyến (zone đón -> zone trả) phổ biến nhất và tỷ trọng tuyến | Tập dòng: Valid (mục 6.5, 6.7).
with loc as (
    select
        location_key,
        case when count(*) over (partition by zone_name) > 1
             then zone_name || ' (' || location_id || ')'
             else zone_name end as zone_label
    from dds.dim_location
),
routes as (
    select
        f.pickup_location_key,
        f.dropoff_location_key,
        sum(f.valid_trip_count) as valid_trips
    from dds.fact_taxi_trip f
    where f.valid_trip_count = 1
    group by 1, 2
),
tot as (
    select sum(valid_trips) as total_valid_trips from routes
)
select
    row_number() over (order by r.valid_trips desc, r.pickup_location_key, r.dropoff_location_key) as rank_no,
    lp.zone_label as pickup_zone,
    ld.zone_label as dropoff_zone,
    r.valid_trips,
    round(100.0 * r.valid_trips / nullif(t.total_valid_trips, 0), 4) as route_share_pct
from routes r
join loc lp on lp.location_key = r.pickup_location_key
join loc ld on ld.location_key = r.dropoff_location_key
cross join tot t
order by rank_no
limit 10;

-- BQ07: Tổng doanh thu theo borough và top 10 zone đón | Tập dòng: Revenue Eligible.
select
    l.location_group,
    l.borough_name,
    l.zone_name,
    sum(f.revenue_eligible_count) as revenue_trips,
    round(sum(f.total_amount * f.revenue_eligible_count), 2) as revenue,
    round(sum(f.total_amount * f.revenue_eligible_count) / nullif(sum(f.revenue_eligible_count), 0), 4) as revenue_per_trip
from dds.fact_taxi_trip f
join dds.dim_location l on f.pickup_location_key = l.location_key
group by rollup (l.location_group, l.borough_name, l.zone_name)
having l.zone_name is null or l.borough_name is not null
order by l.location_group nulls last, l.borough_name nulls last, revenue desc;

-- BQ08: Tip trung bình (%) và tốc độ trung bình (mph) theo Rate Code | Tập dòng: Tip Eligible, Speed Eligible (mục 6.5, 6.6).
select
    coalesce(r.rate_code_name, 'Tổng') as rate_code_name,
    round(sum(coalesce(f.trip_speed_mph, 0) * f.speed_eligible_count) / nullif(sum(f.speed_eligible_count), 0), 4) as avg_speed_mph,
    round(sum(coalesce(f.tip_percentage, 0) * f.tip_eligible_count) / nullif(sum(f.tip_eligible_count), 0), 4) as avg_tip_pct,
    round(100.0 * sum(coalesce(f.tip_amount, 0) * f.tip_eligible_count) / nullif(sum(coalesce(f.fare_amount, 0) * f.tip_eligible_count), 0), 4) as weighted_tip_pct,
    sum(f.speed_eligible_count) as speed_eligible_trips,
    sum(f.tip_eligible_count) as tip_eligible_trips
from dds.fact_taxi_trip f
join dds.dim_rate_code r on f.rate_code_key = r.rate_code_key
group by rollup (r.rate_code_name)
order by r.rate_code_name nulls last;

-- BQ09: So sánh doanh thu tháng 5 vs tháng 6 từng năm, tách E_volume, E_amount và tỷ trọng residual (mục 6.9, TV08) | Tập dòng: Revenue Eligible.
with m as (
    select
        d.calendar_year as nam,
        d.month_number as thang,
        count(distinct d.date_key) as so_ngay,
        sum(f.revenue_eligible_count) as n,
        sum(f.total_amount * f.revenue_eligible_count) as r,
        sum(coalesce(f.amount_residual, 0) * f.revenue_eligible_count) as res
    from dds.fact_taxi_trip f
    join dds.dim_date d on f.pickup_date_key = d.date_key
    where d.month_number in (5, 6)
    group by 1, 2
)
select
    t5.nam,
    round(t5.r, 2) as rev_t5,
    round(t6.r, 2) as rev_t6,
    round(t5.r - t6.r, 2) as delta_r_t5_vs_t6,
    round(100.0 * (t5.r - t6.r) / nullif(t6.r, 0), 4) as pct_t5_vs_t6,
    round(t5.r / t5.so_ngay, 2) as rev_per_day_t5,
    round(t6.r / t6.so_ngay, 2) as rev_per_day_t6,
    round((t5.n - t6.n) * (t6.r / t6.n), 2) as e_volume,
    round(t5.n * (t5.r / t5.n - t6.r / t6.n), 2) as e_amount,
    round(t5.r / t5.n - t6.r / t6.n, 6) as delta_a,
    round(t5.res / t5.n - t6.res / t6.n, 6) as delta_residual,
    round(100.0 * (t5.res / t5.n - t6.res / t6.n) / nullif(t5.r / t5.n - t6.r / t6.n, 0), 2) as residual_share_of_delta_a_pct
from m t5
join m t6 on t5.nam = t6.nam and t5.thang = 5 and t6.thang = 6
order by t5.nam;

-- BQ10: Phân rã doanh thu 12/2024 so với 11/2024 (doanh thu tăng 3,42% trong khi số chuyến chỉ tăng 0,21%, đúng tình huống đề hỏi): tách E_volume, E_amount và đóng góp từng thành phần + tỷ trọng residual (mục 6.9, TV08) | Tập dòng: Revenue Eligible.
with s as (
    select
        d.year_month,
        sum(f.revenue_eligible_count) as n,
        sum(f.total_amount * f.revenue_eligible_count) as r,
        sum(coalesce(f.fare_amount, 0) * f.revenue_eligible_count) as fare,
        sum(coalesce(f.extra_amount, 0) * f.revenue_eligible_count) as extra,
        sum(coalesce(f.mta_tax, 0) * f.revenue_eligible_count) as mta_tax,
        sum(coalesce(f.tip_amount, 0) * f.revenue_eligible_count) as tip,
        sum(coalesce(f.tolls_amount, 0) * f.revenue_eligible_count) as tolls,
        sum(coalesce(f.improvement_surcharge, 0) * f.revenue_eligible_count) as improvement,
        sum(coalesce(f.congestion_surcharge, 0) * f.revenue_eligible_count) as congestion,
        sum(coalesce(f.airport_fee, 0) * f.revenue_eligible_count) as airport,
        sum(coalesce(f.cbd_congestion_fee, 0) * f.revenue_eligible_count) as cbd,
        sum(coalesce(f.amount_residual, 0) * f.revenue_eligible_count) as residual
    from dds.fact_taxi_trip f
    join dds.dim_date d on f.pickup_date_key = d.date_key
    where d.year_month in ('2024-11', '2024-12')
    group by 1
),
pair as (
    select
        n1.n as n1, n0.n as n0, n1.r as r1, n0.r as r0,
        round((n1.n - n0.n) * (n0.r / n0.n), 2) as e_volume,
        round(n1.n * (n1.r / n1.n - n0.r / n0.n), 2) as e_amount,
        (n1.r / n1.n - n0.r / n0.n) as delta_a,
        (n1.fare / n1.n - n0.fare / n0.n) as d_fare,
        (n1.extra / n1.n - n0.extra / n0.n) as d_extra,
        (n1.mta_tax / n1.n - n0.mta_tax / n0.n) as d_mta_tax,
        (n1.tip / n1.n - n0.tip / n0.n) as d_tip,
        (n1.tolls / n1.n - n0.tolls / n0.n) as d_tolls,
        (n1.improvement / n1.n - n0.improvement / n0.n) as d_improvement,
        (n1.congestion / n1.n - n0.congestion / n0.n) as d_congestion,
        (n1.airport / n1.n - n0.airport / n0.n) as d_airport,
        (n1.cbd / n1.n - n0.cbd / n0.n) as d_cbd,
        (n1.residual / n1.n - n0.residual / n0.n) as d_residual
    from s n1 join s n0 on n1.year_month = '2024-12' and n0.year_month = '2024-11'
)
select
    n1, n0,
    round(r1 - r0, 2) as delta_r,
    e_volume,
    e_amount,
    round(delta_a, 6) as delta_a,
    round(d_fare, 4) as d_fare,
    round(d_extra, 4) as d_extra,
    round(d_tip, 4) as d_tip,
    round(d_congestion, 4) as d_congestion,
    round(d_cbd, 4) as d_cbd,
    round(d_residual, 4) as d_residual,
    round(100.0 * d_residual / nullif(delta_a, 0), 2) as residual_share_of_delta_a_pct
from pair;

-- BQ11: Tăng trưởng MoM và YoY của doanh thu và số chuyến theo tháng (kèm doanh thu/ngày, phí CBD TB TV17, độ phủ TV18) | Tập dòng: Recorded, Valid, Passenger Eligible, Revenue Eligible.
with m as (
    select
        d.calendar_year,
        d.month_number,
        d.year_month,
        count(distinct d.date_key) as so_ngay,
        sum(f.recorded_trip_count) as trips,
        sum(f.valid_trip_count) as valid_trips,
        sum(f.passenger_eligible_count) as pax_trips,
        sum(f.revenue_eligible_count) as rev_trips,
        sum(f.total_amount * f.revenue_eligible_count) as revenue,
        sum(coalesce(f.cbd_congestion_fee, 0) * f.revenue_eligible_count) as cbd_sum
    from dds.fact_taxi_trip f
    join dds.dim_date d on f.pickup_date_key = d.date_key
    group by 1, 2, 3
)
select
    year_month,
    trips,
    round(revenue, 2) as revenue,
    round(revenue / so_ngay, 2) as rev_per_day,
    round(100.0 * (revenue - lag(revenue, 1) over (order by year_month)) / nullif(lag(revenue, 1) over (order by year_month), 0), 4) as mom_rev_pct,
    round(100.0 * (revenue - lag(revenue, 12) over (order by year_month)) / nullif(lag(revenue, 12) over (order by year_month), 0), 4) as yoy_rev_pct,
    round(100.0 * (trips - lag(trips, 1) over (order by year_month)) / nullif(lag(trips, 1) over (order by year_month), 0), 4) as mom_trips_pct,
    round(100.0 * (trips - lag(trips, 12) over (order by year_month)) / nullif(lag(trips, 12) over (order by year_month), 0), 4) as yoy_trips_pct,
    round(cbd_sum / nullif(rev_trips, 0), 4) as avg_cbd_per_rev_trip,
    round(100.0 * rev_trips / nullif(trips, 0), 2) as rev_coverage_pct,
    round(100.0 * pax_trips / nullif(valid_trips, 0), 2) as pax_coverage_pct
from m
order by year_month;

-- BQ12: Phân bố lượt đón và lượt trả trên bản đồ theo zone (tách riêng vùng ngoài bản đồ has_geometry = 0, TV15) | Tập dòng: Pickup / Drop-off Eligible + Spatial Eligible.
with pu as (
    select pickup_location_key as location_key, sum(pickup_eligible_count) as pickups
    from dds.fact_taxi_trip
    group by 1
),
do_ as (
    select dropoff_location_key as location_key, sum(dropoff_eligible_count) as dropoffs
    from dds.fact_taxi_trip
    group by 1
)
select
    l.location_id,
    l.borough_name,
    l.zone_name,
    l.has_geometry,
    g.centroid_lat,
    g.centroid_lon,
    coalesce(pu.pickups, 0) as pickups,
    coalesce(do_.dropoffs, 0) as dropoffs
from dds.dim_location l
left join dds.dim_location_geometry g on g.location_key = l.location_key
left join pu on pu.location_key = l.location_key
left join do_ on do_.location_key = l.location_key
order by pickups desc;

-- BQ13: Doanh thu theo borough theo tháng và xu hướng doanh thu theo giờ đón | Tập dòng: Revenue Eligible.
select
    d.year_month,
    l.borough_name,
    t.hour_number,
    sum(f.revenue_eligible_count) as revenue_trips,
    round(sum(f.total_amount * f.revenue_eligible_count), 2) as revenue
from dds.fact_taxi_trip f
join dds.dim_date d on f.pickup_date_key = d.date_key
join dds.dim_location l on f.pickup_location_key = l.location_key
join dds.dim_time t on f.pickup_time_key = t.time_key
group by 1, 2, 3
order by 1, 2, 3;

-- BQ14: Bao nhiêu bản ghi không đủ điều kiện tính KPI và vì sao (theo năm và loại lỗi, TV04, TV16, TV18) | Tập dòng: Recorded.
-- 5 cột invalid_* là lý do chuyến bị loại khỏi Valid (mục 4.6); các lý do chồng lấp nên không cộng lại. Các cột còn lại đếm theo cờ.
select
    coalesce(d.calendar_year::varchar, 'Tổng') as nam,
    sum(f.recorded_trip_count) as recorded_trips,
    sum(f.valid_trip_count) as valid_trips,
    round(100.0 * (sum(f.recorded_trip_count) - sum(f.valid_trip_count)) / nullif(sum(f.recorded_trip_count), 0), 4) as invalid_rate_pct,
    sum(case when f.fare_amount < 0 or f.total_amount <= 0 then 1 else 0 end) as invalid_money_trips,
    sum(case when f.trip_distance <= 0 then 1 else 0 end) as invalid_zero_distance_trips,
    sum(case when f.trip_duration_seconds <= 0 or f.trip_duration_seconds > 86400 then 1 else 0 end) as invalid_duration_reason_trips,
    sum(case when f.trip_distance > 100 then 1 else 0 end) as invalid_over_100_miles_trips,
    sum(case when f.is_flex_fare = 1 and f.valid_trip_count = 0 then 1 else 0 end) as invalid_flex_trips,
    sum(case when f.quality_issue_count > 0 then 1 else 0 end) as trips_with_issue,
    sum(f.is_flex_fare) as flex_fare_trips,
    round(100.0 * sum(f.is_flex_fare) / nullif(sum(f.recorded_trip_count), 0), 4) as flex_fare_pct,
    sum(f.is_passenger_unknown) as passenger_unknown_trips,
    sum(f.is_fee_component_missing) as fee_missing_trips,
    sum(coalesce(f.is_total_inconsistent, 0)) as total_inconsistent_trips,
    round(100.0 * sum(coalesce(f.is_total_inconsistent, 0)) / nullif(count(f.is_total_inconsistent), 0), 4) as total_inconsistent_pct,
    sum(coalesce(f.is_negative_fare, 0)) as negative_fare_trips,
    sum(coalesce(f.is_negative_total, 0)) as negative_total_trips,
    sum(coalesce(f.is_invalid_duration, 0)) as invalid_duration_trips,
    sum(coalesce(f.is_distance_outlier, 0)) as distance_outlier_trips,
    sum(coalesce(f.is_speed_outlier, 0)) as speed_outlier_trips,
    sum(f.is_suspected_duplicate) as suspected_duplicate_trips
from dds.fact_taxi_trip f
join dds.dim_date d on f.pickup_date_key = d.date_key
group by rollup (d.calendar_year)
order by d.calendar_year nulls last;
