-- Số đối chiếu cho dashboard Power BI. Chạy trên chính các file parquet Power BI đọc (view trùng tên file).
-- Mỗi khối: "-- ## tiêu đề", "-- > lời giải thích". Sinh docs/powerbi/so-doi-chieu.md bằng scripts/run_powerbi_reference.py.
-- Tên cột kết quả trùng tên measure DAX tương ứng (xem docs/powerbi/measures.md).

-- ## 1. Doanh thu và số chuyến theo năm đón (2024, 2025)
-- > Card hoặc bảng trang 1 với slicer năm lần lượt 2024, 2025 và bỏ chọn. Đọc từ agg_pickup_daily.
SELECT coalesce(d.calendar_year::varchar, 'Tổng') AS "Năm",
       sum(a.recorded_trip_count) AS "Số chuyến",
       sum(a.valid_trip_count) AS "Số chuyến hợp lệ",
       sum(a.passenger_sum) AS "Số hành khách",
       sum(a.revenue_amount) AS "Doanh thu",
       round(sum(a.revenue_amount) / sum(a.revenue_eligible_count), 4) AS "Doanh thu mỗi chuyến",
       sum(a.recorded_amount) AS "Tổng tiền ghi nhận",
       sum(a.negative_amount) AS "Tiền âm",
       round(100.0 * sum(a.revenue_eligible_count) / sum(a.recorded_trip_count), 4) AS "Độ phủ doanh thu (%)",
       round(100.0 * sum(a.passenger_eligible_count) / sum(a.valid_trip_count), 4) AS "Độ phủ số khách (%)",
       round(100.0 * (sum(a.recorded_trip_count) - sum(a.valid_trip_count)) / sum(a.recorded_trip_count), 4) AS "Tỷ lệ không hợp lệ (%)"
FROM agg_pickup_daily a JOIN dim_date d USING (date_key)
GROUP BY ROLLUP (d.calendar_year)
ORDER BY d.calendar_year NULLS LAST;

-- ## 2. Lượt đón và lượt trả theo năm
-- > [Lượt đón] đọc agg_pickup_daily (theo ngày ĐÓN). [Lượt trả] đọc agg_dropoff_hourly (theo ngày TRẢ), nên có thêm năm 2026 (771 lượt trả lúc 00:00–00:59 ngày 2026-01-01) và dòng Missing (3 lượt).
SELECT 'Lượt đón' AS "Measure", coalesce(d.calendar_year::varchar, 'Missing/Blank') AS "Năm", sum(a.pickup_eligible_count) AS "Giá trị"
FROM agg_pickup_daily a JOIN dim_date d USING (date_key) GROUP BY d.calendar_year
UNION ALL
SELECT 'Lượt trả', coalesce(d.calendar_year::varchar, 'Missing/Blank'), sum(a.dropoff_eligible_count)
FROM agg_dropoff_hourly a JOIN dim_date d USING (date_key) GROUP BY d.calendar_year
ORDER BY 1, 2;

-- ## 3. Doanh thu tháng 5 và tháng 6 mỗi năm (BQ09)
-- > Trang 8, bảng bên trái với slicer năm. T5 so với T6 = (T5 − T6) ÷ T6; dương nghĩa là tháng 5 cao hơn. Mỗi ngày = doanh thu ÷ số ngày có chuyến (31 và 30).
WITH t AS (
    SELECT d.calendar_year AS nam, d.month_number AS thang, sum(a.revenue_amount) AS doanh_thu, count(DISTINCT a.date_key) AS so_ngay
    FROM agg_pickup_daily a JOIN dim_date d USING (date_key)
    WHERE d.month_number IN (5, 6) GROUP BY 1, 2)
SELECT t5.nam AS "Năm",
       t5.doanh_thu AS "Doanh thu tháng 5", t6.doanh_thu AS "Doanh thu tháng 6",
       t5.doanh_thu - t6.doanh_thu AS "Chênh lệch doanh thu T5 so với T6",
       round(100.0 * (t5.doanh_thu - t6.doanh_thu) / t6.doanh_thu, 4) AS "% chênh lệch doanh thu T5 so với T6",
       round(t5.doanh_thu / t5.so_ngay, 2) AS "Doanh thu mỗi ngày tháng 5",
       round(t6.doanh_thu / t6.so_ngay, 2) AS "Doanh thu mỗi ngày tháng 6",
       t5.so_ngay AS "Số ngày T5", t6.so_ngay AS "Số ngày T6"
FROM t t5 JOIN t t6 ON t5.nam = t6.nam AND t5.thang = 5 AND t6.thang = 6
ORDER BY 1;

-- ## 4. Top 5 tuyến năm 2025 (BQ06)
-- > Trang 6, bảng Top N với slicer năm 2025. Xếp theo [Số chuyến hợp lệ (tuyến)]; hòa thì theo mã zone đón rồi zone trả. Tỷ trọng = chuyến của tuyến ÷ tổng chuyến hợp lệ năm 2025 (mọi tuyến).
WITH loc AS (
    SELECT location_key, location_id,
           CASE WHEN count(*) OVER (PARTITION BY zone_name) > 1 THEN zone_name || ' (' || location_id || ')' ELSE zone_name END AS zone_label
    FROM dim_location),
r AS (
    SELECT o.pickup_location_key AS p, o.dropoff_location_key AS q, sum(o.valid_trip_count) AS valid_trip_count
    FROM agg_od_monthly o JOIN dim_date d USING (date_key) WHERE d.calendar_year = 2025 GROUP BY 1, 2),
tot AS (SELECT sum(valid_trip_count) AS total FROM r)
SELECT row_number() OVER (ORDER BY r.valid_trip_count DESC, r.p, r.q) AS "Hạng",
       lp.zone_label AS "zone_label (đón)", lq.zone_label AS "zone_label (trả)",
       r.valid_trip_count AS "Số chuyến hợp lệ (tuyến)",
       round(100.0 * r.valid_trip_count / tot.total, 4) AS "Tỷ trọng tuyến (%)"
FROM r JOIN loc lp ON lp.location_key = r.p JOIN loc lq ON lq.location_key = r.q, tot
ORDER BY 1 LIMIT 5;

-- ## 5. Tốc độ TB và Tip % theo Rate Code (BQ08)
-- > Trang 5, biểu đồ theo rate_code_name. Tốc độ TB = tổng speed_sum ÷ tổng speed_eligible_count. Tip % TB = tổng tip_pct_sum ÷ tổng tip_eligible_count (điểm phần trăm). Tip % (tổng/tổng) = 100 × tổng tip ÷ tổng cước. Dòng Tổng = mọi mã.
SELECT coalesce(r.rate_code_name, 'Tổng') AS "rate_code_name",
       round(sum(a.speed_sum) / sum(a.speed_eligible_count), 4) AS "Tốc độ TB",
       round(sum(a.tip_pct_sum) / sum(a.tip_eligible_count), 4) AS "Tip % TB",
       round(100.0 * sum(a.tip_amount_sum) / sum(a.fare_sum_tip), 4) AS "Tip % (tổng/tổng)",
       sum(a.speed_eligible_count) AS "Chuyến đủ điều kiện tốc độ",
       sum(a.tip_eligible_count) AS "Chuyến đủ điều kiện tip"
FROM agg_pickup_daily a JOIN dim_rate_code r USING (rate_code_key)
GROUP BY ROLLUP (r.rate_code_name)
ORDER BY r.rate_code_name NULLS LAST;

-- ## 6. Lượt đón Manhattan năm 2025
-- > Trang 7 hoặc trang 1 với slicer năm 2025 và borough Manhattan (dim_location[borough_name]). Đọc agg_pickup_daily (theo ngày đón).
SELECT l.borough_name AS "borough_name", d.calendar_year AS "Năm",
       sum(a.pickup_eligible_count) AS "Lượt đón",
       sum(a.pickup_mappable_count) AS "Lượt đón trên bản đồ",
       sum(a.recorded_trip_count) AS "Số chuyến",
       sum(a.revenue_amount) AS "Doanh thu"
FROM agg_pickup_daily a JOIN dim_date d USING (date_key) JOIN dim_location l USING (location_key)
WHERE d.calendar_year = 2025 AND l.borough_name = 'Manhattan'
GROUP BY 1, 2;

-- ## 7. MoM và YoY doanh thu tháng 06/2025
-- > Trang 1, bảng BQ11 dòng 2025-06. MoM = (R 06/2025 − R 05/2025) ÷ R 05/2025; YoY = so với 06/2024.
WITH m AS (
    SELECT d.year_month, sum(a.revenue_amount) AS doanh_thu, sum(a.recorded_trip_count) AS so_chuyen
    FROM agg_pickup_daily a JOIN dim_date d USING (date_key) GROUP BY 1)
SELECT m.year_month AS "year_month",
       m.doanh_thu AS "Doanh thu", p.doanh_thu AS "Doanh thu tháng trước", y.doanh_thu AS "Doanh thu cùng kỳ năm trước",
       round(100.0 * (m.doanh_thu - p.doanh_thu) / p.doanh_thu, 4) AS "MoM % Doanh thu",
       round(100.0 * (m.doanh_thu - y.doanh_thu) / y.doanh_thu, 4) AS "YoY % Doanh thu",
       m.so_chuyen AS "Số chuyến", p.so_chuyen AS "Số chuyến tháng trước", y.so_chuyen AS "Số chuyến cùng kỳ năm trước",
       round(100.0 * (m.so_chuyen - p.so_chuyen) / p.so_chuyen, 4) AS "MoM % Số chuyến",
       round(100.0 * (m.so_chuyen - y.so_chuyen) / y.so_chuyen, 4) AS "YoY % Số chuyến"
FROM m JOIN m p ON p.year_month = '2025-05' JOIN m y ON y.year_month = '2024-06'
WHERE m.year_month = '2025-06';

-- ## 8. Phân rã doanh thu tháng 06/2025 so với 05/2025 (BQ10)
-- > Trang 8, phần phân rã, slicer tháng 2025-06. E_volume = (N1 − N0) × A0; E_amount = N1 × (A1 − A0); N là số chuyến Revenue Eligible, A là doanh thu mỗi chuyến. Hai số hạng cộng ra ΔR.
WITH m AS (
    SELECT d.year_month, sum(a.revenue_amount) AS r, sum(a.revenue_eligible_count) AS n
    FROM agg_pickup_daily a JOIN dim_date d USING (date_key) WHERE d.year_month IN ('2025-05', '2025-06') GROUP BY 1)
SELECT n1.n AS "N1 (tháng 06)", n0.n AS "N0 (tháng 05)",
       round(n1.r / n1.n, 6) AS "A1", round(n0.r / n0.n, 6) AS "A0",
       n1.r - n0.r AS "ΔR so với tháng trước",
       round((n1.n - n0.n) * (n0.r / n0.n), 2) AS "E_volume",
       round(n1.n * (n1.r / n1.n - n0.r / n0.n), 2) AS "E_amount",
       round(n1.r - n0.r - ((n1.n - n0.n) * (n0.r / n0.n) + n1.n * (n1.r / n1.n - n0.r / n0.n)), 4) AS "Kiểm tra ΔR − (E_volume + E_amount)"
FROM m n1 JOIN m n0 ON n1.year_month = '2025-06' AND n0.year_month = '2025-05';

-- ## 9. Δ tiền mỗi chuyến theo thành phần, 06/2025 so với 05/2025 (BQ10, waterfall)
-- > Δ tiền mỗi chuyến theo thành phần = khoản trung bình mỗi chuyến tháng này − tháng trước. Khoản trống tính 0 (TV17). Cộng 10 dòng ra ΔA; Tỷ trọng residual = Δ residual ÷ ΔA.
WITH s AS (
    SELECT d.year_month, sum(a.revenue_eligible_count) AS n,
           sum(a.revenue_fare_amount) AS fare, sum(a.revenue_extra_amount) AS extra, sum(a.revenue_mta_tax) AS mta_tax,
           sum(a.revenue_tip_amount) AS tip, sum(a.revenue_tolls_amount) AS tolls, sum(a.revenue_improvement_surcharge) AS improvement,
           sum(a.revenue_congestion_surcharge) AS congestion, sum(a.revenue_airport_fee) AS airport,
           coalesce(sum(a.revenue_cbd_congestion_fee), 0) AS cbd, sum(a.revenue_residual) AS residual, sum(a.revenue_amount) AS revenue
    FROM agg_pickup_daily a JOIN dim_date d USING (date_key) WHERE d.year_month IN ('2025-05', '2025-06') GROUP BY 1),
c AS (
    SELECT 1 AS ord, 'fare' AS thanh_phan, n1.fare / n1.n - n0.fare / n0.n AS delta FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05'
    UNION ALL SELECT 2, 'extra', n1.extra / n1.n - n0.extra / n0.n FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05'
    UNION ALL SELECT 3, 'mta_tax', n1.mta_tax / n1.n - n0.mta_tax / n0.n FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05'
    UNION ALL SELECT 4, 'tip', n1.tip / n1.n - n0.tip / n0.n FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05'
    UNION ALL SELECT 5, 'tolls', n1.tolls / n1.n - n0.tolls / n0.n FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05'
    UNION ALL SELECT 6, 'improvement', n1.improvement / n1.n - n0.improvement / n0.n FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05'
    UNION ALL SELECT 7, 'congestion', n1.congestion / n1.n - n0.congestion / n0.n FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05'
    UNION ALL SELECT 8, 'airport', n1.airport / n1.n - n0.airport / n0.n FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05'
    UNION ALL SELECT 9, 'cbd', n1.cbd / n1.n - n0.cbd / n0.n FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05'
    UNION ALL SELECT 10, 'residual', n1.residual / n1.n - n0.residual / n0.n FROM s n1, s n0 WHERE n1.year_month = '2025-06' AND n0.year_month = '2025-05')
SELECT "Thành phần", "Δ tiền mỗi chuyến theo thành phần", "Tỷ trọng trong ΔA (%)"
FROM (
    SELECT ord, thanh_phan AS "Thành phần", round(delta, 6) AS "Δ tiền mỗi chuyến theo thành phần",
           round(100.0 * delta / (SELECT sum(delta) FROM c), 2) AS "Tỷ trọng trong ΔA (%)"
    FROM c
    UNION ALL
    SELECT 11, 'TỔNG (ΔA)', round(sum(delta), 6), 100.0 FROM c
)
ORDER BY ord;

-- ## 10. Chất lượng dữ liệu 2025 theo cờ (BQ14)
-- > Trang 9 với slicer năm 2025. Tỷ lệ = số dòng ÷ số chuyến ghi nhận (riêng hai cờ ngoài bản đồ và tổng tiền lệch: ÷ số dòng xét được).
SELECT sum(recorded_trip_count) AS "Số chuyến (chất lượng)",
       sum(valid_trip_count) AS "Số chuyến hợp lệ (chất lượng)",
       sum(flex_fare_count) AS "Số dòng: Flex Fare",
       round(100.0 * sum(flex_fare_count) / sum(recorded_trip_count), 4) AS "Tỷ lệ: Flex Fare (%)",
       sum(total_inconsistent_count) AS "Số dòng: Tổng tiền lệch thành phần",
       round(100.0 * sum(total_inconsistent_count) / sum(total_inconsistent_evaluated_count), 4) AS "Tỷ lệ: Tổng tiền lệch thành phần (%)",
       sum(passenger_unknown_count) AS "Số dòng: Số khách không rõ",
       sum(trips_with_issue_count) AS "Số chuyến có vấn đề",
       round(100.0 * (sum(recorded_trip_count) - sum(valid_trip_count)) / sum(recorded_trip_count), 4) AS "Tỷ lệ không hợp lệ (chất lượng) (%)"
FROM agg_quality_monthly a JOIN dim_date d USING (date_key) WHERE d.calendar_year = 2025;

-- ## 11. Cube: dòng tổng và ô mẫu
-- > Trang 10. Ô (Month, ALL, ALL) tháng 2025-05 phải bằng doanh thu tháng 5/2025 ở khối 3; ô tổng (All, ALL, ALL) bằng toàn bộ.
SELECT date_level, year, quarter, month, day, borough, vendor_name, recorded_trip_count AS "Cube: Số chuyến", revenue_amount AS "Cube: Doanh thu"
FROM cube_revenue
WHERE (date_level = 'All' AND borough = 'ALL' AND vendor_name = 'ALL')
   OR (date_level = 'Month' AND year = 2025 AND month = 5 AND borough = 'ALL' AND vendor_name = 'ALL')
   OR (date_level = 'Month' AND year = 2025 AND month = 5 AND borough = 'Manhattan' AND vendor_name = 'Curb Mobility')
ORDER BY date_level, borough, vendor_name;
