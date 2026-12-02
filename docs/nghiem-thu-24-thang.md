# Nghiệm thu lần chạy 24 tháng (GĐ4)

Ngày chạy 02/12/2026, rule_version = 1, 24 file `yellow_tripdata_2024-01` … `2025-12`. Số liệu lấy từ `warehouse/taxi_24m.duckdb` (bảng `audit.acceptance_check`, `audit.test_log`).

## 1. Cách chạy

- Pipeline Mage `nyc_taxi_etl_pipeline` (`fetch_reference_files` → `ingest_parquet` → `build_location_geometry` → `run_dbt_dds`), chạy nền trong container `taxi-mage`, biến `run_acceptance=true`, log `tmp/run_24m.log`.
- Cấu hình: DuckDB 2.0.1 (dbt-duckdb 1.11.1, dbt 1.10.23), `memory_limit` 3GB, `threads` 2, dbt 2 luồng, thư mục spill `tmp/spill_24m` (ổ `/mnt/extra`). File mới, không đụng `warehouse/taxi.duckdb` cũ.
- Máy 7,6 GB RAM, khả dụng khoảng 0,8–1,3 GB trong lúc chạy. Không có lỗi hết bộ nhớ, không phải chạy lại.

## 2. Thời gian chạy

| Bước | Giờ (UTC) | Thời lượng |
|---|---|---|
| fetch_reference_files, ingest_parquet (24 file), build_location_geometry | 10:21:49 – 10:26:55 | ~5 phút |
| dbt seed (4 seed) + run (4 bảng, 1 view: dim_date, dim_time, dim_trip_profile, int_trip_derived, duplicate_log…) | 10:26:55 – 10:30:07 | ~3 phút |
| Fact `fact_taxi_trip`, 24 lượt dbt run theo `source_file_id` | 10:30:15 – 11:31:29 | ~61 phút (1,8 – 3,2 phút mỗi tháng) |
| dbt test cấu trúc (92 test) | 11:31:29 – 11:32:06 | 26 giây |
| Dựng `audit.acceptance_check` và test nghiệm thu | 11:32:06 – 11:33:04 | ~1 phút |
| **Tổng** | **10:21:49 – 11:33:26** | **1 giờ 11 phút 37 giây** |

Fact là bước chậm nhất vì nạp từng tháng với bộ nhớ 3 GB.

## 3. Kết quả test

| Bộ | Mức | Kết quả |
|---|---|---|
| Cấu trúc (92 test: khóa, not_null, quan hệ, giá trị chấp nhận, cột đếm) | error | **92/92 đạt**, 0 cảnh báo, 0 lỗi |
| Nghiệm thu `acceptance_profiling` | warn | 1 cảnh báo, 6 dòng lệch (mục 4), tất cả đã giải thích |

Cả hai bộ ghi vào `audit.test_log` (suite `STRUCTURE`: 92 dòng, `ACCEPTANCE`: 1 dòng), batch `LOAD_20261202_102157`. Lần chạy `audit.etl_run` ghi SUCCESS.

## 4. Bảng nghiệm thu

Kỳ vọng lấy từ báo cáo (`docs/bao-cao-thiet-ke-dds.md`). Số trong báo cáo mục 3.2 đo trên dữ liệu thô nên so với cột "staging"; số mục 4.4, 4.5 đo trên Fact.

### 4.1 Số dòng và khử trùng

| Mã | Chỉ tiêu | Kỳ vọng | Thực tế | Giải thích |
|---|---|---|---|---|
| N01 | Staging | 89.892.322 | 89.892.322 | Khớp |
| N02 | Fact | 89.892.258 | 89.892.258 | Khớp: 89.892.322 − 59 (TV03) − 5 (TV01) |
| N03 | Giờ đón ngoài 2024–2025 (TV03) | 59 | 59 | Khớp |
| N04 | Dòng trùng toàn bộ bị loại (TV01) | 5 | 5 | Khớp |
| N05 | Dòng gắn is_suspected_duplicate (TV02) | 22 | 22 | Khớp |
| N06 | Nhóm trùng 7 cột (TV02) | 11 | 11 | Khớp |

### 4.2 Chênh lệch tiền (TV08)

| Mã | Chỉ tiêu | Kỳ vọng | Thực tế | Giải thích |
|---|---|---|---|---|
| T01 | amount_residual ≠ 0 | 28.849.324 | 28.849.324 | Khớp |
| T02 | \|residual\| > 0,01 | 28.848.620 | 28.848.620 | Khớp |
| T03 | \|residual\| = 0,01 | 704 | 704 | Khớp |
| T04 | is_total_inconsistent = 1 | 15.497.906 | 15.497.906 | Khớp |
| T05 | residual ≠ 0, không Flex | 15.498.166 | 15.498.166 | Khớp |
| T06 | residual ≠ 0, Flex | 13.351.158 | 13.351.158 | Khớp |

### 4.3 Số liệu profiling (báo cáo mục 3.2)

| Mã | Chỉ tiêu | Kỳ vọng | Staging | Fact | Giải thích |
|---|---|---|---|---|---|
| P01 | fare_amount âm | 3.579.644 | 3.579.644 | 3.579.643 | Báo cáo đo trên dữ liệu thô. Lệch −1 do 1 dòng nằm trong 64 dòng bị loại (TV03/TV01) |
| P02 | Quãng đường ≤ 0 | 2.179.263 | 2.179.263 | 2.179.260 | Lệch −3, cùng nguyên nhân |
| P03 | Quãng đường ≤ 0 và total > 0 | 2.049.664 | 2.049.664 | 2.049.661 | Lệch −3, cùng nguyên nhân |
| P04 | Quãng đường > 100 dặm | 4.483 | 4.483 | 4.483 | Khớp (64 dòng bị loại không có dòng nào) |
| P05 | Tốc độ > 80 mph | 26.945 | 26.945 | 26.943 | Lệch −2, cùng nguyên nhân |
| P06 | Giờ trả trước giờ đón | 3.810 | 3.810 | 3.810 | Khớp |
| P07 | Lượt đón ở zone 264/265 | 249.244 | 249.244 | 249.244 | Khớp |
| P08 | Lượt trả ở zone 264/265 | 694.524 | 694.524 | 694.519 | Lệch −5, cùng nguyên nhân |
| P09 | Flex Fare (payment_type = 0) | 15.703.126 | 15.703.126 | 15.703.126 | Khớp |
| P10 | 5 cột trống đồng loạt | 15.703.126 | 15.703.126 | – | Khớp (chỉ đo ở staging) |
| P11 | Số khách trống, 0 hoặc > 6 | 16.364.972 | 16.364.972 | 16.364.972 | Khớp |
| P12 | RatecodeID 99 | 1.271.371 | 1.271.371 | 1.271.371 | Khớp |
| P13 | Payment Type 5 | 7 | 7 | 7 | Khớp |

Kiểm chứng nguyên nhân: đo trực tiếp trên 64 dòng không vào Fact (59 ngoài kỳ + 5 TV01) cho ra fare âm = 1, quãng đường ≤ 0 = 3 (cả 3 có total > 0), tốc độ > 80 = 2, trả ở zone 264/265 = 5, quãng đường > 100 = 0. Khớp đúng từng số lệch ở bảng trên.

### 4.4 Doanh thu với quãng đường ≤ 0 (báo cáo mục 2.2)

| Mã | Chỉ tiêu | Kỳ vọng | Thực tế (Fact) | Giải thích |
|---|---|---|---|---|
| R01 | Dòng Revenue Eligible có quãng đường ≤ 0 | 1.705.185 | 1.705.182 | Số báo cáo đo trên dữ liệu thô; 64 dòng bị loại chứa 3 dòng như vậy (1.705.182 + 3 = 1.705.185). Bảng `audit.acceptance_check` ghi "Chưa giải thích" vì chỉ so Fact, không đo staging cho mã này. Đã sửa báo cáo mục 2.2 |
| R02 | Tổng total_amount của các dòng đó (triệu USD) | 58,58 | 58,58 | Khớp |

Kết luận: 6 chỉ tiêu cảnh báo (P01, P02, P03, P05, P08, R01) đều do 64 dòng bị loại; không có số nào lệch ngoài nguyên nhân này. Mọi chỉ tiêu về Fact (N, T) khớp tuyệt đối.

## 5. Số dòng các tập KPI (mục 4.6 báo cáo)

Theo năm của giờ đón.

| Tập | 2024 | 2025 | Tổng |
|---|---:|---:|---:|
| Recorded | 41.169.681 | 48.722.577 | 89.892.258 |
| Valid | 39.709.885 | 44.176.450 | 83.886.335 |
| Revenue Eligible | 39.807.085 | 45.078.789 | 84.885.874 |
| Passenger Eligible | 35.630.232 | 35.079.233 | 70.709.465 |
| Speed Eligible | 39.524.156 | 43.837.907 | 83.362.063 |
| Tip Eligible | 30.186.249 | 30.337.849 | 60.524.098 |
| Pickup Eligible | 41.169.681 | 48.722.577 | 89.892.258 |
| Drop-off Eligible | 41.156.171 | 48.176.273 | 89.332.444 |
| Spatial, lượt đón | 41.023.480 | 48.619.534 | 89.643.014 |
| Spatial, lượt trả | 40.796.228 | 47.860.471 | 88.656.699 |

Kiểm tra: không dòng nào có `recorded_trip_count` ≠ 1 và không cột đếm nào NULL (lỗi `passenger_eligible_count` đã sửa). Giờ đón nhỏ nhất 2024-01-01 00:00:00, lớn nhất 2025-12-31 23:59:59.

## 6. Dung lượng

File `warehouse/taxi_24m.duckdb`: 10,1 GiB (10,89 GB). Dung lượng từng bảng tính theo số khối dữ liệu riêng (khối 256 KB):

| Bảng | Số dòng | Dung lượng |
|---|---:|---:|
| dwh.fact_taxi_trip | 89.892.258 | 6.404 MB (6,25 GiB), ~75 B/dòng |
| staging.yellow_trips | 89.892.322 | 3.958 MB (3,87 GiB), ~46 B/dòng |
| dwh.dim_location_geometry | 263 | 0,5 MB |
| Mỗi bảng dim còn lại, mỗi bảng audit | – | 0,2 – 0,5 MB |

Tổng Fact + staging chiếm gần như toàn bộ file. Thư mục spill `tmp/spill_24m` đạt đỉnh khoảng 3 GB và được dọn sau khi chạy.

## 7. Đối chiếu với bản cũ của main (P3)

Nguồn: `docs/doi-chieu-main.csv` (số của Fact cũ: 84.419.375 dòng). Script `scripts/reconcile_main.py`, kết quả chi tiết từng tháng × vendor ở `docs/doi-chieu-ket-qua.csv`.

**Phương pháp.** Đếm trên `fact_taxi_trip` mới các dòng thỏa đúng điều kiện lọc cũ của main (`mage_taxi/transformers/clean_stage.py`): giữ dòng đầu của khóa 7 cột (vendor, giờ đón, giờ trả, zone đón, zone trả, fare, total, thứ tự `source_file_id`, `source_row_number`), quãng đường > 0, fare ≥ 0, total > 0, giờ trả ≥ giờ đón, thời lượng ≤ 86.400 giây, giờ đón trong 2024–2025.

| Chỉ tiêu | Cũ | Mới (điều kiện cũ) | Chênh |
|---|---:|---:|---:|
| Số dòng | 84.419.375 | 84.419.375 | 0 |
| Cặp tháng × vendor lệch số chuyến | – | 0 / 82 | 0 |
| Cặp tháng × vendor lệch tổng total_amount quá 0,01 | – | 0 / 82 | 0 |

Kết luận: Fact mới chứa trọn tập dòng của Fact cũ. Phần Fact mới nhiều hơn (89.892.258 − 84.419.375 = 5.472.883 dòng) là các dòng mà bản cũ loại bỏ còn bản mới giữ lại và gắn cờ (quãng đường ≤ 0, fare âm, total ≤ 0, giờ trả trước giờ đón, thời lượng > 24 giờ, trùng 7 cột), đúng theo mục 3.3 của báo cáo. Hai dim khác bản cũ đúng một dòng: `dim_date` 733 so với 732 và `dim_time` 1.441 so với 1.440, vì bản mới thêm dòng khóa 0 "Missing" (A18).

**Chênh 4.096 trong phép tính 89.892.322 − 5.468.851 = 84.423.471 so với 84.419.375.** Số 5.468.851 chỉ đếm lỗi quãng đường hoặc tiền (TV04). Bản cũ còn loại thêm bốn nhóm dòng không nằm trong TV04. Đo trên staging:

| Nhóm bị loại thêm (thuộc tập "không lỗi TV04") | Số dòng |
|---|---:|
| Giờ trả trước giờ đón | 3.624 |
| Thời lượng > 86.400 giây (và giờ trả không trước giờ đón) | 403 |
| Giờ đón ngoài 2024–2025 (TV03) | 58 |
| Trùng khóa 7 cột (`rn > 1`, không lỗi TV04 và qua các điều kiện còn lại) | 11 |
| **Cộng** | **4.096** |

Kiểm tra: 84.423.471 − 3.624 − 403 − 58 = 84.419.386 dòng thỏa mọi điều kiện trừ `rn`; trừ tiếp 11 dòng trùng cho ra đúng 84.419.375. Trong 59 dòng TV03, 58 dòng không lỗi TV04, dòng còn lại đã nằm trong 5.468.851. Trong 3.810 dòng giờ trả trước giờ đón, 3.624 dòng không lỗi TV04, 186 dòng còn lại đã nằm trong 5.468.851.

## 8. Schema olap và xuất parquet (GĐ5, OLAP + export)

Schema `olap` do 9 khối DBT của Mage dựng (mỗi model một khối, mục 7.1 và A21 của báo cáo), kiểm thử bằng block `test_olap`, rồi block `export_parquet` xuất parquet. Chạy bằng trigger `@once` (`run_once_olap_export_v2`), lần chạy 12:19:16 – 12:28:26 UTC, **9 phút 10 giây**, cả 15 khối thành công, Fact không bị nạp lại (89.892.258 dòng).

| Bảng | Grain | Số dòng | Parquet |
|---|---|---:|---:|
| agg_pickup_daily | ngày đón × zone đón × Vendor × Payment × Rate Code | 1.465.096 | 62,75 MB |
| agg_pickup_hourly | ngày đón × giờ đón × zone đón × Vendor | 4.128.824 | 41,93 MB |
| agg_dropoff_hourly | ngày trả × giờ trả × zone trả | 3.134.080 | 13,30 MB |
| agg_od_monthly | tháng × zone đón × zone trả | 834.467 | 3,45 MB |
| agg_profile_monthly | tháng × Rate Code × Trip Profile | 4.294 | 0,11 MB |
| agg_quality_monthly | tháng × Vendor | 82 | 0,01 MB |
| cube_revenue | ROLLUP(năm, quý, tháng, ngày) × CUBE(borough, Vendor) | 24.319 | 1,96 MB |
| cube_zone | ROLLUP(nhóm vùng, borough, zone) × ROLLUP(năm, quý, tháng) | 9.561 | 0,90 MB |

Cùng thư mục `data/export_parquet/` (16 file parquet, tổng 124,45 MB) có 7 dimension (`dim_date`, `dim_time`, `dim_location`, `dim_vendor`, `dim_rate_code`, `dim_payment_type`, `dim_trip_profile`) và `dim_location_geometry` (4 cột, không có WKT), cộng `taxi_zones.topojson` (0,65 MB). Fact không xuất.

- **Test:** 60 test của schema `olap` (suite `OLAP` trong `audit.test_log`) đạt, gồm đối soát tổng mỗi `agg_*` và mỗi grouping set của cube với Fact. Test cấu trúc của schema `dwh` còn 92 (đạt).
- **Kiểu dữ liệu:** parquet chỉ có BIGINT, INTEGER, DECIMAL(18,2), DOUBLE, VARCHAR và kiểu ngày giờ; không có HUGEINT (Power BI không đọc được).
- **Kiểm chéo:** dòng tổng của `cube_revenue` (mọi mức `ALL`) có 89.892.258 chuyến và doanh thu 2.449.337.778,14 USD, bằng tổng Fact; doanh thu mỗi chuyến và tốc độ trung bình theo tháng tính từ `agg_pickup_daily` khớp tính trực tiếp từ Fact.
- **Test Python:** 18 test đạt (`python -m unittest discover -s taxi_etl/tests`).
- File DuckDB: 10,9 GiB sau khi thêm schema `olap`.
- **Phát hiện khi chạy bằng scheduler:** `mage run` ở dòng lệnh mặc định bỏ qua hàm `@test` của khối, còn scheduler thì chạy. Bài test của `fetch_reference_files` giả định đầu vào là cả list nên lỗi lần chạy đầu; đã sửa (Mage giải list thành từng đối số).
