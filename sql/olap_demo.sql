-- 5 phép toán OLAP trên cube (Topic 3), áp vào câu hỏi Taxi. Mỗi khối bắt đầu bằng dòng "-- ## tên", các dòng "-- > ..." là lời giải thích.
-- Chạy và ghi kết quả: python scripts/run_olap_demo.py  (ghi docs/olap-demo-ket-qua.md, tối đa 10 dòng mỗi câu)
-- Nhãn 'ALL' = đã gộp chiều; date_level / geo_level cho biết mức gộp. Doanh thu = revenue_amount (tập Revenue Eligible, mục 4.6).

-- ## 1a. ROLL-UP theo tháng
-- > Cuộn từ chi tiết ngày lên tổng doanh thu và số chuyến theo tháng, gộp hết borough và Vendor.
SELECT year, quarter, month, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Month' AND borough = 'ALL' AND vendor_name = 'ALL'
ORDER BY year, month;

-- ## 1b. ROLL-UP theo quý
SELECT year, quarter, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Quarter' AND borough = 'ALL' AND vendor_name = 'ALL'
ORDER BY year, quarter;

-- ## 1c. ROLL-UP theo năm
SELECT year, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Year' AND borough = 'ALL' AND vendor_name = 'ALL'
ORDER BY year;

-- ## 1d. ROLL-UP theo địa lý (cube_zone)
-- > Cuộn từ zone đón lên borough, nhóm vùng, toàn thành phố, trên toàn bộ thời gian. Top theo doanh thu mỗi mức.
SELECT geo_level, location_group, borough, zone_name, revenue_amount, recorded_trip_count
FROM olap.cube_zone
WHERE date_level = 'All' AND geo_level IN ('Borough', 'Location Group', 'All')
ORDER BY revenue_amount DESC;

-- ## 2. DRILL-DOWN: tháng 5/2025 xuống từng ngày
-- > Đang đứng ở tháng 5/2025 (doanh thu tháng này so với tháng 6 là BQ09), khoan xuống ngày.
SELECT year, month, day, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Day' AND year = 2025 AND month = 5 AND borough = 'ALL' AND vendor_name = 'ALL'
ORDER BY day;

-- ## 3. SLICE: cố định Vendor = Creative Mobile Technologies
-- > Cắt lát một Vendor, giữ nguyên các chiều còn lại (tháng, borough).
SELECT year, month, borough, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Month'
  AND vendor_name = 'Creative Mobile Technologies'   -- cố định chiều Vendor (VendorID 1)
  AND borough <> 'ALL'
ORDER BY year, month, borough;

-- ## 4. DICE: 2025, quý 2, Manhattan và Queens, hai Vendor 1 và 2
-- > Lọc đồng thời trên cả ba chiều: thời gian, borough đón và Vendor.
SELECT year, month, borough, vendor_name, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Month'
  AND year = 2025 AND quarter = 2
  AND borough IN ('Manhattan', 'Queens')
  AND vendor_name IN ('Creative Mobile Technologies', 'Curb Mobility')
ORDER BY month, borough, vendor_name;

-- ## 5a. PIVOT cách 1: lệnh PIVOT của DuckDB
-- > Xoay Vendor thành cột để so sánh doanh thu từng tháng.
PIVOT (
    SELECT year, month, vendor_name, revenue_amount
    FROM olap.cube_revenue
    WHERE date_level = 'Month' AND borough = 'ALL' AND vendor_name <> 'ALL'
)
ON vendor_name
USING SUM(revenue_amount)
GROUP BY year, month
ORDER BY year, month;

-- ## 5b. PIVOT cách 2: CASE WHEN
SELECT year, month,
       SUM(CASE WHEN vendor_name = 'Creative Mobile Technologies' THEN revenue_amount END) AS cmt,
       SUM(CASE WHEN vendor_name = 'Curb Mobility'                THEN revenue_amount END) AS curb,
       SUM(CASE WHEN vendor_name = 'Myle Technologies'            THEN revenue_amount END) AS myle,
       SUM(CASE WHEN vendor_name = 'Helix'                        THEN revenue_amount END) AS helix,
       SUM(CASE WHEN vendor_name = 'Missing'                      THEN revenue_amount END) AS missing
FROM olap.cube_revenue
WHERE date_level = 'Month' AND borough = 'ALL' AND vendor_name <> 'ALL'
GROUP BY year, month
ORDER BY year, month;
