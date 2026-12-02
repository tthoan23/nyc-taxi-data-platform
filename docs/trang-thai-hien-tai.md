# Trạng thái hiện tại (kiểm kê 02/12/2026, chỉ đọc)

> Bản chụp trước lần chạy 24 tháng. Kết quả chạy, nghiệm thu và đối chiếu bản cũ: xem `docs/nghiem-thu-24-thang.md`.

Worktree `~/Documents/02-Du-an/nyc-taxi-merge`, nhánh `t2-merge-main`. Container `bi_mage_hoc` đang chạy, không dừng. Số liệu mục 3 và 5 lấy từ DB thử 2 tháng `tmp/gd4/taxi.duckdb` (mở chỉ đọc), vì DB chính chưa có bảng.

## 1. Git
- Nhánh: `t2-merge-main`. Commit mới nhất: `94c7c72` feat(stage3): fact_taxi_trip incremental by source_file_id with 13 flags, 8 KPI counts, DECIMAL(18,2).
- Chưa push: không có (nhánh bằng `origin/t2-merge-main`).
- Chưa commit (GĐ4 dở dang): 7 file sửa (`sql/00_schemas_audit.sql`, `models/dwh/schema.yml` +150 dòng, `models/staging/sources.yml`, `profiles.yml`, `seeds/schema.yml`, `custom/ingest_parquet.py`, `custom/run_dbt_dds.py`), 3 mục mới (`macros/generic_tests.sql`, `models/acceptance/`, `tests/`).

## 2. GĐ4
- Lần chạy 24 tháng: **chưa chạy**. Chưa có thời gian chạy. `warehouse/taxi.duckdb` chỉ 12 KB, không có bảng.
- Kết quả test duy nhất là lần thử 2 tháng (`target/run_results.json`, 02/12 03:51 UTC, 4,7 giây): **92 test, 90 đạt, 2 lỗi, 0 cảnh báo**.
- Test lỗi (cùng một nguyên nhân, đều 264.106 dòng):
  - `expression_is_true_fact_taxi_trip_passenger_eligible_count_valid_trip_count`
  - `not_null_fact_taxi_trip_passenger_eligible_count`
  - Nguyên nhân: `passenger_eligible_count` NULL khi `in_valid` và `passenger_count` NULL. Cách sửa dự kiến: bọc `in_passenger`, `in_speed`, `in_tip` bằng `coalesce(..., false)` trong `fact_taxi_trip.sql`, **chưa áp dụng**.
- Bộ nghiệm thu: `models/acceptance/acceptance_check.sql` và `tests/acceptance_profiling.sql` đã viết, **chưa chạy trên 24 tháng**, nên bảng "chỉ tiêu / kỳ vọng / thực tế" chưa có số thực tế.

| Chỉ tiêu | Kỳ vọng (24 tháng) | Thực tế | Giải thích |
|---|---|---|---|
| Staging | 89.892.322 | chưa chạy | (2 tháng thử: 5.972.150) |
| Fact | 89.892.258 (trừ 59 TV03, 5 TV01) | chưa chạy | (2 tháng thử: 5.972.132) |
| TV02 | 11 nhóm / 22 dòng | chưa chạy | |
| amount_residual ≠ 0 | 28.849.324 | chưa chạy | |
| \|residual\| > 0,01 | 28.848.620 | chưa chạy | |
| is_total_inconsistent = 1 | 15.497.906 | chưa chạy | |
| Dim | 733 / 1.441 / 266 / 5 / 8 / 8 / 73 (+263 geometry) | đạt ở DB thử | cùng số dòng |

- `docs/doi-chieu-main.csv` (265 dòng: 13 `table_rows`, 88 `raw_by_month_vendor`, 164 `fact_by_month_vendor`) là số của bản cũ để so. Bước đối chiếu **chưa làm** vì chưa có số mới.
- Chênh 4.096 dòng: **không có giải thích trong repo** (không thấy trong docs, CLAUDE.md, code). Cần bạn cho biết nó ở chỉ tiêu nào.

## 3. Warehouse
- File chính: `warehouse/taxi.duckdb`, 12 KB, rỗng. DB thử: `tmp/gd4/taxi.duckdb` và `tmp/gd1/taxi.duckdb`, mỗi file 935 MB; `tmp/gd2/taxi.duckdb` 3 MB. Thư mục `tmp/` tổng 1,8 GB.
- DuckDB: container `taxi_bi_mage` dùng 2.0.1; container `bi_mage_hoc` (đang chạy) dùng 1.0.0; host không cài.
- Bảng (DB thử 2 tháng). Dung lượng từng bảng chưa đo, ước tính theo ~73 B/dòng cho Fact và ~42 B/dòng cho staging (Fact ≈ 0,44 GB, staging ≈ 0,25 GB).

| Schema | Bảng (số dòng) |
|---|---|
| staging | yellow_trips (5.972.150), taxi_zone_lookup (265) |
| intermediate | int_trip_derived (view) |
| dwh | fact_taxi_trip (5.972.132), dim_date 733, dim_time 1.441, dim_location 266, dim_location_geometry 263, dim_vendor 5, dim_rate_code 8, dim_payment_type 8, dim_trip_profile 73 |
| audit | data_profile 8, duplicate_log 1, etl_batch 9, etl_metadata 2, etl_run 9, etl_step_log 27, reference_file 2, source_manifest 12, test_log 0 |

## 4. dbt
- `dbt_project.yml`: project/profile `dbt_taxi`; `model-paths` models, `seed-paths` seeds, `test-paths` tests, `macro-paths` macros. Vars: `rule_version: 1`, `period_start: 2024-01-01`, `period_end: 2026-01-01`.
  - Seeds → schema `dwh`, `column_types` khai báo cho 4 dim.
  - Models: `intermediate` = table, schema `intermediate`; `dwh` = table, schema `dwh` (Fact tự khai báo incremental).
- `profiles.yml`: target `dev`, type duckdb, path `DUCKDB_PATH`, `threads: 4`, `temp_directory` qua `config_options` (`DUCKDB_TEMP_DIR`), `memory_limit` mặc định 3GB, `preserve_insertion_order: false`. Không có thông tin nhạy cảm.
- Cây thư mục:
  - `models/`: `acceptance/acceptance_check.sql`; `dwh/` dim_date, dim_time, dim_trip_profile, fact_taxi_trip, schema.yml; `intermediate/` duplicate_log, int_trip_derived; `staging/sources.yml`.
  - `seeds/`: dim_location, dim_payment_type, dim_rate_code, dim_vendor (csv) và schema.yml.
  - `snapshots/`: không có. `tests/`: acceptance_profiling.sql.
  - `macros/`: generate_schema_name, generic_tests, reconcile_suspected_duplicates, trip_key.
- Model `agg_*` hoặc `olap`: **chưa có**. Báo cáo mục 7.1 chốt 6 bảng, grain dự kiến:
  - agg_pickup_daily: ngày đón × zone đón × Vendor × Payment × Rate Code
  - agg_pickup_hourly: ngày đón × giờ đón × zone đón × Vendor
  - agg_dropoff_hourly: ngày trả × giờ trả × zone trả
  - agg_od_monthly: tháng × zone đón × zone trả
  - agg_profile_monthly: tháng × Rate Code × Trip Profile
  - agg_quality_monthly: tháng × Vendor (đếm từng cờ)

## 5. Fact `fact_taxi_trip` (59 cột, theo nhóm mục 6.2)
| Nhóm | Cột (kiểu) |
|---|---|
| Khóa | trip_key BIGINT; pickup/dropoff_date_key, pickup/dropoff_time_key BIGINT; pickup/dropoff_location_key, vendor_key, rate_code_key, payment_type_key, trip_profile_key INTEGER (10 khóa ngoại) |
| Thời điểm | pickup_ts, dropoff_ts TIMESTAMP |
| Truy vết | source_file_id INTEGER, source_row_number BIGINT, record_hash VARCHAR, source_batch_id VARCHAR, rule_version INTEGER, dw_created_at, dw_updated_at TIMESTAMP |
| Vận tải | trip_distance DOUBLE, passenger_count INTEGER, trip_duration_seconds BIGINT, trip_speed_mph DOUBLE |
| Tiền | 12 cột DECIMAL(18,2): fare_amount … total_amount, known_component_sum, amount_residual; tip_percentage DOUBLE |
| Cột đếm | recorded_trip_count, valid_trip_count, revenue/passenger/speed/tip/pickup/dropoff_eligible_count (TINYINT) |
| Cờ chất lượng | 13 cờ BOOLEAN (is_flex_fare … is_suspected_duplicate) và quality_issue_count TINYINT |

## 6. Mage
- Pipeline `ingest_taxi` (python): `fetch_reference_files` (custom, không upstream) → `ingest_parquet` (custom).
- Pipeline `nyc_taxi_etl_pipeline` (python): `fetch_reference_files` → `ingest_parquet` → `build_location_geometry` → `run_dbt_dds` (tất cả custom).
- dbt được gọi bằng **custom block chạy CLI** (`run_dbt_dds.py` gọi `dbt seed`, `run`, `test` bằng subprocess), không dùng DBT block của Mage. Trigger: **chưa có**.
- Test Python: `test_fetch.py`, `test_record_hash.py`, `test_run_dbt.py` (lần trước 14 test đạt).

## 7. Export
- `data/export_parquet/`: chỉ có `taxi_zones.topojson` (652.705 B). Chưa có file parquet và **chưa có block export parquet**.

## 8. Môi trường
- `/mnt/extra`: 98 GB, dùng 65 GB, trống 29 GB. `/mnt/windows`: không được mount (df không hiện). Ổ gốc `/`: trống 7,3 GB.
- RAM: tổng 7,6 GiB, đã dùng 6,6 GiB, trống 749 MiB, khả dụng ~1,0 GiB (khá chật).
- Container đang chạy: `bi_mage_hoc` (cổng Mage 6790 trên host → 6789 trong container). Không có container nào khác.

## 9. Báo cáo (`docs/bao-cao-thiet-ke-dds.md`)
- Phụ lục A: 18 mục được chốt (A1, A3, A5–A20), rule_version = 1:
  - A1 9 khoản thành phần; A3 cảnh báo >500 USD bằng truy vấn; A5 cbd NULL năm 2024; A6 source_file_id = YYYYMM, lookup = 0; A7 record_hash md5_number 20 cột, NULL = "~"; A8 trip_key = file_id × 10^8 + row; A9 TV01/TV02 khi nạp theo tháng
  - A10 Revenue Eligible loại mã 3, 4; A11 drop-off sau giờ đón; A12 hình học dạng WKT; A13 cột thứ tự sắp xếp; A14 6 bảng agg_*; A15 tip_percentage; A16 is_fee_component_missing
  - A17 trip_speed_mph; A18 khóa 0 Missing; A19 Fact nạp incremental theo source_file_id; A20 record_hash trong Fact là hex 32 ký tự
- Việc đã hứa mà chưa làm: 6 bảng `agg_*` (mục 7.1), export parquet ra `data/export_parquet`, lần chạy 24 tháng và nghiệm thu, sửa lỗi `passenger_eligible_count`, cập nhật README và `quy-tac-chat-luong.md`. Báo cáo ghi 10 khóa ngoại, bạn nói 11 (chưa chốt).

## 10. Rủi ro và vấn đề còn mở
- Lỗi thật ở GĐ3: `passenger_eligible_count` NULL ở 264.106 dòng (2 tháng), 24 tháng sẽ nhiều hơn; chưa sửa.
- RAM trống chỉ ~1 GiB: chạy 24 tháng (Fact ~6,6 GB, spill) cần dừng `bi_mage_hoc` trước và để spill ở `tmp/` (ổ `/mnt/extra` trống 29 GB).
- Thay đổi GĐ4 chưa commit nằm trong worktree này, trong khi worktree đang được coi là đáp án chỉ đọc; cần quyết định có commit hay bỏ.
- Số khóa ngoại (10 hay 11) và chênh 4.096 dòng chưa được giải thích.
- `bi_mage_hoc` dùng DuckDB 1.0.0, còn image `taxi_bi_mage` dùng 2.0.1: file DuckDB có thể không mở chéo được giữa hai bản.
