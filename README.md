# NYC Taxi Data Platform
Mage + dbt + DuckDB trong Docker. Dữ liệu NYC Yellow Taxi 01/2024–12/2025.

## Cấu trúc thư mục
| Thư mục | Nội dung |
|---|---|
| `taxi_etl/` | Project Mage: `custom/fetch_reference_files.py`, `ingest_parquet.py` (nạp staging), `build_location_geometry.py`, `run_dbt_dds.py` (dbt seed/run/test), `pipelines/`, `tests/` |
| `taxi_dbt/` | Project dbt: `models/intermediate` (làm sạch), `models/dwh` (dim, fact), `seeds/` |
| `sql/`, `scripts/` | SQL khởi tạo schema audit, truy vấn kiểm tra, script phụ |
| `data/raw/` | 24 file `yellow_tripdata_YYYY-MM.parquet` và `taxi_zone_lookup.csv` (không commit) |
| `data/geo/` | GeoJSON bản đồ zone |
| `data/export_parquet/` | Nơi xuất file cho Power BI (không commit) |
| `warehouse/` | `taxi.duckdb` (không commit) |
| `docs/` | Quy tắc chất lượng dữ liệu |

## Luồng dữ liệu
`data/raw` → **ingest_parquet** → `staging.yellow_trips`, `staging.taxi_zone_lookup` (giữ nguyên dòng gốc, thêm `source_file`, `source_row_number`, `source_batch_id`, `ingested_at`)
→ **dbt** → `intermediate.clean_yellow_taxi_trip` (khử trùng, lọc lỗi, gắn cờ) và `audit.duplicate_log`
→ `dwh.dim_*`, `dwh.fact_taxi_trip`. Nhật ký mỗi lần chạy nằm trong schema `audit`.

Nạp tăng dần theo `audit.etl_metadata` (LSET/CET) và checksum SHA-256: file không đổi thì bỏ qua.
Batch ở trạng thái `INGESTED` sau khi nạp, chuyển `SUCCESS` khi dbt chạy xong.

## Chạy
1. Dữ liệu vào `data/raw/`:
   - 24 file `yellow_tripdata_YYYY-MM.parquet`: copy từ Drive nhóm (`02_Do an Taxi/Data Profilling/Data`).
   - `taxi_zone_lookup.csv` và `taxi_zones.zip` (shapefile): block `fetch_reference_files` tự tải từ TLC
     (`d37ci6vzurychx.cloudfront.net/misc`), kiểm tra cấu trúc và ghi URL, SHA-256 vào `audit.reference_file`.
     Không tải được (mất mạng) thì tải tay hai file này từ trang TLC Trip Record Data vào `data/raw/` rồi chạy lại;
     block sẽ kiểm tra và ghi checksum. Tải lại bằng `--runtime-vars '{"force_download":"true"}'`.
2. `docker compose up -d --build`, mở http://localhost:6789.
3. Pipeline `nyc_taxi_etl_pipeline` = ingest + dbt. Pipeline `ingest_taxi` chỉ nạp staging.
   - Chạy đủ: `docker compose exec mage mage run taxi_etl nyc_taxi_etl_pipeline`
   - Nạp lại toàn bộ: thêm `--runtime-vars '{"full_refresh":"true"}'`
   - Chỉ chạy dbt: `docker compose exec -w /home/src/taxi_dbt mage sh -c "dbt seed && dbt run"`
4. Kiểm tra: `docker compose exec mage python scripts/query.py sql/check_ingest.sql`

Không commit dữ liệu hay file `.duckdb`.
