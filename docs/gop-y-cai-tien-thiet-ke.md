# Góp ý cải tiến thiết kế ETL & Staging

Tài liệu tổng hợp các điểm phát hiện qua phản biện thiết kế hiện tại và phân loại theo **3 mức độ ưu tiên** (giữ nguyên nguyên tắc *"dễ hiểu quan trọng hơn đầy đủ"* — **không triển khai Level 3 / full reproducibility** trong phạm vi đồ án).

---

## Phân loại theo 3 cấp độ

### Level 1 — Essential (Nên hoàn thành)
Đảm bảo ETL chạy lại an toàn, kiểm tra được và khóa nối nhất quán:

| Hạng mục | Trạng thái hiện tại | Góp ý chỉnh sửa gọn |
|---|---|---|
| Idempotent loading | Đã có (`DELETE + INSERT` theo `source_file_id` ở Stage & Fact) | Giữ nguyên |
| Batch management | Đã có (`audit.etl_batch`, tự đóng batch `RUNNING` sót thành `FAILED`) | Giữ nguyên |
| Source manifest | Đã có (`audit.source_manifest`) | Thêm cột **`source_file_id INTEGER`** để nối trực tiếp với `stage.yellow_trip`; đổi `INSERT OR REPLACE` → **`INSERT`** thuần (append-only) |
| Row count validation | Đã có (`fact_reconciliation.sql` trong 56 `dbt test`) | Giữ nguyên |
| Schema validation | Mới kiểm tra riêng `cbd_congestion_fee` | Kiểm tra thêm đủ 19 cột bắt buộc của Parquet trước khi nạp để báo lỗi sớm |
| Error logging | Đã có (`audit.etl_step_log`, `audit.test_log`) | Giữ nguyên |
| Data lineage cơ bản | Đã có (`source_file_id`, `source_row_number`, `source_batch_id`, `record_hash`) | Giữ nguyên |
| `LSET` chỉ cập nhật khi batch xong | Đã có (`ket_thuc_batch.py`) | Chỉ ghi `cet` **sau khi vòng `for` nạp file xong** (tránh `cet` đi trước thực tế khi lỗi giữa chừng); vá `taxi_parquet.py` thành `name not in manifest or checksum != manifest[name]` để không bỏ sót file đến sai thứ tự |

### Level 2 — Recommended (Nên có nếu đủ thời gian)
Đảm bảo dữ liệu nguồn và lịch sử chạy dễ đối chiếu, tái sử dụng:

| Hạng mục | Trạng thái hiện tại | Góp ý (tùy chọn) |
|---|---|---|
| Giữ lại file nguồn đã tải xuống | Đã có (`data/raw/` giữ đủ 26 file gốc) | Giữ nguyên |
| Ghi checksum SHA-256 | Đã có (`audit.source_manifest.source_checksum`) | Giữ nguyên |
| Lưu schema file | Đã có `column_list` trong `audit.source_manifest` | Giữ nguyên |
| Ghi nhận lịch sử các batch | Đã có (`audit.etl_batch`, `audit.source_manifest` giữ mọi batch) | Giữ nguyên |
| Retry file lỗi | Đã có ở mức batch nhỏ (2 file/batch, nạp lại tối đa 1 file ~3s) | Giữ nguyên |

### Level 3 — Production-grade (Chưa cần thiết — KHÔNG triển khai trong đồ án)
Chỉ ghi nhận làm **hướng mở rộng** nếu giảng viên hỏi về Reproducibility / hệ thống lớn:
- Full Reproducibility: Immutable versioned raw storage theo checksum, Append-only versioned staging / Stage-then-Swap.
- Historical snapshot, Time travel (Iceberg/Delta), Point-in-time recovery.
- File-level State Machine (`DISCOVERED → STAGED → LOADED_DDS → VERIFIED`) cho batch hàng chục/trăm file.
- Quản lý nhiều phiên bản transformation và khôi phục nguyên trạng 1 batch trong quá khứ.

---

## Chi tiết từng nhóm góp ý

### 1. Missing Value ở hai cấp độ & khóa nối `stage` ↔ `audit.source_manifest`
- **Bản chất 2 loại `NULL` của `cbd_congestion_fee`**:
  - *Schema-level missing* (file `2024-01`): cột không tồn tại trong file nguồn, ETL điền `NULL` để ghép chung schema — **không phải lỗi**.
  - *Row-level missing* (file `2025-01`): cột tồn tại trong file nguồn nhưng dòng đó thiếu giá trị — **thiếu dữ liệu thật sự** (ảnh hưởng `is_fee_component_missing`, `is_total_inconsistent`).
- **Điểm yếu phát hiện**: `stage.yellow_trip` có `source_file_id INTEGER`, còn `audit.source_manifest` chỉ có `source_file VARCHAR`, nên chưa có khóa nối trực tiếp (nối gián tiếp qua `substr(source_file, 17, 7)` phụ thuộc cứng vào quy ước tên file).
- **Quyết định thiết kế**:
  - Lưu thông tin *"cột có tồn tại trong file nguồn không"* ở **cấp độ file** trong `audit.source_manifest` (đúng phụ thuộc hàm, chỉ tốn 24 dòng thay vì phình bảng 89,89 triệu dòng, dễ mở rộng khi nguồn thêm cột mới).
  - Bổ sung `source_file_id INTEGER` vào `audit.source_manifest`.
  - Giữ `is_cbd_applicable` ở **cấp độ dòng** trong `dds.fact_taxi_trip` vì đây là quy tắc nghiệp vụ phụ thuộc `pickup_ts` của từng chuyến (trong cùng file `2025-01`, ngày 01–04/01 có `is_cbd_applicable = 0`, từ 05/01 có `1`).

---

### 2. Cơ chế quản lý `CET`, `LSET` và mở rộng hệ thống lớn
- **Phạm vi transaction hiện tại**:
  - `duckdbloader` (`stage.yellow_trip`): **1 transaction = 1 file** (giữ đỉnh RAM/WAL nhỏ, giữ lại log `etl_step_log` biết chính xác file nào lỗi).
  - `fact_taxi_trip` (`dds.fact_taxi_trip`): **1 transaction = cả batch** (dbt bọc `delete+insert` theo `source_file_id`).
- **Vấn đề với `CET`**:
  - `duckdbloader` đang `UPDATE etl.metadata SET cet = max(month_end)` **trước vòng `for`**. Nếu lỗi ở file giữa, `cet` đã mang giá trị của file cuối.
  - Pipeline hiện tại **không mất dữ liệu** vì `taxi_parquet` lọc theo `lset` (chỉ cập nhật ở `ket_thuc_batch`), nhưng nếu ai đó/block nào đọc nhầm `cet` làm mốc đã nạp sẽ bỏ sót toàn bộ các file lỗi và file chưa chạy.
  - **Chỉnh sửa**: chỉ ghi `cet` sau khi vòng `for` nạp file xong (hoặc truyền `cet` qua output block đến `ket_thuc_batch`).
- **Vì sao không đẩy `LSET` theo số file thành công ở `stage`**:
  - Nếu file lỗi nằm giữa (vd file C lỗi, D/E xong) → đẩy `LSET` lên E sẽ bỏ sót vĩnh viễn C.
  - Ngay cả khi dừng ở C (A, B đã vào `stage`) → A, B chưa qua `clean_stage`, `fact_taxi_trip` và `dbt test`, nên đẩy `LSET` sớm sẽ làm A, B mất hút khỏi DDS.
  - Với đồ án giới hạn **2 file/batch**, giữ nguyên `LSET` cũ đến cuối batch là tối ưu nhất (chạy lại tối đa chỉ nạp lại 1 file ~3 giây).
- **Hướng mở rộng (batch hàng chục/trăm file) — File-level State Machine**:
  - Tạo bảng `etl.file_state (source_file_id PK, source_file, source_checksum, state, retry_count, error_message, updated_at)` với vòng đời `DISCOVERED → STAGED → LOADED_DDS → VERIFIED` (hoặc `FAILED`).
  - Lỗi ở file #50 → chạy lại skip #1..#49 đã `STAGED` (cùng SHA-256), nạp tiếp #50..#100, xử lý tự nhiên cả file đến muộn/sai thứ tự và file cũ bị sửa.

---

### 3. Idempotency, Reproducibility và Audit Manifest bất biến
- **`DELETE + INSERT` theo `source_file_id` + kiểm tra SHA-256**:
  - Đảm bảo **Idempotency** (chạy lại nhiều lần trên cùng input không sinh dòng trùng, khóa không đổi).
  - **Chưa đảm bảo Reproducibility** (không thể tái tạo lại chính xác kho của lần chạy trước nếu file nguồn đã bị ghi đè và `stage.yellow_trip` đã `DELETE` bản thô cũ).
- **Rủi ro khi nạp lại file sửa (`XYZ789`) bị lỗi ở `clean_stage`**:
  - `dds.fact_taxi_trip` vẫn an toàn với bản Lần 1 (`ABC123`), nhưng `stage.yellow_trip` đã xóa mất bản thô `ABC123`.
  - **Hướng khắc phục production**: lưu file raw bất biến theo `(source_file, checksum)` + nạp vào bảng staging tạm rồi mới swap sau khi `clean_stage` và test đạt (hoặc dùng Table Time Travel như Iceberg/Delta).
- **`audit.source_manifest` phải là append-only**:
  - Khóa chính `(batch_id, source_file)` hiện đã giữ cả 2 phiên bản `ABC123` (`batch_1`) và `XYZ789` (`batch_2`) — rất cần thiết để kiểm toán biến động số liệu và giữ mốc `SUCCESS` gần nhất khi `batch_2` lỗi.
  - Đổi `INSERT OR REPLACE` thành `INSERT` thuần để thể hiện rõ tính bất biến của bảng audit.
