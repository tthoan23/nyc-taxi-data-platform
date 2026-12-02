-- Kiểm tra chất lượng sau khi chạy pipeline (chỉ đọc). Chạy: python scripts/query.py sql/check_quality.sql
-- Quy tắc: docs/quy-tac-chat-luong.md. Kỳ vọng trên 24 tháng ghi ở cuối mỗi câu.

-- 1. Staging = Fact + TV03 + TV01 (89.892.322 = 89.892.258 + 59 + 5)
select (select count(*) from staging.yellow_trips) as staging,
       (select count(*) from dwh.fact_taxi_trip) as fact,
       (select count(*) from audit.duplicate_log) as tv01_removed;

-- 2. Cột đếm không bao giờ NULL (kỳ vọng 0)
select count(*) as null_count_columns from dwh.fact_taxi_trip
where recorded_trip_count is null or valid_trip_count is null or revenue_eligible_count is null
   or passenger_eligible_count is null or speed_eligible_count is null or tip_eligible_count is null
   or pickup_eligible_count is null or dropoff_eligible_count is null;

-- 3. Số dòng từng tập KPI theo năm đón (mục 4.6)
select year(pickup_ts) as year, count(*) as recorded, sum(valid_trip_count) as valid,
       sum(revenue_eligible_count) as revenue, sum(passenger_eligible_count) as passenger,
       sum(speed_eligible_count) as speed, sum(tip_eligible_count) as tip
from dwh.fact_taxi_trip group by rollup(year(pickup_ts)) order by 1;

-- 4. Số cờ chính (Flex 15.703.126; không nhất quán 15.497.906; TV02 22 dòng)
select count(*) filter (where is_flex_fare) as flex, count(*) filter (where is_total_inconsistent) as total_inconsistent,
       count(*) filter (where is_suspected_duplicate) as tv02_rows,
       count(*) filter (where is_distance_outlier) as distance_outlier
from dwh.fact_taxi_trip;

-- 5. Bảng tổng hợp cộng lại bằng Fact (kỳ vọng mỗi dòng recorded = 89.892.258)
select 'agg_pickup_daily' as model, sum(recorded_trip_count) as recorded from dwh.agg_pickup_daily
union all select 'agg_pickup_hourly', sum(recorded_trip_count) from dwh.agg_pickup_hourly
union all select 'agg_dropoff_hourly', sum(recorded_trip_count) from dwh.agg_dropoff_hourly
union all select 'agg_od_monthly', sum(recorded_trip_count) from dwh.agg_od_monthly
union all select 'agg_profile_monthly', sum(recorded_trip_count) from dwh.agg_profile_monthly
union all select 'agg_quality_monthly', sum(recorded_trip_count) from dwh.agg_quality_monthly;

-- 6. Kết quả nghiệm thu còn lệch (6 dòng, đều do 64 dòng TV03/TV01) và kết quả test
select code, description, expected, actual_staging, actual_fact, explanation
from audit.acceptance_check where status <> 'OK' order by code;
select suite, status, count(*) as n from audit.test_log group by 1, 2 order by 1, 2;
