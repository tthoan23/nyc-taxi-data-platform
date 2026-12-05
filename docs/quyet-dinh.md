# Quyết định thiết kế ETL (LSET/CET)

## Bảng tóm tắt quyết định

| Điểm cần chốt | Lựa chọn | Lý do (1 câu) | Nhược điểm chấp nhận |
|---|---|---|---|
| **A. Số file tháng tối đa mỗi lần chạy** | Tối đa **2 file/lần** (cấu hình được qua biến, mặc định `2`), lấy tuần tự sau `LSET`. | Giữ mỗi batch khoảng 95–148 MB (~6–9 triệu dòng), vừa an toàn với `memory_limit = 2GB` của DuckDB (container còn ~1,86 GB RAM trống) và khi lỗi giữa chừng chỉ phải nạp lại tối đa 2 tháng. | Khi nạp đủ 24 tháng lần đầu cần chạy 12 lần (hoặc tạm nâng giới hạn khi cần). |
| **B. TLC đăng lại file tháng cũ** | So sánh **SHA-256** với lần nạp `SUCCESS` gần nhất trong `audit.source_manifest`; nếu đổi thì nạp lại theo `source_file_id` và **không lùi `LSET`**. | Cách chỉ lọc `(LSET, CET]` sẽ bỏ sót lặng lẽ dữ liệu tháng cũ bị sửa, còn so SHA-256 tự phát hiện đúng file thay đổi và thay thế sạch nhờ xóa-rồi-chèn theo `source_file_id`. | Mỗi lần chạy phải đọc tính SHA-256 cho các file trong `data/raw/` (~1,42 GB, tốn vài giây). |
| **C. `dim_date`, `dim_time`, `dim_trip_profile`** | **Dựng lại mỗi lần** (`materialized='table'`). | Cả 3 bảng là dimension tĩnh khóa cố định với tổng cộng chỉ 2.247 dòng, dựng lại mất chưa tới 1 giây nên không cần thêm logic incremental phức tạp. | Ghi đè lại 2.247 dòng ở mỗi lần chạy (chi phí gần như bằng 0). |

---

## Số liệu đo từ môi trường thật

- **`data/raw/yellow_tripdata_*.parquet`**: **24 file** (`2024-01` đến `2025-12`), tổng **1.452,4 MB** (**89.892.322 dòng**).
  - File nhỏ nhất: `2024-01` = **47,6 MB** (2.964.624 dòng).
  - File lớn nhất: **74,2 MB** (4.591.845 dòng); `2025-12` = **70,3 MB** (4.305.006 dòng).
- **Container `taxi-mage-t3`**: `MemTotal = 4.012.528 kB` (~3,83 GB), `MemAvailable = 1.948.204 kB` (~1,86 GB), `cgroup memory.max = max`; DuckDB đặt `memory_limit = 2GB`, `threads = 2`, `temp_directory = /home/src/tmp`.
- **3 dimension tĩnh** (`docs/bao-cao.md` mục 4.1, 5.8): `dim_date` = **733 dòng**, `dim_time` = **1.441 dòng**, `dim_trip_profile` = **73 dòng** (tổng **2.247 dòng**, đều SCD Type 0, khóa cố định).

---

## Phân tích chi tiết theo 4 bước

### A. Mỗi lần chạy nạp tối đa bao nhiêu file tháng?

1. **Dữ liệu thật**: 24 file = 1.452,4 MB (89,89 triệu dòng); mỗi file 47,6–74,2 MB (2,96–4,59 triệu dòng). Container còn ~1,86 GB RAM trống, DuckDB giới hạn `2GB`.
2. **Hai cách làm**:
   - *Cách 1 (đơn giản nhất)*: Không giới hạn — nạp hết mọi file trong `(LSET, CET]`.
   - *Cách 2*: Giới hạn tối đa **2 file/lần** (`CET` = cuối tháng của file thứ 2 sau `LSET`, hoặc file cuối nếu còn < 2 file).
3. **Thử 3 tình huống** (kho ban đầu có 24 file, `LSET = 1990-01-01`):
   - *Chạy lần đầu*:
     - Cách 1: `LSET = 1990-01-01`, `CET = 2025-12-31` → nạp 24 file (89.892.322 dòng vào `stage.yellow_trip`/`clean_trip`/`fact_taxi_trip`), cuối batch `LSET = 2025-12-31`. Áp lực RAM/spill rất lớn.
     - Cách 2: `LSET = 1990-01-01`, `CET = 2024-02-29` → nạp 2 file `2024-01`, `2024-02` (5.972.150 dòng), cuối batch `LSET = 2024-02-29`.
   - *Chạy lại ngay sau đó* (sau khi đã nạp hết 24 file):
     - Cả hai cách: `LSET = 2025-12-31`, `CET = 2025-12-31` → 0 file, 0 dòng thay đổi. (Ở Cách 2 khi mới nạp 2 file thì lần chạy tiếp nạp tiếp `2024-03`, `2024-04`).
   - *Lỗi giữa chừng rồi chạy lại* (giả sử lỗi ở `fact_taxi_trip`):
     - Cách 1: `LSET` vẫn `1990-01-01`, `CET = 2025-12-31` → chạy lại phải xóa & nạp lại toàn bộ 24 file (89,89 triệu dòng), không trùng dòng.
     - Cách 2: `LSET` giữ mốc trước batch lỗi (vd `2024-02-29`), `CET = 2024-04-30` → chạy lại chỉ xóa & nạp lại đúng 2 file của batch đó (~6–8 triệu dòng), không trùng dòng.
4. **Chọn**: Cả hai đều đúng về logic, nhưng **chọn Cách 2 (tối đa 2 file/lần)** để vừa an toàn với 2 GB RAM của DuckDB, vừa khớp quy trình thử 2 tháng (`2024-01`, `2024-02`) trước khi nạp đủ 24 tháng.
   - *Giải thích 2 câu*: Mỗi lần chạy pipeline chỉ lấy tối đa 2 file tháng sau mốc `LSET` để giữ lượng dữ liệu mỗi batch dưới ~150 MB (6–9 triệu dòng), vừa với giới hạn 2 GB RAM của DuckDB. Khi `ket_thuc_batch` chạy xong mới đẩy `LSET = CET`, nên lần chạy kế tiếp tự động nạp tiếp 2 tháng sau mà không trùng.

### B. TLC đăng lại một file tháng cũ thì pipeline xử lý thế nào?

1. **Dữ liệu thật**: Mỗi file 47,6–74,2 MB; `audit.source_manifest` đã có cột `source_file` và `source_checksum` (SHA-256); `AGENTS.md` quy định nạp lại bằng cách xóa theo `source_file_id` rồi chèn trong một transaction.
2. **Hai cách làm**:
   - *Cách 1 (đơn giản nhất)*: Chỉ lấy file theo `(LSET, CET]`, không kiểm tra checksum file cũ.
   - *Cách 2*: Lấy file theo `(LSET, CET]` **hợp với** các file tháng `<= LSET` có SHA-256 trên đĩa khác bản `SUCCESS` gần nhất trong `audit.source_manifest`; cuối batch cập nhật `LSET = max(LSET, CET)` (không lùi `LSET`).
3. **Thử 3 tình huống** (đã nạp đến `2024-02-29`, TLC đăng lại `2024-01` có SHA-256 mới và +100 dòng, chưa có `2024-03`):
   - *Chạy lần đầu sau khi TLC đăng lại*:
     - Cách 1: `LSET = 2024-02-29`, `CET = 2024-02-29` → 0 file, 0 dòng thay đổi. **Sai** vì kho giữ dữ liệu cũ của `2024-01`.
     - Cách 2: `LSET = 2024-02-29`, `CET = 2024-02-29` → chọn 1 file `2024-01`, xóa toàn bộ dòng cũ theo `source_file_id` và chèn lại bản mới (+100 dòng ròng), ghi checksum mới vào `audit.source_manifest`; `LSET` giữ nguyên `2024-02-29`.
   - *Chạy lại ngay sau đó*:
     - Cách 1: 0 file, 0 dòng thay đổi (vẫn giữ dữ liệu sai).
     - Cách 2: SHA-256 khớp `source_manifest` → 0 file, 0 dòng thay đổi.
   - *Lỗi giữa chừng rồi chạy lại*:
     - Cách 1: Không phát hiện file đăng lại.
     - Cách 2: Batch lỗi không mang trạng thái `SUCCESS` nên lần chạy lại vẫn thấy SHA-256 khác bản `SUCCESS` gần nhất → nạp lại đúng `2024-01` (xóa theo `source_file_id` rồi chèn), không trùng dòng, `LSET` vẫn `2024-02-29`.
4. **Chọn**: **Loại Cách 1** vì cho kết quả sai; **chọn Cách 2**.
   - *Giải thích 2 câu*: Pipeline so sánh SHA-256 của từng file trên đĩa với lần nạp thành công gần nhất trong `audit.source_manifest`; nếu file tháng cũ bị TLC đăng lại thì tự đưa vào batch để nạp lại. Nhờ cơ chế xóa theo `source_file_id` rồi chèn trong một transaction và giữ `LSET` không lùi, tháng cũ được cập nhật sạch mà không sinh dòng trùng.

### C. `dim_date`, `dim_time`, `dim_trip_profile` nên dựng lại mỗi lần hay incremental?

1. **Dữ liệu thật**: `dim_date` = 733 dòng, `dim_time` = 1.441 dòng, `dim_trip_profile` = 73 dòng (tổng **2.247 dòng**), đều là SCD Type 0 với khóa cố định theo báo cáo mục 5.8.
2. **Hai cách làm**:
   - *Cách 1 (đơn giản nhất)*: Dựng lại toàn bộ mỗi lần chạy (`materialized='table'`).
   - *Cách 2*: Chạy incremental (`materialized='incremental'`, `unique_key` theo khóa chính).
3. **Thử 3 tình huống**:
   - *Chạy lần đầu*: Cả hai cách đều tạo 733, 1.441 và 73 dòng (`LSET`/`CET` không phụ thuộc 3 bảng này).
   - *Chạy lại ngay sau đó*:
     - Cách 1: `CREATE OR REPLACE TABLE` ghi lại đúng 733, 1.441, 73 dòng (< 1 giây), dữ liệu y hệt.
     - Cách 2: Đối chiếu khóa → 0 dòng mới thêm.
   - *Lỗi giữa chừng rồi chạy lại*:
     - Cách 1: Dựng lại sạch sẽ đúng 733, 1.441, 73 dòng; nếu có sửa định nghĩa (vd ngày lễ) cũng tự cập nhật ngay.
     - Cách 2: Ra đúng 733, 1.441, 73 dòng nhưng phải thêm nhánh `is_incremental()`, và nếu sửa định nghĩa lịch lễ thì phải nhớ chạy `--full-refresh`.
4. **Chọn**: Cả hai đều đúng, **chọn Cách 1 (dựng lại mỗi lần)** vì đơn giản và dễ giải thích nhất.
   - *Giải thích 2 câu*: Ba bảng `dim_date`, `dim_time`, `dim_trip_profile` là bảng tĩnh có khóa cố định, tổng cộng chỉ 2.247 dòng nên dựng lại toàn bộ bằng `table` mất chưa tới 1 giây. Cách này bỏ hẳn logic incremental phức tạp và đảm bảo bảng luôn khớp mới nhất với code SQL mà không sợ thiếu hay trùng khóa.
