# Từ điển dữ liệu Power BI

Sinh tự động từ schema thật của `data/export_parquet/*.parquet` bằng `scripts/gen_powerbi_docs.py` (ngày chạy trong lịch sử git). Thư mục nguồn trên Windows: `C:\nyc-taxi\export\`. Mọi tên cột dưới đây là tên trong parquet; cột nào do Power Query thêm thì ghi rõ.

## Quy ước

- **Kiểu Power BI:** INTEGER, BIGINT là Whole number; DECIMAL(18,2) là Fixed decimal number (tiền); DOUBLE là Decimal number; VARCHAR là Text; DATE, TIME, TIMESTAMP, BOOLEAN giữ nguyên kiểu.
- **Vai trò:** Khóa, Khóa ngoại, Thuộc tính (dùng làm trục, bộ lọc), Measure (cột tổng tử số hoặc mẫu số, không kéo trực tiếp vào visual mà dùng measure DAX ở `measures.tmdl`).
- **Ẩn:** khóa, cột sắp xếp và cột kỹ thuật ẩn khỏi Report view; mọi cột của `agg_*` ẩn (chỉ dùng qua measure); cube ẩn các cột measure.
- Khóa 0 trong mọi dimension là dòng **Missing** (A18): giá trị NULL hoặc mã không có trong dimension nhận khóa 0.

## Mục lục

| Bảng | Dòng | Vai trò |
|---|---:|---|
| [dim_date](#dim_date) | 733 | Dimension |
| [dim_time](#dim_time) | 1.441 | Dimension |
| [dim_location](#dim_location) | 266 | Dimension |
| [dim_location_geometry](#dim_location_geometry) | 263 | Dimension |
| [dim_vendor](#dim_vendor) | 5 | Dimension |
| [dim_rate_code](#dim_rate_code) | 8 | Dimension |
| [dim_payment_type](#dim_payment_type) | 8 | Dimension |
| [dim_trip_profile](#dim_trip_profile) | 73 | Dimension |
| [agg_pickup_daily](#agg_pickup_daily) | 1.465.096 | Bảng tổng hợp (fact của Power BI) |
| [agg_pickup_hourly](#agg_pickup_hourly) | 4.128.824 | Bảng tổng hợp (fact của Power BI) |
| [agg_dropoff_hourly](#agg_dropoff_hourly) | 3.134.080 | Bảng tổng hợp (fact của Power BI) |
| [agg_od_monthly](#agg_od_monthly) | 834.467 | Bảng tổng hợp (fact của Power BI) |
| [agg_profile_monthly](#agg_profile_monthly) | 4.294 | Bảng tổng hợp (fact của Power BI) |
| [agg_quality_monthly](#agg_quality_monthly) | 82 | Bảng tổng hợp (fact của Power BI) |
| [cube_revenue](#cube_revenue) | 24.319 | Cube OLAP (không nối) |
| [cube_zone](#cube_zone) | 9.561 | Cube OLAP (không nối) |

## dim_date

`dim_date.parquet`. 733 dòng. Dimension ngày, 733 dòng: khóa 0 (Missing) + 732 ngày từ 2024-01-01 đến 2026-01-01. **Đánh dấu Mark as date table** bằng `full_date`.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `date_key` | INTEGER | Whole number | Khóa (PK) | Ẩn | Khóa ngày dạng YYYYMMDD; 0 = Missing. Bảng theo tháng dùng khóa của ngày 1 trong tháng |
| `full_date` | DATE | Date | Thuộc tính |  | Ngày đầy đủ. Khóa 0 để trống ở parquet, Power Query gán 2023-12-31 để dải ngày liên tục |
| `day_of_month` | INTEGER | Whole number | Thuộc tính |  | Ngày trong tháng (1–31) |
| `day_of_week_number` | INTEGER | Whole number | Thuộc tính (cột sắp xếp) | Ẩn | Thứ trong tuần theo ISO: 1 = Thứ Hai … 7 = Chủ Nhật; cột sắp xếp của day_of_week_name |
| `day_of_week_name` | VARCHAR | Text | Thuộc tính |  | Tên thứ (Monday … Sunday); sắp xếp theo day_of_week_number |
| `month_number` | INTEGER | Whole number | Thuộc tính (cột sắp xếp) | Ẩn | Tháng (1–12); cột sắp xếp của month_name |
| `month_name` | VARCHAR | Text | Thuộc tính |  | Tên tháng (January … December); sắp xếp theo month_number |
| `quarter_number` | INTEGER | Whole number | Thuộc tính | Ẩn | Quý (1–4) |
| `calendar_year` | INTEGER | Whole number | Thuộc tính |  | Năm dương lịch (2024, 2025; 2026 chỉ có ngày 2026-01-01). Khóa 0 để trống |
| `year_month` | VARCHAR | Text | Thuộc tính |  | Năm-tháng dạng YYYY-MM; sắp xếp chữ cái cũng đúng thứ tự thời gian |
| `year_quarter` | VARCHAR | Text | Thuộc tính |  | Năm-quý dạng YYYY-Qn |
| `is_weekend` | BOOLEAN | True/False | Thuộc tính |  | Cuối tuần (Thứ Bảy, Chủ Nhật) |
| `is_holiday` | BOOLEAN | True/False | Thuộc tính |  | Ngày lễ liên bang Hoa Kỳ |
| `holiday_name` | VARCHAR | Text | Thuộc tính |  | Tên ngày lễ; trống nếu không phải ngày lễ |

## dim_time

`dim_time.parquet`. 1.441 dòng. Dimension giờ phút, 1.441 dòng: khóa 0 (Missing) + 1.440 phút trong ngày.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `time_key` | INTEGER | Whole number | Khóa (PK) | Ẩn | Khóa giờ phút = minute_of_day + 1; 0 = Missing. Bảng theo giờ dùng khóa của phút đầu giờ (giờ × 60 + 1) |
| `minute_of_day` | INTEGER | Whole number | Thuộc tính | Ẩn | Phút trong ngày (0–1439) |
| `full_time` | TIME | Time | Thuộc tính |  | Giờ:phút (kiểu Time) |
| `hour_number` | INTEGER | Whole number | Thuộc tính |  | Giờ (0–23) |
| `minute_number` | INTEGER | Whole number | Thuộc tính |  | Phút (0–59) |
| `time_period` | VARCHAR | Text | Thuộc tính |  | Khung giờ: Early Morning 0–5, Morning 6–11, Afternoon 12–16, Evening 17–20, Night 21–23; sắp xếp theo time_period_order |
| `time_period_order` | INTEGER | Whole number | Thuộc tính (cột sắp xếp) | Ẩn | Thứ tự khung giờ (1–5; 0 = Missing) |

## dim_location

`dim_location.parquet`. 266 dòng. Dimension zone, 266 dòng (khóa 0 và LocationID 1–265). Khóa zone bằng LocationID. Power Query ghép tâm zone và thêm hai cột.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `location_key` | INTEGER | Whole number | Khóa (PK) | Ẩn | Khóa zone, bằng LocationID của TLC (1–265); 0 = Missing |
| `location_id` | INTEGER | Whole number | Thuộc tính |  | LocationID gốc của TLC |
| `zone_name` | VARCHAR | Text | Thuộc tính |  | Tên zone. Có tên trùng (Corona, Governor's Island/Ellis Island/Liberty Island), nên dùng zone_label để phân biệt |
| `borough_name` | VARCHAR | Text | Thuộc tính |  | Borough: Bronx, Brooklyn, EWR, Manhattan, Queens, Staten Island, N/A (265), Unknown (264), Missing |
| `service_zone` | VARCHAR | Text | Thuộc tính |  | Service zone của TLC (Boro Zone, Yellow Zone, Airports, EWR, N/A) |
| `location_group` | VARCHAR | Text | Thuộc tính |  | Nhóm vùng: NYC, EWR, Outside NYC (265), Unknown (264), Missing |
| `is_airport` | INTEGER | Whole number | Thuộc tính |  | 1 nếu là zone sân bay (EWR, JFK, LaGuardia) |
| `has_geometry` | INTEGER | Whole number | Thuộc tính |  | 1 nếu zone có hình trên bản đồ; 0 với zone 264, 265 và khóa 0 (TV15) |
| `dw_updated_at` | TIMESTAMP | Date/time | Thuộc tính | Không nạp | Thời điểm cập nhật dòng trong kho (kỹ thuật, không dùng ở BI) |
| `centroid_lat` | (Power Query) | Decimal number | Thuộc tính | | Vĩ độ tâm zone (WGS84) |
| `centroid_lon` | (Power Query) | Decimal number | Thuộc tính | | Kinh độ tâm zone (WGS84) |
| `location_key_text` | (Power Query) | Text | Thuộc tính | | Power Query thêm: location_key dạng văn bản, dùng làm trường Location của Shape map (khớp thuộc tính location_key của TopoJSON) |
| `zone_label` | (Power Query) | Text | Thuộc tính | | Power Query thêm: zone_name, kèm (LocationID) nếu tên bị trùng; dùng làm nhãn trục và bảng |

## dim_location_geometry

`dim_location_geometry.parquet`. 263 dòng. Bảng hình học, 263 zone có hình (không có 0, 264, 265). Parquet chỉ có 4 cột, **không có WKT**; bản đồ dùng `taxi_zones.topojson`. Chỉ dùng làm truy vấn trung gian (Enable load tắt), tâm zone được ghép vào `dim_location`.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `location_key` | INTEGER | Whole number | Khóa (PK, nối dim_location) |  | Khóa zone, bằng LocationID của TLC (1–265); 0 = Missing |
| `geometry_type` | VARCHAR | Text | Thuộc tính |  | Loại hình học (Polygon hoặc MultiPolygon) |
| `centroid_lat` | DOUBLE | Decimal number | Thuộc tính |  | Vĩ độ tâm zone (WGS84) |
| `centroid_lon` | DOUBLE | Decimal number | Thuộc tính |  | Kinh độ tâm zone (WGS84) |

## dim_vendor

`dim_vendor.parquet`. 5 dòng. Dimension Vendor, 5 dòng.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `vendor_key` | INTEGER | Whole number | Khóa (PK) | Ẩn | Khóa Vendor; 0 = Missing |
| `vendor_id` | INTEGER | Whole number | Thuộc tính |  | VendorID gốc (1, 2, 6, 7) |
| `vendor_name` | VARCHAR | Text | Thuộc tính |  | Vendor (tên đầy đủ); nhãn ALL = đã gộp mọi Vendor |
| `vendor_label` | VARCHAR | Text | Thuộc tính |  | Nhãn ngắn: CMT, VTS, Myle, Helix, Missing |
| `is_assignment_vendor` | INTEGER | Whole number | Thuộc tính |  | 1 nếu là Vendor nêu trong đề bài (CMT, VTS) |

## dim_rate_code

`dim_rate_code.parquet`. 8 dòng. Dimension Rate Code, 8 dòng.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `rate_code_key` | INTEGER | Whole number | Khóa (PK) | Ẩn | Khóa Rate Code; 0 = Missing |
| `rate_code_id` | INTEGER | Whole number | Thuộc tính |  | RatecodeID gốc (1–6, 99) |
| `rate_code_name` | VARCHAR | Text | Thuộc tính |  | Tên biểu giá: Standard Rate, JFK, Newark, Nassau or Westchester, Negotiated Fare, Group Ride, Null/Unknown, Missing |
| `rate_code_group` | VARCHAR | Text | Thuộc tính |  | Nhóm biểu giá: Standard, Airport, Regional, Negotiated, Group Ride, Unknown, Missing |

## dim_payment_type

`dim_payment_type.parquet`. 8 dòng. Dimension hình thức thanh toán, 8 dòng.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `payment_type_key` | INTEGER | Whole number | Khóa (PK) | Ẩn | Khóa hình thức thanh toán; 0 = Missing |
| `payment_type_id` | INTEGER | Whole number | Thuộc tính |  | payment_type gốc (0–6) |
| `payment_type_name` | VARCHAR | Text | Thuộc tính |  | Tên hình thức: Flex Fare, Credit Card, Cash, No Charge, Dispute, Unknown, Voided Trip, Missing |
| `payment_group` | VARCHAR | Text | Thuộc tính |  | Nhóm: Flex, Card / Cash, Other, Unknown, Missing |

## dim_trip_profile

`dim_trip_profile.parquet`. 73 dòng. Dimension hồ sơ chuyến (junk dimension), 73 dòng = 4 nhóm khách × 6 nhóm quãng đường × 3 cờ store_and_forward + khóa 0.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `trip_profile_key` | INTEGER | Whole number | Khóa (PK) | Ẩn | Khóa hồ sơ chuyến (72 tổ hợp + khóa 0 Missing) |
| `passenger_group` | VARCHAR | Text | Thuộc tính |  | Nhóm khách: Solo (1), Small Group (2–4), Large Group (5–6), Unknown; sắp xếp theo passenger_order |
| `passenger_order` | INTEGER | Whole number | Thuộc tính (cột sắp xếp) | Ẩn | Thứ tự nhóm khách |
| `distance_band` | VARCHAR | Text | Thuộc tính |  | Nhóm quãng đường: Short <2, Medium 2–<5, Long 5–<10, Very Long 10–100, Outlier >100, Invalid dặm; sắp xếp theo distance_order |
| `distance_order` | INTEGER | Whole number | Thuộc tính (cột sắp xếp) | Ẩn | Thứ tự nhóm quãng đường |
| `store_and_forward` | VARCHAR | Text | Thuộc tính |  | Cờ lưu và chuyển tiếp: Y, N, Unknown; sắp xếp theo saf_order |
| `saf_order` | INTEGER | Whole number | Thuộc tính (cột sắp xếp) | Ẩn | Thứ tự cờ store_and_forward |

## agg_pickup_daily

`agg_pickup_daily.parquet`. 1.465.096 dòng. Theo thời điểm **đón**. Phục vụ BQ01–03, 07–11, 13. Có đủ bộ measure và 10 thành phần tiền của doanh thu.

**Grain:** ngày đón × zone đón × Vendor × Payment Type × Rate Code.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `date_key` | INTEGER | Whole number | Khóa ngoại → dim_date.date_key | Ẩn (cả bảng) | Khóa ngày ĐÓN |
| `location_key` | INTEGER | Whole number | Khóa ngoại → dim_location.location_key | Ẩn (cả bảng) | Khóa zone ĐÓN |
| `vendor_key` | INTEGER | Whole number | Khóa ngoại → dim_vendor.vendor_key | Ẩn (cả bảng) | Khóa Vendor; 0 = Missing |
| `payment_type_key` | INTEGER | Whole number | Khóa ngoại → dim_payment_type.payment_type_key | Ẩn (cả bảng) | Khóa hình thức thanh toán; 0 = Missing |
| `rate_code_key` | INTEGER | Whole number | Khóa ngoại → dim_rate_code.rate_code_key | Ẩn (cả bảng) | Khóa Rate Code; 0 = Missing |
| `recorded_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến ghi nhận (tập Recorded: mọi dòng của Fact) |
| `valid_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến hợp lệ (tập Valid, TV04, TV09) |
| `revenue_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến đủ điều kiện doanh thu (tập Revenue Eligible, TV05–TV07); mẫu số của doanh thu mỗi chuyến |
| `pickup_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số lượt đón (tập Pickup Eligible) |
| `pickup_mappable_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Lượt đón có hình trên bản đồ (Spatial Eligible, TV15) |
| `passenger_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến đủ điều kiện số khách (tập Passenger Eligible, TV12) |
| `speed_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến đủ điều kiện tốc độ (tập Speed Eligible, TV10); mẫu số của tốc độ TB |
| `tip_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến đủ điều kiện tip (tập Tip Eligible, TV11); mẫu số của Tip % TB |
| `revenue_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Doanh thu = tổng total_amount trên tập Revenue Eligible (USD) |
| `recorded_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng tiền ghi nhận = tổng total_amount mọi dòng, gồm số âm (USD) |
| `negative_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng total_amount âm (TV05, báo cáo riêng; USD) |
| `passenger_sum` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng số hành khách trên tập Passenger Eligible |
| `distance_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng quãng đường trên tập Valid (dặm); chia cho valid_trip_count ra quãng đường TB |
| `duration_sum` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng thời lượng trên tập Valid (giây); chia cho valid_trip_count ra thời lượng TB |
| `speed_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng tốc độ từng chuyến trên tập Speed Eligible (mph); chia cho speed_eligible_count ra tốc độ TB |
| `tip_pct_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng tip % từng chuyến (điểm phần trăm) trên tập Tip Eligible; chia cho tip_eligible_count ra Tip % TB |
| `tip_amount_sum` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng tip_amount trên tập Tip Eligible (USD); tử số của Tip % tổng/tổng |
| `fare_sum_tip` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng fare_amount trên tập Tip Eligible (USD); mẫu số của Tip % tổng/tổng |
| `revenue_fare_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Thành phần doanh thu: cước (fare_amount), trên tập Revenue Eligible |
| `revenue_extra_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Thành phần doanh thu: extra |
| `revenue_mta_tax` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Thành phần doanh thu: thuế MTA |
| `revenue_tip_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Thành phần doanh thu: tip |
| `revenue_tolls_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Thành phần doanh thu: phí cầu đường |
| `revenue_improvement_surcharge` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Thành phần doanh thu: phụ phí cải thiện |
| `revenue_congestion_surcharge` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Thành phần doanh thu: phụ phí ùn tắc |
| `revenue_airport_fee` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Thành phần doanh thu: phí sân bay |
| `revenue_cbd_congestion_fee` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Thành phần doanh thu: phí CBD (chỉ có từ 05/01/2025, TV17) |
| `revenue_residual` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Phần total_amount không giải thích được bằng các khoản trên (TV08); cộng đủ 10 thành phần ra revenue_amount |

## agg_pickup_hourly

`agg_pickup_hourly.parquet`. 4.128.824 dòng. Theo thời điểm **đón**, cấp giờ. Phục vụ BQ02 (theo giờ), BQ04, BQ13. `time_key` là khóa của phút đầu giờ.

**Grain:** ngày đón × giờ đón × zone đón × Vendor.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `date_key` | INTEGER | Whole number | Khóa ngoại → dim_date.date_key | Ẩn (cả bảng) | Khóa ngày ĐÓN |
| `time_key` | INTEGER | Whole number | Khóa ngoại → dim_time.time_key | Ẩn (cả bảng) | Khóa giờ ĐÓN: time_key của phút đầu giờ (giờ × 60 + 1) |
| `location_key` | INTEGER | Whole number | Khóa ngoại → dim_location.location_key | Ẩn (cả bảng) | Khóa zone ĐÓN |
| `vendor_key` | INTEGER | Whole number | Khóa ngoại → dim_vendor.vendor_key | Ẩn (cả bảng) | Khóa Vendor; 0 = Missing |
| `recorded_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến ghi nhận (tập Recorded: mọi dòng của Fact) |
| `pickup_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số lượt đón (tập Pickup Eligible) |
| `pickup_mappable_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Lượt đón có hình trên bản đồ (Spatial Eligible, TV15) |
| `revenue_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến đủ điều kiện doanh thu (tập Revenue Eligible, TV05–TV07); mẫu số của doanh thu mỗi chuyến |
| `revenue_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Doanh thu = tổng total_amount trên tập Revenue Eligible (USD) |
| `recorded_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng tiền ghi nhận = tổng total_amount mọi dòng, gồm số âm (USD) |

## agg_dropoff_hourly

`agg_dropoff_hourly.parquet`. 3.134.080 dòng. Theo thời điểm **trả**, cấp giờ. Phục vụ BQ04 (lượt trả), BQ12. Ngày trả ngoài 2024–2025 có `date_key` = 0 (3 dòng) và ngày 2026-01-01 có 771 dòng.

**Grain:** ngày trả × giờ trả × zone trả.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `date_key` | INTEGER | Whole number | Khóa ngoại → dim_date.date_key | Ẩn (cả bảng) | Khóa ngày TRẢ (không phải ngày đón); 0 = giờ trả ngoài 2024–2025 |
| `time_key` | INTEGER | Whole number | Khóa ngoại → dim_time.time_key | Ẩn (cả bảng) | Khóa giờ TRẢ: time_key của phút đầu giờ (giờ × 60 + 1) |
| `location_key` | INTEGER | Whole number | Khóa ngoại → dim_location.location_key | Ẩn (cả bảng) | Khóa zone TRẢ; nối dim_location (dùng chung với lượt đón) |
| `recorded_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến ghi nhận (tập Recorded: mọi dòng của Fact) |
| `dropoff_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số lượt trả (tập Drop-off Eligible: giờ trả sau giờ đón, A11) |
| `dropoff_mappable_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Lượt trả có hình trên bản đồ (Spatial Eligible, TV15) |

## agg_od_monthly

`agg_od_monthly.parquet`. 834.467 dòng. Theo tháng **đón**. Phục vụ BQ06 (Top N tuyến). `date_key` là ngày 1 của tháng: chỉ dùng từ cấp tháng trở lên.

**Grain:** tháng đón × zone đón × zone trả.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `date_key` | INTEGER | Whole number | Khóa ngoại → dim_date.date_key | Ẩn (cả bảng) | Khóa ngày 1 của tháng ĐÓN (bảng theo tháng) |
| `pickup_location_key` | INTEGER | Whole number | Khóa ngoại → dim_location.location_key | Ẩn (cả bảng) | Khóa zone đón; nối dim_location |
| `dropoff_location_key` | INTEGER | Whole number | Khóa ngoại → dim_location_dropoff.location_key (trả) | Ẩn (cả bảng) | Khóa zone trả; nối dim_location_dropoff |
| `recorded_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến ghi nhận (tập Recorded: mọi dòng của Fact) |
| `valid_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến hợp lệ (tập Valid, TV04, TV09) |
| `Tuyến` | (DAX) | Text | Thuộc tính (cột tính) | | Tên tuyến "zone đón → zone trả". Cần để lọc Top N theo CẶP zone: bộ lọc Top N của Power BI chỉ xếp hạng theo từng trường, nên hai cột zone riêng sẽ cho top zone đón chứ không phải top tuyến |

## agg_profile_monthly

`agg_profile_monthly.parquet`. 4.294 dòng. Theo tháng **đón**. Phục vụ BQ05, BQ08. `date_key` là ngày 1 của tháng: chỉ dùng từ cấp tháng trở lên.

**Grain:** tháng đón × Rate Code × Trip Profile.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `date_key` | INTEGER | Whole number | Khóa ngoại → dim_date.date_key | Ẩn (cả bảng) | Khóa ngày 1 của tháng ĐÓN (bảng theo tháng) |
| `rate_code_key` | INTEGER | Whole number | Khóa ngoại → dim_rate_code.rate_code_key | Ẩn (cả bảng) | Khóa Rate Code; 0 = Missing |
| `trip_profile_key` | INTEGER | Whole number | Khóa ngoại → dim_trip_profile.trip_profile_key | Ẩn (cả bảng) | Khóa hồ sơ chuyến (72 tổ hợp + khóa 0 Missing) |
| `recorded_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến ghi nhận (tập Recorded: mọi dòng của Fact) |
| `valid_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến hợp lệ (tập Valid, TV04, TV09) |
| `passenger_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến đủ điều kiện số khách (tập Passenger Eligible, TV12) |
| `speed_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến đủ điều kiện tốc độ (tập Speed Eligible, TV10); mẫu số của tốc độ TB |
| `speed_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng tốc độ từng chuyến trên tập Speed Eligible (mph); chia cho speed_eligible_count ra tốc độ TB |
| `tip_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến đủ điều kiện tip (tập Tip Eligible, TV11); mẫu số của Tip % TB |
| `tip_pct_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng tip % từng chuyến (điểm phần trăm) trên tập Tip Eligible; chia cho tip_eligible_count ra Tip % TB |
| `tip_amount_sum` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng tip_amount trên tập Tip Eligible (USD); tử số của Tip % tổng/tổng |
| `fare_sum_tip` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng fare_amount trên tập Tip Eligible (USD); mẫu số của Tip % tổng/tổng |

## agg_quality_monthly

`agg_quality_monthly.parquet`. 82 dòng. Theo tháng **đón**. Phục vụ BQ14. `date_key` là ngày 1 của tháng: chỉ dùng từ cấp tháng trở lên.

**Grain:** tháng đón × Vendor.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `date_key` | INTEGER | Whole number | Khóa ngoại → dim_date.date_key | Ẩn (cả bảng) | Khóa ngày 1 của tháng ĐÓN (bảng theo tháng) |
| `vendor_key` | INTEGER | Whole number | Khóa ngoại → dim_vendor.vendor_key | Ẩn (cả bảng) | Khóa Vendor; 0 = Missing |
| `recorded_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến ghi nhận (tập Recorded: mọi dòng của Fact) |
| `valid_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến hợp lệ (tập Valid, TV04, TV09) |
| `flex_fare_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_flex_fare = true (TV13) |
| `cbd_applicable_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_cbd_applicable = true (TV17) |
| `pickup_mappable_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Lượt đón có hình trên bản đồ (Spatial Eligible, TV15) |
| `pickup_mappable_evaluated_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng có thể xét is_pickup_mappable (cờ không NULL); mẫu số của tỷ lệ đón ngoài bản đồ |
| `dropoff_mappable_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Lượt trả có hình trên bản đồ (Spatial Eligible, TV15) |
| `dropoff_mappable_evaluated_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng có thể xét is_dropoff_mappable (cờ không NULL) |
| `negative_fare_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_negative_fare = true (TV05) |
| `negative_total_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_negative_total = true (TV05) |
| `invalid_duration_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_invalid_duration = true (TV10) |
| `distance_outlier_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_distance_outlier = true (TV09) |
| `speed_outlier_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_speed_outlier = true (TV10) |
| `passenger_unknown_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_passenger_unknown = true (TV12) |
| `total_inconsistent_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_total_inconsistent = true (TV08) |
| `total_inconsistent_evaluated_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng xét được is_total_inconsistent (đủ thành phần); mẫu số của tỷ lệ tổng tiền lệch |
| `fee_component_missing_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_fee_component_missing = true (TV13, A16) |
| `suspected_duplicate_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số dòng is_suspected_duplicate = true (TV02) |
| `trips_with_issue_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Số chuyến vi phạm ít nhất một quy tắc loại Lỗi (quality_issue_count > 0) |
| `quality_issue_total` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn (cả bảng) | Tổng số quy tắc loại Lỗi bị vi phạm (quality_issue_count); một chuyến có thể vi phạm nhiều quy tắc (TV16) |

## cube_revenue

`cube_revenue.parquet`. 24.319 dòng. Cube minh họa OLAP: có dòng tổng nhãn `ALL` nên **không nối** vào mô hình; chỉ dùng cho trang OLAP. Theo thời điểm **đón**, borough là borough đón.

**Grain:** ROLLUP(năm, quý, tháng, ngày) × CUBE(borough đón, Vendor), có dòng tổng ALL.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `date_level` | VARCHAR | Text | Thuộc tính (chiều của cube) |  | Mức gộp thời gian của dòng cube: Day, Month, Quarter, Year, All |
| `year` | INTEGER | Whole number | Thuộc tính (chiều của cube) |  | Năm của dòng cube; trống ở dòng đã gộp |
| `quarter` | INTEGER | Whole number | Thuộc tính (chiều của cube) |  | Quý; trống ở dòng đã gộp |
| `month` | INTEGER | Whole number | Thuộc tính (chiều của cube) |  | Tháng; trống ở dòng đã gộp |
| `day` | INTEGER | Whole number | Thuộc tính (chiều của cube) |  | Ngày trong tháng; trống ở dòng đã gộp |
| `borough` | VARCHAR | Text | Thuộc tính (chiều của cube) |  | Borough đón; nhãn ALL = đã gộp mọi borough |
| `vendor_name` | VARCHAR | Text | Thuộc tính (chiều của cube) |  | Vendor (tên đầy đủ); nhãn ALL = đã gộp mọi Vendor |
| `recorded_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến ghi nhận (tập Recorded: mọi dòng của Fact) |
| `valid_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến hợp lệ (tập Valid, TV04, TV09) |
| `revenue_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến đủ điều kiện doanh thu (tập Revenue Eligible, TV05–TV07); mẫu số của doanh thu mỗi chuyến |
| `pickup_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số lượt đón (tập Pickup Eligible) |
| `passenger_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến đủ điều kiện số khách (tập Passenger Eligible, TV12) |
| `speed_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến đủ điều kiện tốc độ (tập Speed Eligible, TV10); mẫu số của tốc độ TB |
| `tip_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến đủ điều kiện tip (tập Tip Eligible, TV11); mẫu số của Tip % TB |
| `pickup_mappable_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Lượt đón có hình trên bản đồ (Spatial Eligible, TV15) |
| `passenger_sum` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng số hành khách trên tập Passenger Eligible |
| `duration_sum` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng thời lượng trên tập Valid (giây); chia cho valid_trip_count ra thời lượng TB |
| `revenue_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Doanh thu = tổng total_amount trên tập Revenue Eligible (USD) |
| `recorded_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng tiền ghi nhận = tổng total_amount mọi dòng, gồm số âm (USD) |
| `negative_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng total_amount âm (TV05, báo cáo riêng; USD) |
| `tip_amount_sum` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng tip_amount trên tập Tip Eligible (USD); tử số của Tip % tổng/tổng |
| `fare_sum_tip` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng fare_amount trên tập Tip Eligible (USD); mẫu số của Tip % tổng/tổng |
| `revenue_fare_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: cước (fare_amount), trên tập Revenue Eligible |
| `revenue_extra_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: extra |
| `revenue_mta_tax` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: thuế MTA |
| `revenue_tip_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: tip |
| `revenue_tolls_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phí cầu đường |
| `revenue_improvement_surcharge` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phụ phí cải thiện |
| `revenue_congestion_surcharge` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phụ phí ùn tắc |
| `revenue_airport_fee` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phí sân bay |
| `revenue_cbd_congestion_fee` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phí CBD (chỉ có từ 05/01/2025, TV17) |
| `revenue_residual` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Phần total_amount không giải thích được bằng các khoản trên (TV08); cộng đủ 10 thành phần ra revenue_amount |
| `distance_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng quãng đường trên tập Valid (dặm); chia cho valid_trip_count ra quãng đường TB |
| `speed_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng tốc độ từng chuyến trên tập Speed Eligible (mph); chia cho speed_eligible_count ra tốc độ TB |
| `tip_pct_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng tip % từng chuyến (điểm phần trăm) trên tập Tip Eligible; chia cho tip_eligible_count ra Tip % TB |
| `grouping_id` | BIGINT | Whole number | Kỹ thuật (mặt nạ GROUPING) |  | Mặt nạ GROUPING() của (year, quarter, month, day, borough, vendor_name) |

## cube_zone

`cube_zone.parquet`. 9.561 dòng. Cube minh họa OLAP: có dòng tổng nhãn `ALL`, **không nối**. Theo thời điểm **đón**, zone là zone đón.

**Grain:** ROLLUP(nhóm vùng, borough, zone đón) × ROLLUP(năm, quý, tháng), có dòng tổng ALL.

| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |
|---|---|---|---|---|---|
| `geo_level` | VARCHAR | Text | Thuộc tính (chiều của cube) |  | Mức gộp địa lý của cube_zone: Zone, Borough, Location Group, All |
| `date_level` | VARCHAR | Text | Thuộc tính (chiều của cube) |  | Mức gộp thời gian của dòng cube: Day, Month, Quarter, Year, All |
| `location_group` | VARCHAR | Text | Thuộc tính (chiều của cube) |  | Nhóm vùng của zone đón; nhãn ALL = đã gộp |
| `borough` | VARCHAR | Text | Thuộc tính (chiều của cube) |  | Borough của zone đón; nhãn ALL = đã gộp |
| `zone_name` | VARCHAR | Text | Thuộc tính (chiều của cube) |  | Tên zone đón (kèm (LocationID) nếu trùng tên); nhãn ALL = đã gộp |
| `year` | INTEGER | Whole number | Thuộc tính (chiều của cube) |  | Năm của dòng cube; trống ở dòng đã gộp |
| `quarter` | INTEGER | Whole number | Thuộc tính (chiều của cube) |  | Quý; trống ở dòng đã gộp |
| `month` | INTEGER | Whole number | Thuộc tính (chiều của cube) |  | Tháng; trống ở dòng đã gộp |
| `recorded_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến ghi nhận (tập Recorded: mọi dòng của Fact) |
| `valid_trip_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến hợp lệ (tập Valid, TV04, TV09) |
| `revenue_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến đủ điều kiện doanh thu (tập Revenue Eligible, TV05–TV07); mẫu số của doanh thu mỗi chuyến |
| `pickup_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số lượt đón (tập Pickup Eligible) |
| `passenger_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến đủ điều kiện số khách (tập Passenger Eligible, TV12) |
| `speed_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến đủ điều kiện tốc độ (tập Speed Eligible, TV10); mẫu số của tốc độ TB |
| `tip_eligible_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Số chuyến đủ điều kiện tip (tập Tip Eligible, TV11); mẫu số của Tip % TB |
| `pickup_mappable_count` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Lượt đón có hình trên bản đồ (Spatial Eligible, TV15) |
| `passenger_sum` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng số hành khách trên tập Passenger Eligible |
| `duration_sum` | BIGINT | Whole number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng thời lượng trên tập Valid (giây); chia cho valid_trip_count ra thời lượng TB |
| `revenue_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Doanh thu = tổng total_amount trên tập Revenue Eligible (USD) |
| `recorded_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng tiền ghi nhận = tổng total_amount mọi dòng, gồm số âm (USD) |
| `negative_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng total_amount âm (TV05, báo cáo riêng; USD) |
| `tip_amount_sum` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng tip_amount trên tập Tip Eligible (USD); tử số của Tip % tổng/tổng |
| `fare_sum_tip` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng fare_amount trên tập Tip Eligible (USD); mẫu số của Tip % tổng/tổng |
| `revenue_fare_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: cước (fare_amount), trên tập Revenue Eligible |
| `revenue_extra_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: extra |
| `revenue_mta_tax` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: thuế MTA |
| `revenue_tip_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: tip |
| `revenue_tolls_amount` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phí cầu đường |
| `revenue_improvement_surcharge` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phụ phí cải thiện |
| `revenue_congestion_surcharge` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phụ phí ùn tắc |
| `revenue_airport_fee` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phí sân bay |
| `revenue_cbd_congestion_fee` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Thành phần doanh thu: phí CBD (chỉ có từ 05/01/2025, TV17) |
| `revenue_residual` | DECIMAL(18,2) | Fixed decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Phần total_amount không giải thích được bằng các khoản trên (TV08); cộng đủ 10 thành phần ra revenue_amount |
| `distance_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng quãng đường trên tập Valid (dặm); chia cho valid_trip_count ra quãng đường TB |
| `speed_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng tốc độ từng chuyến trên tập Speed Eligible (mph); chia cho speed_eligible_count ra tốc độ TB |
| `tip_pct_sum` | DOUBLE | Decimal number | Measure (tổng tử số hoặc mẫu số) | Ẩn | Tổng tip % từng chuyến (điểm phần trăm) trên tập Tip Eligible; chia cho tip_eligible_count ra Tip % TB |
| `grouping_id` | BIGINT | Whole number | Kỹ thuật (mặt nạ GROUPING) |  | Mặt nạ GROUPING() của (location_group, borough, zone_name, year, quarter, month) |

## dim_location_dropoff (bảng tạo trong Power Query)

Bản **Reference** của `dim_location`, mọi tên cột thêm hậu tố ` (trả)` (ví dụ `zone_label (trả)`, `location_key (trả)`). Dùng cho vai trò zone trả của `agg_od_monthly`. Ẩn `location_key (trả)`.

## Bảng tính DAX (không nối)

| Bảng | Cột | Ý nghĩa |
|---|---|---|
| `Thành phần` | `Thành phần`, `Thứ tự` | 10 thành phần tiền của doanh thu (fare, extra, mta_tax, tip, tolls, improvement, congestion, airport, cbd, residual) để vẽ waterfall BQ10 |
| `Cờ chất lượng` | `Cờ`, `Mô tả`, `Thứ tự` | 13 cờ chất lượng của Fact để vẽ cột theo từng cờ (BQ14) |
| `_Measures` | `_` (ẩn) | Bảng chứa toàn bộ measure |

## taxi_zones.topojson

`taxi_zones.topojson`. 652.705 byte. Kiểm tra trực tiếp trên file:

| Mục | Giá trị |
|---|---|
| Kiểu | `Topology` (TopoJSON, có `transform` lượng tử hóa) |
| Tên object | `data` (duy nhất), kiểu `GeometryCollection`, 263 hình |
| Thuộc tính của mỗi hình | `borough_name`, `location_key`, `zone_name` |
| **Thuộc tính khóa để khớp zone** | `location_key` (số nguyên 1–263, 263 giá trị duy nhất, bằng `dim_location.location_key`) |
| Thuộc tính không dùng để khớp | `zone_name` bị trùng (Corona, Governor's Island/Ellis Island/Liberty Island), nên không dùng làm khóa; `borough_name` chỉ là nhóm |
| `id` của hình | Số thứ tự 0–262 trong file, **không** phải LocationID: không dùng |
| Hệ tọa độ | Kinh độ, vĩ độ WGS84 (EPSG:4326). Giải lượng tử bằng `transform`: scale = [5.556e-06, 4.194e-06], translate = [-74.25559, 40.49612] |
| Hộp bao (bbox) | -74.2556, 40.4961, -73.7000, 40.9155 (kinh độ min, vĩ độ min, kinh độ max, vĩ độ max) |
| Zone không có hình | 0 (Missing), 264 (Unknown), 265 (Outside of NYC): không có trong file; `dim_location.has_geometry` = 0 |

Khi dùng Shape map, trường Location phải khớp thuộc tính `location_key`: dùng cột văn bản `dim_location[location_key_text]` (Power Query thêm). Chi tiết các điểm chưa chắc chắn của Shape map ở `huong-dan-tung-buoc.md`.
