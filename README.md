# NYC Taxi Data Platform
Mage + dbt + DuckDB trong Docker. Dữ liệu NYC Yellow Taxi 01/2024–12/2025 (89,9 triệu chuyến). Thiết kế theo `docs/bao-cao-thiet-ke-dds.md`.

## Cấu trúc thư mục
| Thư mục | Nội dung |
|---|---|
| `taxi_etl/` | Project Mage: `custom/fetch_reference_files.py`, `ingest_parquet.py` (nạp staging), `build_location_geometry.py`, `run_dbt_dds.py` (dbt seed/run/test, ghi `audit.test_log`), `export_parquet.py`, `pipelines/`, `tests/` |
| `taxi_dbt/` | Project dbt: `models/intermediate` (khử trùng TV01, cột dẫn xuất), `models/dwh` (dim, `fact_taxi_trip`), `models/agg` (6 bảng tổng hợp), `models/acceptance`, `seeds/` (dimension mã cố định), `macros/`, `tests/` |
| `sql/`, `scripts/` | SQL khởi tạo schema audit; script phụ (`reconcile_main.py` đối chiếu với bản cũ, `query.py`, …) |
| `data/raw/` | 24 file `yellow_tripdata_YYYY-MM.parquet`, `taxi_zone_lookup.csv`, `taxi_zones.zip` (không commit) |
| `data/export_parquet/` | Parquet cho Power BI và `taxi_zones.topojson` (không commit) |
| `warehouse/` | File DuckDB (không commit). Lần chạy 24 tháng dùng `taxi_24m.duckdb` (`DUCKDB_PATH` trong `docker-compose.yml`) |
| `docs/` | `bao-cao-thiet-ke-dds.md` (nguồn sự thật), `quy-tac-chat-luong.md`, `nghiem-thu-24-thang.md`, `doi-chieu-main*.csv` |

## Luồng dữ liệu
`data/raw` → **ingest_parquet** → `staging.yellow_trips`, `staging.taxi_zone_lookup` (giữ nguyên dòng gốc, thêm `source_file`, `source_file_id`, `source_row_number`, `record_hash`, `source_batch_id`, `ingested_at`)
→ **dbt** → `intermediate.int_trip_derived`, `audit.duplicate_log` (TV01)
→ `dwh.dim_*` (từ seed, khóa cố định), `dwh.fact_taxi_trip` (incremental theo `source_file_id`, gắn cờ chứ không xóa dòng lỗi)
→ `dwh.agg_*` (6 bảng tổng hợp, mục 7.1) → **export_parquet** → `data/export_parquet/`.

Nạp tăng dần theo `audit.etl_metadata` (LSET/CET) và checksum SHA-256: file không đổi thì bỏ qua. Batch ở trạng thái `INGESTED` sau khi nạp, chuyển `SUCCESS` khi dbt chạy xong và mọi test cấu trúc đạt. Kết quả từng test ghi vào `audit.test_log`.

Các bảng tổng hợp (mục 7.1, cột ở Phụ lục A21 của báo cáo): `agg_pickup_daily`, `agg_pickup_hourly`, `agg_dropoff_hourly`, `agg_od_monthly`, `agg_profile_monthly`, `agg_quality_monthly`. Chỉ lưu tổng cột đếm và tử số/mẫu số của KPI, tỷ lệ tính ở BI. Fact không xuất parquet (quá lớn).

## Chạy
1. Dữ liệu vào `data/raw/`:
   - 24 file `yellow_tripdata_YYYY-MM.parquet`: copy từ Drive nhóm (`02_Do an Taxi/Data Profilling/Data`).
   - `taxi_zone_lookup.csv` và `taxi_zones.zip` (shapefile): block `fetch_reference_files` tự tải từ TLC
     (`d37ci6vzurychx.cloudfront.net/misc`), kiểm tra cấu trúc và ghi URL, SHA-256 vào `audit.reference_file`.
     Không tải được (mất mạng) thì tải tay hai file này từ trang TLC Trip Record Data vào `data/raw/` rồi chạy lại;
     block sẽ kiểm tra và ghi checksum. Tải lại bằng `--runtime-vars '{"force_download":"true"}'`.
2. `docker compose up -d --build` (container `taxi-mage`, Mage tại http://localhost:6789).
   Cấu hình bộ nhớ qua biến môi trường, mặc định `DUCKDB_MEMORY_LIMIT=3GB`, `DUCKDB_THREADS=2`, `DBT_THREADS=2`,
   `DUCKDB_TEMP_DIR=/home/src/tmp/spill_24m` (spill ra đĩa của dự án). Máy 7,6 GB RAM chạy được toàn bộ 24 tháng.
3. Pipeline `nyc_taxi_etl_pipeline` = fetch tham chiếu → ingest → hình học zone → dbt (seed, run, test) → export parquet.
   Pipeline `ingest_taxi` chỉ nạp staging.
   - Chạy đủ (nên chạy nền, mất khoảng 1 giờ 10 phút lần đầu): `docker compose exec -d mage sh -c 'mage run taxi_etl nyc_taxi_etl_pipeline --runtime-vars "{\"run_acceptance\":\"true\"}" > /home/src/tmp/run.log 2>&1'`
     (`run_acceptance` chỉ cần ở lần đầu sau khi nạp đủ 24 tháng).
   - Nạp lại toàn bộ: thêm `"full_refresh":"true"` vào `--runtime-vars`.
   - Thư mục nguồn khác `data/raw`: `"raw_dir":"/home/src/tmp/raw2"` (đường dẫn trong container).
   - dbt không chạy tay: Fact nạp từng `source_file_id` do block `run_dbt_dds` điều phối, và `agg_*` dựng sau Fact.
4. Kiểm tra:
   - Test Python: `docker compose exec mage python -m unittest discover -s taxi_etl/tests`
   - Truy vấn: `docker compose exec mage python scripts/query.py sql/check_ingest.sql`
   - Kết quả test dbt và nghiệm thu: bảng `audit.test_log`, `audit.acceptance_check`; báo cáo ở `docs/nghiem-thu-24-thang.md`.

Không commit dữ liệu hay file `.duckdb`.
