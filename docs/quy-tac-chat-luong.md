# Quy tắc chất lượng dữ liệu – NYC Yellow Taxi

Nguồn sự thật là `docs/bao-cao-thiet-ke-dds.md` (mục 3.3 bảng TV, mục 4.5 cờ, mục 4.6 tập KPI, Phụ lục A). Tài liệu này tóm tắt cách các quy tắc được cài vào code và test; nếu hai nơi mâu thuẫn thì làm theo báo cáo. Bản cũ của tài liệu (quy tắc R1–R16, `fact_trip`, `trip_reject`, loại bỏ dòng lỗi) đã bị thay thế: thiết kế hiện tại **không xóa dòng lỗi**, mà gắn cờ và để mỗi KPI dùng tập dòng đủ điều kiện.

Quy mô: 24 file Parquet 01/2024–12/2025, 89.892.322 dòng ở staging, 89.892.258 dòng ở Fact. `rule_version` = 1 (`vars.rule_version` trong `taxi_dbt/dbt_project.yml`). Mọi quy tắc trong code có chú thích `-- TVxx`.

## 1. Ba tầng xử lý

| Tầng | Việc làm | Mã |
|---|---|---|
| Staging (`staging.yellow_trips`, Mage) | Giữ nguyên mọi dòng gốc, thêm `source_file`, `source_file_id` (YYYYMM), `source_row_number`, `record_hash`, `source_batch_id`, `ingested_at`. Không xóa, không sửa giá trị | – |
| Loại khỏi Fact (`intermediate`, `dwh.fact_taxi_trip`) | Chỉ hai trường hợp: giờ đón ngoài 2024–2025 và dòng trùng toàn bộ 20 cột. Các dòng này vẫn nằm ở staging | TV03, TV01 |
| Gắn cờ và chọn tập dòng (Fact) | Dòng lỗi vẫn ở Fact; 13 cờ chất lượng và 8 cột đếm 0/1 cho biết dòng thuộc tập KPI nào | TV02, TV04–TV18 |

Đối soát số dòng: `Fact = Staging − TV03 − TV01` = 89.892.322 − 59 − 5 = 89.892.258. Dòng bị loại vì TV01 nằm ở `audit.duplicate_log`.

## 2. Quy tắc (bảng TV rút gọn)

| Mã | Phát hiện (24 tháng, dữ liệu thô) | Xử lý trong code |
|---|---|---|
| TV01 | Trùng toàn bộ 20 cột: 5 nhóm, 10 dòng | Giữ dòng nhỏ nhất theo (`source_file_id`, `source_row_number`); 5 dòng còn lại vào `audit.duplicate_log`, không vào Fact |
| TV02 | Cùng khóa 7 cột sau TV01: 11 nhóm, 22 dòng | Giữ tất cả, `is_suspected_duplicate` = true; macro `reconcile_suspected_duplicates` đối soát lại sau mỗi lần nạp |
| TV03 | Giờ đón ngoài 2024–2025: 59 dòng | Không vào Fact |
| TV04 | Lỗi quãng đường hoặc tiền: 5.468.851 dòng | Giữ và gắn cờ; `valid_trip_count` = 0 |
| TV05 | Fare âm 3.579.644 dòng | `is_negative_fare`, `is_negative_total`; Revenue chỉ tính khi 0 < total ≤ 1.000 và 0 ≤ fare ≤ 1.000 |
| TV06 | Payment Type 3 và 4 | Loại khỏi Revenue, giữ ở Recorded |
| TV07 | Quãng đường ≤ 0: 2.179.263 dòng | Không thuộc Valid, vẫn thuộc Revenue Eligible |
| TV08 | `amount_residual` ≠ 0: 28.849.324 dòng; lệch quá 0,01: 28.848.620 | Giữ `total_amount` gốc; lưu `known_component_sum`, `amount_residual`; cờ `is_total_inconsistent` (NULL nếu thiếu thành phần) |
| TV09 | Quãng đường > 100 dặm: 4.483 | `is_distance_outlier`; loại khỏi Valid |
| TV10 | Tốc độ > 80 mph: 26.945; giờ trả trước giờ đón: 3.810 | `is_speed_outlier`, `is_invalid_duration`; Speed Eligible và Drop-off Eligible |
| TV11 | Tip tiền mặt không ghi nhận | Tip Eligible: `payment_type` = 1, fare ≥ 3, tip ≥ 0; `tip_percentage` chỉ tính trên tập này (A15) |
| TV12 | Số khách trống, 0 hoặc > 6: 16.364.972 | `is_passenger_unknown`; Passenger Eligible yêu cầu 1–6 |
| TV13 | 5 cột trống đồng loạt ở Flex: 15.703.126 | `is_flex_fare`, `is_fee_component_missing`; NULL nối khóa 0 Missing, không điền giá trị |
| TV14 | Mã unknown: RatecodeID 99, Payment Type 5, zone 264 | Thành viên thường của dimension, có khóa riêng |
| TV15 | Zone 264, 265 không có hình | `is_pickup_mappable`, `is_dropoff_mappable`; `has_geometry` = 0; nối theo `LocationID`, không theo tên |
| TV16 | Lỗi chồng lấp | Mỗi quy tắc một cờ; `quality_issue_count` đếm số quy tắc loại Lỗi bị vi phạm |
| TV17 | `cbd_congestion_fee` chỉ có từ 2025 | `is_cbd_applicable`; trước 05/01/2025 giữ NULL |
| TV18 | Tỷ lệ Flex tăng 9,94% → 23,83% | Không phải cờ: so sánh hai năm kèm độ phủ số khách và độ phủ doanh thu |

## 3. Cột đếm và tập dòng KPI

Mỗi cột đếm là 0/1 và **không bao giờ NULL**; cờ chất lượng được phép NULL (không đánh giá được). Công thức ở báo cáo mục 4.6 và 6.5.

| Cột đếm | Tập | Số dòng (2024 / 2025 / tổng) |
|---|---|---|
| `recorded_trip_count`, `pickup_eligible_count` | Recorded, Pickup Eligible | 41.169.681 / 48.722.577 / 89.892.258 |
| `valid_trip_count` | Valid | 39.709.885 / 44.176.450 / 83.886.335 |
| `revenue_eligible_count` | Revenue Eligible | 39.807.085 / 45.078.789 / 84.885.874 |
| `passenger_eligible_count` | Passenger Eligible | 35.630.232 / 35.079.233 / 70.709.465 |
| `speed_eligible_count` | Speed Eligible | 39.524.156 / 43.837.907 / 83.362.063 |
| `tip_eligible_count` | Tip Eligible | 30.186.249 / 30.337.849 / 60.524.098 |
| `dropoff_eligible_count` | Drop-off Eligible | 41.156.171 / 48.176.273 / 89.332.444 |

13 cờ: `is_flex_fare` (TV13), `is_cbd_applicable` (TV17), `is_pickup_mappable`, `is_dropoff_mappable` (TV15), `is_negative_fare`, `is_negative_total` (TV05), `is_invalid_duration` (TV10), `is_distance_outlier` (TV09), `is_speed_outlier` (TV10), `is_passenger_unknown` (TV12), `is_total_inconsistent` (TV08), `is_fee_component_missing` (TV13, A16), `is_suspected_duplicate` (TV02). Đếm từng cờ theo tháng và Vendor: `olap.agg_quality_monthly`.

## 4. Kiểm thử

Thực hiện trong pipeline Mage (`run_dbt_dds` và `test_olap`), kết quả mỗi test ghi vào `audit.test_log` (cột `suite`).

| Bộ | Mức | Nội dung | Kết quả trên 24 tháng |
|---|---|---|---|
| `STRUCTURE` | error | Khóa duy nhất và not null; khóa ngoại của Fact tới dimension; số dòng dimension; ràng buộc từng dòng của Fact (cột đếm không NULL, `pickup_eligible_count = recorded_trip_count`, Passenger/Speed/Tip Eligible ≤ Valid, `quality_issue_count` bằng tổng các cờ loại Lỗi). Chạy trong `run_dbt_dds` | 92/92 đạt |
| `OLAP` | error | Schema `olap`: grain của `agg_*` và `cube_*`, khóa không NULL, khóa ngoại tới dimension, giờ 0–23, nhãn `date_level`/`geo_level`, `olap_manifest`; singular test `agg_reconciliation` (tổng mỗi `agg_*` bằng Fact) và `cube_reconciliation` (mỗi grouping set của cube cộng lại bằng Fact). Chạy trong block `test_olap`, lỗi thì không xuất parquet | 60/60 đạt |
| `ACCEPTANCE` | warn | `tests/acceptance_profiling.sql` đối soát số liệu profiling của báo cáo với staging và Fact, kết quả chi tiết ở `audit.acceptance_check`. Chỉ chạy một lần khi nạp đủ 24 tháng (`run_acceptance=true`) | 6 lệch, đều do 64 dòng TV03/TV01; xem `docs/nghiem-thu-24-thang.md` |

Test Python (Mage): `python -m unittest discover -s taxi_etl/tests` trong container.

## 5. Truy vấn tự kiểm tra (chạy trong container, chỉ đọc; đủ bộ ở `sql/check_quality.sql`)

```sql
-- Staging = Fact + TV03 + TV01
select (select count(*) from staging.yellow_trips) as staging,
       (select count(*) from dwh.fact_taxi_trip) as fact,
       (select count(*) from audit.duplicate_log) as tv01;

-- Cột đếm không NULL (phải ra 0)
select count(*) from dwh.fact_taxi_trip
where passenger_eligible_count is null or speed_eligible_count is null or tip_eligible_count is null
   or revenue_eligible_count is null or valid_trip_count is null;

-- Kết quả nghiệm thu
select code, description, expected, actual_staging, actual_fact, status, explanation
from audit.acceptance_check where status <> 'OK' order by code;
```

## 6. Dữ liệu bản đồ

`build_location_geometry` đọc `taxi_zones.zip`, đổi EPSG:2263 sang EPSG:4326, ghi `dwh.dim_location_geometry` (WKT, 263 zone) và `data/export_parquet/taxi_zones.topojson`. Zone 264 và 265 không có hình (TV15); chúng được báo cáo riêng là "ngoài bản đồ".
