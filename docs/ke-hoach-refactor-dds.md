# Kế hoạch refactor DDS theo báo cáo nhóm (GĐ0)

Nguồn sự thật: [bao-cao-thiet-ke-dds.md](bao-cao-thiet-ke-dds.md). Mục tiêu: refactor từ code hiện có trên `t2-merge-main`, giữ ingest, staging và incremental đã kiểm chứng. Mỗi giai đoạn commit riêng và dừng chờ duyệt.

Trạng thái: GĐ0 xong và được duyệt. A1, A2, A4 đã chốt và ghi vào báo cáo (mục 3.2, 3.3, 4.4, 4.5, 5.7, 5.8); A3, A5–A15 dùng mặc định, ghi ở Phụ lục A của báo cáo; A14 đã chốt 6 bảng `agg_*` (báo cáo mục 7.1). GĐ1 đã duyệt; GĐ2 (dimension, hình học, Dockerfile) xong, chờ duyệt.

## 1. Bảng ánh xạ: hiện tại → báo cáo
Cột t4 chỉ để tham chiếu. Thiết kế t4 đã cũ so với báo cáo. DDS hiện tại (của main) đã gần báo cáo hơn t4, nên nhiều dòng chỉ là sửa nội dung chứ không đổi tên.

| Đối tượng | Hiện tại (t2-merge-main) | t4 | Theo báo cáo | Việc cần làm |
|---|---|---|---|---|
| staging.yellow_trips | `source_file` (tên file), `source_row_number` (đã dùng `file_row_number`), `source_batch_id`, `ingested_at` | `source_file`, `batch_id` | Thêm `source_file_id`, `record_hash` (4.4) | Thêm 2 cột vào ingest; tính khi nạp |
| audit.duplicate_log | Trùng 7 cột, `rn>1` (loại 16 dòng cả bản khác nội dung) | – | TV01: chỉ trùng toàn bộ (5 dòng) | Đổi khóa sang `record_hash`; 7 cột chỉ còn là cờ TV02 |
| audit.trip_reject | Chưa có (chỉ có trong docs t2/t4) | Có | Không có (TV03 chỉ ở Staging; TV04 không loại) | Không tạo; đối soát TV03 bằng query |
| intermediate.clean_yellow_taxi_trip | Lọc ~5,47M dòng, dedup 7 cột, `cbd` NULL→0 | `int_trip_valid` | Giữ mọi dòng pickup trong 2024–2025 sau TV01 (3.3) | Bỏ mọi `WHERE` lọc ngoài TV01/TV03; đổi tên thành `int_trip_derived` (tên trong docs t2) |
| dim_date | 732 dòng; cột `year/quarter/month/day/day_name` | 731 ngày | 733 dòng (thêm 2026-01-01) + `year_month`, `year_quarter`, `holiday_name`... (5.2) | Viết lại; ngày lễ 11 ngày/năm + 01/01/2026 |
| dim_time | 1.440 dòng, key = phút, 5 khung tên `Morning Rush`... | Theo giờ, 24 dòng | 1.441 dòng, key = phút+1, key 0 Missing, 5 khung Early Morning…Night (5.3) | Viết lại, thêm cột thứ tự khung giờ |
| dim_location | 266 dòng, đọc từ staging lookup | `dim_zone` | 266 dòng từ **seed**, key = LocationID, thêm `location_group`, `is_airport`, `has_geometry` (5.4) | Tạo seed 265 dòng + key 0; test đối chiếu với `staging.taxi_zone_lookup` |
| dim_location_geometry | Chưa có | – | 263 dòng, EPSG:2263→4326, centroid, TopoJSON (5.5) | Mới; GeoPandas |
| dim_vendor | Seed, key = mã (1,2,6,7), mã Unknown = -1 | SCD2 | Key 1–4 cho mã 1,2,6,7; key 0 cho NULL/mã lạ; Type 1 (5.8) | Đổi seed: key 3 = mã 6, key 4 = mã 7 |
| dim_rate_code | Seed, key 99 cho mã 99, NULL = -1 | Có key −1 | Key 7 cho mã 99, key 0 cho NULL (5.8) | Đổi seed (99→7); tên "Null/Unknown" |
| dim_payment_type | Seed, key = mã, Flex key 7 | key = mã+1 | key = mã+1 (Flex key 1); key 0 Missing (5.8) | Viết lại seed theo bảng 5.8 |
| dim_trip_profile | 73 dòng; nhóm khách Solo/Couple/Group; khoảng cách có "Airport Flat/Long" theo rate code | `passenger_group` + `distance_band` | 72 tổ hợp + key 0: khách Solo/Small/Large/Unknown; quãng đường Short/Medium/Long/Very Long/Outlier/Invalid (5.7) | Viết lại; seed khóa cố định; cột thứ tự |
| fact_taxi_trip | `trip_key` = md5 varchar; 5 cờ; không có cột đếm; tiền DOUBLE; table build lại toàn bộ | `fact_trip`, `revenue_amount` | Cột theo 6.2: 13 cờ, 8 cột đếm, `known_component_sum`, `amount_residual`, `tip_percentage`, `rule_version`=1, tiền DECIMAL(18,2) | Viết lại model; incremental theo tháng |
| Đổi tên cột Fact | `pu_datetime`, `do_datetime`, `extra`, `duration_minutes`, `avg_speed_mph`, `pu_location_key`, `pu_time_key` | – | `pickup_ts`, `dropoff_ts`, `extra_amount`, `trip_duration_seconds`, `trip_speed_mph`, `pickup_location_key`, `pickup_time_key`... | Đổi tên theo 6.2 |
| agg_* | Chưa có | 5 bảng `agg_*` (dựa `revenue_amount`) | Báo cáo không định nghĩa (chương 7 hoãn cho báo cáo ETL/dashboard) | GĐ5, cần chốt (xem A14) |

Các thay đổi lớn nhất về ngữ nghĩa: (a) Fact tăng từ ~84,4M lên ~89,89M dòng (giữ 5,47M dòng lỗi có cờ); (b) `cbd_congestion_fee` NULL thay vì 0; (c) khóa dimension đổi; (d) doanh thu = `total_amount × revenue_eligible_count`, không còn cột `revenue_amount`.

## 2. Đối chiếu QĐ1–3 (docs/quy-tac-chat-luong.md) với mã TV

| QĐ | Báo cáo đã trả lời? | Mã TV và câu trả lời |
|---|---|---|
| QĐ1: định nghĩa doanh thu | Có | TV05 + TV06 + TV07 + TV08 (mục 2.2, 4.6): Revenue = SUM(`total_amount` × `revenue_eligible_count`). Dùng `total_amount` gốc; phần lệch lưu `amount_residual`. Revenue Eligible: 0<total≤1000, 0≤fare≤1000, payment_type ≠ 3 và 4. Không còn `revenue_amount`; R4 (>1000 loại) thành điều kiện của cột đếm, không loại dòng. |
| QĐ2: nhóm Flex | Có | TV13 + TV14: NULL không điền, nối vào key 0 Missing; Payment Type 0 (Flex) là thành viên thường (key 1). Khác t4: không dùng key −1 riêng cho Flex. |
| QĐ3: EWR và zone 264/265 | Có | TV14 + TV15 (5.4, 5.5): EWR (LocationID 1) có `location_group` = EWR; 264 = Unknown; 265 = Outside NYC; cả hai `has_geometry`=0, báo cáo riêng là "ngoài bản đồ". |

Cả ba đều đã có đáp án; không còn QĐ chưa chốt. Các quy tắc cũ của docs t2 bị báo cáo thay thế và cần cập nhật ở GĐ5: R1/R2 (loại dòng) → TV03/TV04 (giữ + cờ); R3 → TV01/TV02; R8 (>180 phút), R14, C03–C06 không còn trong 13 cờ.

## 3. Chỗ báo cáo mơ hồ hoặc mâu thuẫn (cần bạn chốt; mặc định đề xuất in đậm)
Mâu thuẫn trong chính báo cáo:
- **A1. `is_total_inconsistent` (4.5)** nhận NULL khi có khoản thành phần trống, nhưng mục 3.2 từng báo dòng lệch gồm cả dòng Flex (congestion trống). Hai điều này không cùng đúng (đã chốt ở GĐ1, số đo thay cho số profiling cũ). **Đề xuất: tính theo `known_component_sum` (trống = 0) như TV08, NULL chỉ khi `total_amount` NULL.**
- **A2. Cờ `is_suspected_duplicate` và con số 16.** Báo cáo: 16 dòng trùng 7 cột khác nội dung và 5 dòng trùng toàn bộ, tách riêng. Docs t2: 5 là tập con của 16. Cũng chưa rõ cờ đặt cho cả hai dòng của cặp hay chỉ bản sao. **Đề xuất: đo trên dữ liệu thật ở GĐ1 rồi báo bạn trước khi chốt.**
- **A3. Cảnh báo >500 USD (4.6)** "được cảnh báo" nhưng không có cờ nào trong 13 cờ. **Đề xuất: không tạo cờ mới (13 cờ đúng báo cáo); cảnh báo là truy vấn kiểm tra.**
- **A4. Khóa Trip Profile:** 5.8 yêu cầu seed khóa cố định, 5.7 chỉ nói "sinh một lần 72 tổ hợp", không quy định thứ tự. **Đề xuất: seed cố định, `key = (nhóm khách − 1)×18 + (nhóm quãng đường − 1)×3 + cờ lưu-gửi`, thứ tự theo bảng 5.7.**

Chỗ báo cáo không nói rõ:
- **A5. `cbd_congestion_fee` trước 05/01/2025:** "NULL" cho dòng 2024 là hiển nhiên (không có cột). Với 2025-01-01..04 (file 2025 có cột; docs t2 ghi 406 dòng có phí >0) có ghi đè NULL không? **Đề xuất: giữ giá trị nguồn; chỉ 2024 là NULL.**
- **A6. `source_file_id`:** "mã file trong manifest" nhưng `audit.source_manifest` không có id số. **Đề xuất: số `YYYYMM` (202401…); CSV lookup = 0.**
- **A7. `record_hash`:** chưa nói cột nào, hàm nào. **Đề xuất: md5 của 20 cột nguồn (không gồm cột truy vết), NULL ghi thành chuỗi riêng.**
- **A8. `trip_key` tất định:** báo cáo nói "do kho sinh". **Đề xuất: BIGINT = `source_file_id × 10^8 + source_row_number` (mỗi file < 10^8 dòng).**
- **A9. TV01/TV02 khi nạp tăng dần theo tháng:** bản trùng ở tháng khác, hoặc nạp lại tháng cũ, có thể đổi dòng được giữ và cờ TV02 của dòng cũ. **Đề xuất: TV01 dùng khóa nhỏ nhất toàn bộ staging; TV02 tính lại cho các khóa 7 cột bị tháng mới chạm tới.**
- **A10. Revenue Eligible với payment_type 6 (Voided) và NULL:** báo cáo chỉ loại 3 và 4. **Đề xuất: theo đúng chữ (chỉ loại 3 và 4); mã 6 có 0 dòng trong dữ liệu.**
- **A11. Drop-off Eligible "giờ trả sau giờ đón"** (> hay ≥). **Đề xuất: lớn hơn hẳn.**
- **A12. Lưu hình học:** **Đề xuất: cột WKT varchar trong DuckDB (không cần extension spatial), TopoJSON ra `data/export_parquet/` như bạn yêu cầu.**
- **A13. Cột thứ tự sắp xếp** (bạn yêu cầu, báo cáo không có). **Đề xuất: `time_period_order`, `passenger_group_order`, `distance_band_order`, `payment_group_order`, `location_group_order`.**
- **A14. Danh sách `agg_*`:** báo cáo không định nghĩa. Nhánh t4 có 5 bảng dựa `revenue_amount` cũ. Cần chốt tập bảng và grain trước GĐ5.
- **A15. `tip_percentage`:** **Đề xuất: = 100 × tip ÷ fare chỉ khi Tip Eligible, ngược lại NULL.**

Hệ quả cần biết (không phải mơ hồ): dòng có thời lượng > 24h vẫn nằm trong Fact (TV04) và có `dropoff_date_key = 0` (ngoài phạm vi Dim Date).

## 4. Hạ tầng và rủi ro
- **Dung lượng đĩa:** `/mnt/extra` còn ~16GB; `warehouse.duckdb` cũ của main đã 16,7GB. Bản đầy đủ 24 tháng (staging + intermediate + fact) có thể vượt 16GB. Bạn đã yêu cầu không xóa file cũ, nên GĐ4 cần một trong: bạn tự giải phóng chỗ, bản nhỏ hơn (intermediate là view), hoặc đặt warehouse ở ổ khác. Kiểm tra ước tính trên 2 tháng trước.
- **Image Docker:** chưa có `geopandas`, `shapely`, `pyproj`, `topojson`. GĐ2 phải sửa `docker/Dockerfile` và build lại (pip tải được).
- **Shapefile:** `taxi_zones.zip` đang ở `~/Downloads`, chưa có trong repo; script t2 đọc `ROOT/taxi_zones.zip`. Sẽ để ở `data/raw/` (gitignored) và sửa đường dẫn script.
- **Dữ liệu 24 tháng cho GĐ4:** tạo hardlink `cp -l` từ `data/landing/` của main sang `data/raw/` của worktree (cùng ổ, không tốn chỗ). Không động tới dữ liệu cũ.
- **Mage chạy qua CLI** (`docker compose run --rm mage mage run taxi_etl nyc_taxi_etl_pipeline`) không mở cổng 6789, nên không đụng container `bi_mage_orchestrator`. Theo CLAUDE.md, hỏi bạn trước khi dừng container đó.
- **dbt:** dbt-core 1.10.23, dbt-duckdb 1.11.1 (hỗ trợ incremental `delete+insert`); chưa có thư mục `tests/`.
- **Quy ước code (CLAUDE.md):** mỗi quy tắc làm sạch có chú thích `-- TVxx` và `rule_version`; khóa dimension từ seed; không sửa lịch sử, không push t1/t2.

## 5. Các giai đoạn tiếp theo (tóm tắt; mỗi giai đoạn commit riêng, báo cáo ngắn, dừng chờ duyệt)
- **GĐ1:** sửa `taxi_etl/custom/ingest_parquet.py` (thêm `source_file_id`, `record_hash`), `taxi_dbt/models/intermediate/duplicate_log.sql` (TV01), model `int_trip_derived`. Đo số TV02 (A2).
- **GĐ2:** seed Vendor/Rate Code/Payment Type/Location/Trip Profile trong `taxi_dbt/seeds/`; viết lại `dim_date`, `dim_time`; thêm `dim_location_geometry` (block GeoPandas trong `taxi_etl/custom/`) và TopoJSON; sửa Dockerfile.
- **GĐ3:** viết lại `taxi_dbt/models/dwh/fact_taxi_trip.sql` dạng incremental (`delete+insert` theo `source_file_id`); đủ 6.2, 13 cờ, 8 cột đếm, `rule_version`=1.
- **GĐ4:** `taxi_dbt/tests/` và `schema.yml` (unique, not_null, relationships, singular test đối soát); chạy 24 tháng; in số dòng từng tập KPI (4.6).
- **GĐ5:** `agg_*` và xuất parquet ra `data/export_parquet/`; chạy toàn pipeline qua `mage run`; cập nhật README và `docs/quy-tac-chat-luong.md`.
