# Báo cáo giai đoạn ETL, OLAP và Kết quả 24 tháng (nối tiếp `docs/bao-cao.md`)

Tài liệu này tiếp nối Chương 1–7 của [docs/bao-cao.md](bao-cao.md), trình bày thiết kế và triển khai thực tế của pipeline ETL, bộ kiểm thử & phục hồi lỗi, tầng OLAP, và kết quả nạp toàn bộ 24 tháng (01/2024–12/2025) trên kho `warehouse/taxi_t3.duckdb`.

---

# **8 Thiết kế và triển khai Pipeline ETL**

## **8.1 Luồng điều phối trên Mage (`nyc_taxi_etl_pipeline`)**

Pipeline chạy trong container `taxi-mage-t3` (giới hạn DuckDB `memory_limit = 2GB`, `threads = 2`, `temp_directory = /home/src/tmp`), gồm 15 block theo đúng thứ tự:

```
init_duckdb → get_lset_cet → taxi_parquet, taxi_zone_csv, taxi_zone_shape → duckdbloader
→ clean_stage → dbt_seed → dim_date → dim_time → dim_trip_profile → dim_location
→ dim_location_geometry → fact_taxi_trip → cube_taxi_trip → export_parquet → ket_thuc_batch
```

- **Ba block đọc nguồn chạy song song** (`taxi_parquet`, `taxi_zone_csv`, `taxi_zone_shape`) vì không mở kết nối DuckDB (`get_lset_cet` đọc sẵn metadata và SHA-256 truyền xuống).
- **Mọi block ghi DuckDB chạy nối tiếp** vì DuckDB chỉ cho một tiến trình ghi tại một thời điểm.
- `taxi_parquet` chỉ trả về danh sách đường dẫn file; dữ liệu chuyến đi do `duckdbloader` đọc luồng thẳng từ Parquet qua `read_parquet()`, không đi qua pandas.
- `fact_taxi_trip` và `cube_taxi_trip` dùng block dbt dạng YAML (`--select ...`) để Mage không tự chạy `dbt show --limit -1` nạp hàng chục triệu dòng vào RAM trước block Python kế tiếp.
- Trigger định kỳ `monthly_nyc_taxi_etl` (`triggers.yaml`) chạy theo lịch `@monthly` với `skip_if_previous_running: true`.

## **8.2 Năm schema trong DuckDB và hệ thống Metadata / Audit**

| Schema | Vai trò | Các bảng chính |
|---|---|---|
| `stage` | Dữ liệu thô và bản sạch của batch hiện tại | `yellow_trip` (đủ mọi file đã nạp), `taxi_zone`, `taxi_zone_shape`, `clean_trip` (chỉ các file của lần chạy) |
| `dds` | Kho dữ liệu Star Schema | `fact_taxi_trip` (59 cột), 7 dimension (`dim_date`, `dim_time`, `dim_location`, `dim_vendor`, `dim_rate_code`, `dim_payment_type`, `dim_trip_profile`), `dim_location_geometry` |
| `olap` | Bảng tổng hợp đa chiều cho BI | `cube_taxi_trip` |
| `etl` | Checkpoint nạp tăng dần | `metadata (source_name, lset, cet)` |
| `audit` | Nhật ký kiểm toán và truy vết | `etl_batch`, `etl_step_log`, `source_manifest` (append-only, có `source_file_id`), `test_log`, `duplicate_log` |

## **8.3 Cơ chế Incremental bằng `LSET` / `CET` và xử lý biên**

- **Mốc dữ liệu (`LSET`, `CET`)**: `LSET` là cuối tháng của file mới nhất đã nạp **thành công** (khởi tạo `1990-01-01 00:00:00`), không dùng thời gian đồng hồ hiện tại để tránh bỏ sót dữ liệu lịch sử hoặc file công bố trễ.
- **Giới hạn mỗi batch**: `taxi_parquet` chọn tối đa **2 file/lần chạy** (`MAX_FILES_PER_RUN`, mặc định `2`), ưu tiên file cũ bị đăng lại hoặc đến muộn (`name not in manifest` hoặc đổi SHA-256) rồi tới file tháng mới (`month_end > lset`), giữ mỗi batch dưới ~150 MB để an toàn với 2 GB RAM (chi tiết tại [docs/quyet-dinh.md](quyet-dinh.md)).
- **Kiểm tra schema & nạp an toàn**: `duckdbloader` kiểm tra đủ 19 cột bắt buộc trước khi nạp (file 2024 thiếu `cbd_congestion_fee` được điền `NULL`, TV17), bọc từng file trong 1 transaction `DELETE theo source_file_id → INSERT → ghi source_manifest (append-only) & etl_step_log → COMMIT`, rồi mới cập nhật `CET` sau khi vòng nạp kết thúc.
- **Làm sạch 3 bước (`sql/clean_stage.sql`)**: (1) Khử trùng TV01 (ghi bản dư vào `audit.duplicate_log`) và gắn cờ TV02; (2) Lọc kỳ 2024–2025 (TV03), ép tiền `DECIMAL(18,2)`, tính thời lượng, tốc độ (`60 ≤ D ≤ 86.400`, `d ≥ 0,1`), tip %, `known_component_sum`, `amount_residual`; (3) Gắn 4 cờ mô tả, 9 cờ lỗi, `quality_issue_count`, 8 cột đếm `0/1` và 3 nhóm Trip Profile.
- **Nạp DDS**: 3 dimension mã cố định nạp từ seed (`dbt_seed`), 3 dimension tĩnh (`dim_date`, `dim_time`, `dim_trip_profile`) dựng lại mỗi lần (`table`), `dim_location` và `dim_location_geometry` dùng SCD Type 1 (`incremental` theo `location_key`), `fact_taxi_trip` dùng `delete+insert` theo `source_file_id` và `LEFT JOIN + COALESCE(..., 0)` cho toàn bộ 7 dimension.
- **Checkpoint cuối pipeline**: `ket_thuc_batch` chạy toàn bộ `dbt test`, ghi `audit.test_log`, chỉ chuyển batch sang `SUCCESS` và gán `LSET = greatest(LSET, CET)` khi tất cả test đạt.
- **Hướng mở rộng hệ thống lớn (ngoài phạm vi đồ án)**: File-level State Machine (`DISCOVERED → STAGED → LOADED_DDS → VERIFIED`), immutable raw storage theo checksum và Stage-then-Swap / Iceberg Time Travel (chi tiết tại [docs/gop-y-cai-tien-thiet-ke.md](gop-y-cai-tien-thiet-ke.md)).

---

# **9 Kiểm thử dữ liệu, phục hồi lỗi và Tầng OLAP**

## **9.1 Bộ kiểm thử tự động**

- **Unit test quy tắc nghiệp vụ** (`scripts/test_clean_stage.py`): chạy 6 chuyến mẫu A–F (hợp lệ, quãng đường 0, Flex thiếu phụ phí, Dispute tiền âm, 150 dặm / 1.200 USD, 8 khách / giờ trả trước giờ đón) qua đúng `sql/clean_stage.sql` — đạt 6/6.
- **57 `dbt test` chạy tự động ở `ket_thuc_batch`** (lưu toàn bộ vào `audit.test_log`):
  - `unique` + `not_null` khóa chính trên 7 dimension, `dim_location_geometry` và `fact_taxi_trip.trip_key`.
  - `relationships` + `not_null` trên toàn bộ 10 khóa ngoại của `fact_taxi_trip` và `dim_location_geometry → dim_location`.
  - `accepted_values [0, 1]` + `not_null` trên 8 cột đếm KPI.
  - `fact_reconciliation.sql`: đối soát từng `source_file_id` (`fact == stage − TV01 − TV03`).
  - `olap_cube_reconciliation.sql`: đối soát dòng tổng `olap.cube_taxi_trip == dds.fact_taxi_trip`.

## **9.2 Kết quả thử gây lỗi thật và chạy lại phục hồi (trên bản sao `.duckdb`, `2024-01` + `2024-02`)**

| Điểm gây lỗi | Trạng thái ngay sau lỗi | Sau khi gỡ lỗi & chạy lại |
|---|---|---|
| `duckdbloader` lỗi khi nạp file 2 (`2024-02`) | `stage = 2.964.624` (file 2 rollback sạch), `fact = chưa có`, `LSET = 1990-01-01`, batch `RUNNING` | Batch 1 `FAILED`, batch 2 `SUCCESS`; `stage = 5.972.150`, `fact = 5.972.132`, `LSET = 2024-02-29`, 56/56 test đạt |
| `fact_taxi_trip` lỗi sau khi `stage` xong | `stage = 5.972.150`, `clean = 5.972.132`, `fact = chưa có`, `LSET = 1990-01-01`, batch `RUNNING` | Batch 1 `FAILED`, batch 2 `SUCCESS`; `stage = 5.972.150`, `fact = 5.972.132`, `LSET = 2024-02-29`, 56/56 test đạt |
| Một dbt test lỗi trong `ket_thuc_batch` | `stage = 5.972.150`, `fact = 5.972.132`, `test_log` ghi `1 fail / 56 pass`, batch `FAILED`, `LSET = 1990-01-01` | Batch 2 `SUCCESS` (56 `pass`); `stage = 5.972.150`, `fact = 5.972.132`, `LSET = 2024-02-29` |

## **9.3 Tầng OLAP (`olap.cube_taxi_trip`)**

- Dùng 1 bảng `olap.cube_taxi_trip` với `GROUP BY ROLLUP (calendar_year, quarter_number, month_number), CUBE (borough_name, vendor_label, payment_type_name, rate_code_name)`.
- Chỉ lưu **tử số và mẫu số** (không lưu sẵn tỷ lệ/trung bình để Power BI tính đúng `SUM(tử) / SUM(mẫu)` ở mọi lát cắt).
- Kết quả thực tế trên 24 tháng: **34.387 dòng** (`All`: 1.253, `Year`: 2.307, `Quarter`: 8.283, `Month`: 22.544), xuất ra `data/export_parquet/cube_taxi_trip.parquet` chỉ **2,2 MB**.
- Dòng tổng `(All, ALL, ALL, ALL, ALL)` khớp **100% từng dòng và từng cent** với `dds.fact_taxi_trip` (`olap_cube_reconciliation` PASS).

---

# **10 Kết quả nạp 24 tháng và trả lời BQ01–BQ14**

## **10.1 Đối soát số dòng toàn kho 24 tháng**

| Tầng / Bảng | Số dòng thực tế | Ghi chú đối soát |
|---|---:|---|
| 24 file Parquet (`data/raw/`) | **89.892.322** | 1.452,4 MB (`2024-01` đến `2025-12`) |
| `stage.yellow_trip` | **89.892.322** | Khớp 100% file nguồn |
| Trừ TV01 (`audit.duplicate_log`) | **−5** | Trùng toàn bộ 20 cột trong kỳ |
| Trừ TV03 (ngoài 2024–2025) | **−59** | Giờ đón nằm ngoài `[2024-01-01, 2026-01-01)` |
| **`dds.fact_taxi_trip`** | **89.892.258** | Khớp `89.892.322 − 5 − 59 = 89.892.258` |
| 7 Dimension + Hình học | `733` / `1.441` / `266` / `5` / `8` / `8` / `73` / `263` | Khớp 100% báo cáo mục 4.3 & 5.5 |
| `olap.cube_taxi_trip` | **34.387** | Dòng tổng khớp 100% `fact_taxi_trip` |

## **10.2 Kết quả KPI chính 2024 vs 2025**

| Chỉ tiêu | 2024 | 2025 | Tổng 24 tháng |
|---|---:|---:|---:|
| Số chuyến ghi nhận (Recorded) | 41.169.681 | 48.722.577 | **89.892.258** |
| Số chuyến hợp lệ (Valid) | 39.709.885 | 44.176.450 | **83.886.335** |
| Tổng hành khách (Passenger Eligible) | 48.000.397 | 45.664.145 | **93.664.542** |
| Doanh thu (Revenue Eligible, USD) | 1.145.446.436,05 | 1.303.891.342,09 | **2.449.337.778,14** |
| Doanh thu mỗi chuyến (USD) | 28,7749 | 28,9247 | **28,8545** |
| Tiền âm (Negative Amount, USD) | −17.018.899,63 | −24.809.497,43 | **−41.828.397,06** |
| Tỷ lệ chuyến không hợp lệ (%) | 3,5458% | 9,3306% | **6,6812%** |
| Tỷ lệ Flex Fare (%) | 9,9375% | 23,8327% | **17,4688%** |
| Độ phủ số khách (%) | 89,7264% | 79,4071% | **84,2920%** |

Chi tiết 14 câu trả lời BQ01–BQ14 (kèm phân rã `E_volume`, `E_amount`, tỷ trọng `residual` cho BQ09–BQ10 và đối chiếu với `t2-merge-main`) được ghi đầy đủ tại [docs/tra-loi-nghiep-vu.md](tra-loi-nghiep-vu.md) và mã SQL tại [sql/cau_hoi_nghiep_vu.sql](../sql/cau_hoi_nghiep_vu.sql).
