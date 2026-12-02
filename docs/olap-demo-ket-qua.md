# Kết quả các phép OLAP trên cube (Topic 3)

Chạy ngày 02/12/2026 trên `taxi_24m.duckdb` (24 tháng, 89.892.258 chuyến). Câu lệnh nằm ở `sql/olap_demo.sql`; kết quả sinh bằng `python scripts/run_olap_demo.py`. Mỗi câu hiển thị tối đa 10 dòng. Doanh thu là `revenue_amount` (tập Revenue Eligible, USD); nhãn `ALL` là chiều đã được gộp.

Hai cube dùng cho các phép này:

| Cube | Cách tạo | Dòng |
|---|---|---:|
| `olap.cube_revenue` | `ROLLUP(year, quarter, month, day) × CUBE(borough, vendor_name)` | 24,319 |
| `olap.cube_zone` | `ROLLUP(location_group, borough, zone_name) × ROLLUP(year, quarter, month)` | 9,561 |

## 1a. ROLL-UP theo tháng

Cuộn từ chi tiết ngày lên tổng doanh thu và số chuyến theo tháng, gộp hết borough và Vendor.

```sql
SELECT year, quarter, month, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Month' AND borough = 'ALL' AND vendor_name = 'ALL'
ORDER BY year, month;
```

| year | quarter | month | revenue_amount | recorded_trip_count |
|---|---|---|---|---|
| 2024 | 1 | 1 | 79,408,385.10 | 2,964,617 |
| 2024 | 1 | 2 | 80,043,701.51 | 3,007,532 |
| 2024 | 1 | 3 | 97,120,767.57 | 3,582,611 |
| 2024 | 2 | 4 | 96,597,619.02 | 3,514,295 |
| 2024 | 2 | 5 | 105,265,089.59 | 3,723,843 |
| 2024 | 2 | 6 | 98,824,214.73 | 3,539,170 |
| 2024 | 3 | 7 | 86,434,016.98 | 3,076,875 |
| 2024 | 3 | 8 | 84,278,622.60 | 2,979,192 |
| 2024 | 3 | 9 | 103,715,120.70 | 3,633,025 |
| 2024 | 4 | 10 | 109,043,473.82 | 3,833,778 |

24 dòng kết quả, hiển thị 10 dòng đầu.

## 1b. ROLL-UP theo quý

```sql
SELECT year, quarter, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Quarter' AND borough = 'ALL' AND vendor_name = 'ALL'
ORDER BY year, quarter;
```

| year | quarter | revenue_amount | recorded_trip_count |
|---|---|---|---|
| 2024 | 1 | 256,572,854.18 | 9,554,760 |
| 2024 | 2 | 300,686,923.34 | 10,777,308 |
| 2024 | 3 | 274,427,760.28 | 9,689,092 |
| 2024 | 4 | 313,758,898.25 | 11,148,521 |
| 2025 | 1 | 285,451,760.61 | 11,198,010 |
| 2025 | 2 | 345,360,986.04 | 12,885,361 |
| 2025 | 3 | 314,773,529.27 | 11,724,069 |
| 2025 | 4 | 358,305,066.17 | 12,915,137 |

8 dòng kết quả.

## 1c. ROLL-UP theo năm

```sql
SELECT year, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Year' AND borough = 'ALL' AND vendor_name = 'ALL'
ORDER BY year;
```

| year | revenue_amount | recorded_trip_count |
|---|---|---|
| 2024 | 1,145,446,436.05 | 41,169,681 |
| 2025 | 1,303,891,342.09 | 48,722,577 |

2 dòng kết quả.

## 1d. ROLL-UP theo địa lý (cube_zone)

Cuộn từ zone đón lên borough, nhóm vùng, toàn thành phố, trên toàn bộ thời gian. Top theo doanh thu mỗi mức.

```sql
SELECT geo_level, location_group, borough, zone_name, revenue_amount, recorded_trip_count
FROM olap.cube_zone
WHERE date_level = 'All' AND geo_level IN ('Borough', 'Location Group', 'All')
ORDER BY revenue_amount DESC;
```

| geo_level | location_group | borough | zone_name | revenue_amount | recorded_trip_count |
|---|---|---|---|---|---|
| All | ALL | ALL | ALL | 2,449,337,778.14 | 89,892,258 |
| Location Group | NYC | ALL | ALL | 2,437,696,758.87 | 89,631,018 |
| Borough | NYC | Manhattan | ALL | 1,809,925,075.02 | 78,222,230 |
| Borough | NYC | Queens | ALL | 545,818,196.12 | 8,530,445 |
| Borough | NYC | Brooklyn | ALL | 65,965,988.17 | 2,367,322 |
| Borough | NYC | Bronx | ALL | 15,724,348.95 | 504,459 |
| Borough | Unknown | Unknown | ALL | 6,121,779.66 | 203,073 |
| Location Group | Unknown | ALL | ALL | 6,121,779.66 | 203,073 |
| Borough | Outside NYC | N/A | ALL | 4,362,953.94 | 46,171 |
| Location Group | Outside NYC | ALL | ALL | 4,362,953.94 | 46,171 |

13 dòng kết quả, hiển thị 10 dòng đầu.

## 2. DRILL-DOWN: tháng 5/2025 xuống từng ngày

Đang đứng ở tháng 5/2025 (doanh thu tháng này so với tháng 6 là BQ09), khoan xuống ngày.

```sql
SELECT year, month, day, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Day' AND year = 2025 AND month = 5 AND borough = 'ALL' AND vendor_name = 'ALL'
ORDER BY day;
```

| year | month | day | revenue_amount | recorded_trip_count |
|---|---|---|---|---|
| 2025 | 5 | 1 | 4,382,860.30 | 157,143 |
| 2025 | 5 | 2 | 3,942,747.63 | 147,086 |
| 2025 | 5 | 3 | 4,044,352.91 | 164,004 |
| 2025 | 5 | 4 | 3,862,169.64 | 142,682 |
| 2025 | 5 | 5 | 3,792,488.79 | 137,188 |
| 2025 | 5 | 6 | 3,945,571.27 | 144,921 |
| 2025 | 5 | 7 | 4,140,554.50 | 149,451 |
| 2025 | 5 | 8 | 4,606,273.47 | 165,824 |
| 2025 | 5 | 9 | 4,440,050.89 | 163,691 |
| 2025 | 5 | 10 | 4,021,658.45 | 159,387 |

31 dòng kết quả, hiển thị 10 dòng đầu.

## 3. SLICE: cố định Vendor = Creative Mobile Technologies

Cắt lát một Vendor, giữ nguyên các chiều còn lại (tháng, borough).

```sql
SELECT year, month, borough, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Month'
  AND vendor_name = 'Creative Mobile Technologies'   -- cố định chiều Vendor (VendorID 1)
  AND borough <> 'ALL'
ORDER BY year, month, borough;
```

| year | month | borough | revenue_amount | recorded_trip_count |
|---|---|---|---|---|
| 2024 | 1 | Bronx | 194,894.76 | 5,399 |
| 2024 | 1 | Brooklyn | 449,020.56 | 13,545 |
| 2024 | 1 | EWR | 4,571.84 | 48 |
| 2024 | 1 | Manhattan | 14,268,297.78 | 650,601 |
| 2024 | 1 | N/A | 29,378.63 | 287 |
| 2024 | 1 | Queens | 3,511,103.70 | 54,965 |
| 2024 | 1 | Staten Island | 519.37 | 15 |
| 2024 | 1 | Unknown | 126,243.06 | 4,872 |
| 2024 | 2 | Bronx | 195,112.73 | 5,288 |
| 2024 | 2 | Brooklyn | 481,193.87 | 14,755 |

192 dòng kết quả, hiển thị 10 dòng đầu.

## 4. DICE: 2025, quý 2, Manhattan và Queens, hai Vendor 1 và 2

Lọc đồng thời trên cả ba chiều: thời gian, borough đón và Vendor.

```sql
SELECT year, month, borough, vendor_name, revenue_amount, recorded_trip_count
FROM olap.cube_revenue
WHERE date_level = 'Month'
  AND year = 2025 AND quarter = 2
  AND borough IN ('Manhattan', 'Queens')
  AND vendor_name IN ('Creative Mobile Technologies', 'Curb Mobility')
ORDER BY month, borough, vendor_name;
```

| year | month | borough | vendor_name | revenue_amount | recorded_trip_count |
|---|---|---|---|---|---|
| 2025 | 4 | Manhattan | Creative Mobile Technologies | 16,030,548.60 | 690,487 |
| 2025 | 4 | Manhattan | Curb Mobility | 61,730,375.01 | 2,719,599 |
| 2025 | 4 | Queens | Creative Mobile Technologies | 3,789,660.94 | 63,623 |
| 2025 | 4 | Queens | Curb Mobility | 18,219,120.98 | 296,829 |
| 2025 | 5 | Manhattan | Creative Mobile Technologies | 18,258,828.55 | 759,555 |
| 2025 | 5 | Manhattan | Curb Mobility | 69,939,911.74 | 3,088,071 |
| 2025 | 5 | Queens | Creative Mobile Technologies | 4,539,267.10 | 74,541 |
| 2025 | 5 | Queens | Curb Mobility | 22,458,506.99 | 376,000 |
| 2025 | 6 | Manhattan | Creative Mobile Technologies | 16,650,262.55 | 699,622 |
| 2025 | 6 | Manhattan | Curb Mobility | 66,355,484.05 | 2,886,448 |

12 dòng kết quả, hiển thị 10 dòng đầu.

## 5a. PIVOT cách 1: lệnh PIVOT của DuckDB

Xoay Vendor thành cột để so sánh doanh thu từng tháng.

```sql
PIVOT (
    SELECT year, month, vendor_name, revenue_amount
    FROM olap.cube_revenue
    WHERE date_level = 'Month' AND borough = 'ALL' AND vendor_name <> 'ALL'
)
ON vendor_name
USING SUM(revenue_amount)
GROUP BY year, month
ORDER BY year, month;
```

| year | month | Creative Mobile Technologies | Curb Mobility | Helix | Myle Technologies |
|---|---|---|---|---|---|
| 2024 | 1 | 18,584,029.70 | 60,811,954.37 | NULL | 12,401.03 |
| 2024 | 2 | 18,802,218.38 | 61,241,483.13 | NULL | NULL |
| 2024 | 3 | 22,654,533.40 | 74,444,609.17 | NULL | 21,625.00 |
| 2024 | 4 | 22,444,114.37 | 74,139,090.60 | NULL | 14,414.05 |
| 2024 | 5 | 24,203,166.79 | 81,051,960.24 | NULL | 9,962.56 |
| 2024 | 6 | 22,425,268.31 | 76,398,555.67 | NULL | 390.75 |
| 2024 | 7 | 19,220,103.67 | 67,213,913.31 | NULL | NULL |
| 2024 | 8 | 18,336,091.43 | 65,942,531.17 | NULL | NULL |
| 2024 | 9 | 22,670,129.33 | 81,041,409.46 | NULL | 3,581.91 |
| 2024 | 10 | 24,387,802.39 | 84,653,033.79 | NULL | 2,637.64 |

24 dòng kết quả, hiển thị 10 dòng đầu.

## 5b. PIVOT cách 2: CASE WHEN

```sql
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
```

| year | month | cmt | curb | myle | helix | missing |
|---|---|---|---|---|---|---|
| 2024 | 1 | 18,584,029.70 | 60,811,954.37 | 12,401.03 | NULL | NULL |
| 2024 | 2 | 18,802,218.38 | 61,241,483.13 | NULL | NULL | NULL |
| 2024 | 3 | 22,654,533.40 | 74,444,609.17 | 21,625.00 | NULL | NULL |
| 2024 | 4 | 22,444,114.37 | 74,139,090.60 | 14,414.05 | NULL | NULL |
| 2024 | 5 | 24,203,166.79 | 81,051,960.24 | 9,962.56 | NULL | NULL |
| 2024 | 6 | 22,425,268.31 | 76,398,555.67 | 390.75 | NULL | NULL |
| 2024 | 7 | 19,220,103.67 | 67,213,913.31 | NULL | NULL | NULL |
| 2024 | 8 | 18,336,091.43 | 65,942,531.17 | NULL | NULL | NULL |
| 2024 | 9 | 22,670,129.33 | 81,041,409.46 | 3,581.91 | NULL | NULL |
| 2024 | 10 | 24,387,802.39 | 84,653,033.79 | 2,637.64 | NULL | NULL |

24 dòng kết quả, hiển thị 10 dòng đầu.

