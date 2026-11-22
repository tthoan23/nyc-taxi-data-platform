# NYC Taxi Data Platform
Mage + dbt + DuckDB trong Docker. Dữ liệu NYC Yellow Taxi 01/2024–12/2025.

1. Lấy dữ liệu: copy 24 file `yellow_tripdata_YYYY-MM.parquet` và `taxi_zone_lookup.csv`
   từ Drive nhóm (`02_Do an Taxi/Data Profilling/Data`) vào `data/raw/`.
2. Chạy: `docker compose up -d`, mở http://localhost:6789.
3. Nạp staging (một tháng): `docker compose exec mage mage run taxi_etl ingest_taxi --runtime-vars '{"full_refresh":"true"}'`
   Nạp đủ 24 tháng: đổi thành `'{"months":"all"}'`.
4. Kiểm tra: `docker compose exec mage python scripts/query.py sql/check_ingest.sql`

Không commit dữ liệu hay file .duckdb.