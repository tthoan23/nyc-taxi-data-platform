import os
import duckdb

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@data_loader
def load_data(*args, **kwargs):
    db_path = os.getenv('DUCKDB_DATABASE_PATH', '/home/src/data/duckdb/warehouse.duckdb')
    zone_csv = '/home/src/data/landing/taxi_zone_lookup.csv'
    parquet_file = '/home/src/data/landing/yellow_tripdata_2024-01.parquet'
    file_name = os.path.basename(parquet_file)

    os.makedirs('/home/src/tmp', exist_ok=True)
    conn = duckdb.connect(db_path)

    try:
        # Giới hạn RAM cho máy 8GB và khởi tạo các schema cần thiết
        conn.execute("SET memory_limit = '3GB';")
        conn.execute("SET temp_directory = '/home/src/tmp';")
        conn.execute("CREATE SCHEMA IF NOT EXISTS stage;")

        # 1. Nạp bảng danh mục Taxi Zone (all_varchar=true để giữ nguyên chuỗi 'N/A')
        conn.execute(f"""
            CREATE OR REPLACE TABLE stage.raw_taxi_zone_lookup AS
            SELECT * FROM read_csv_auto('{zone_csv}', all_varchar = true);
        """)

        # 2. Tạo bảng chuyến đi nếu chưa tồn tại (chuẩn hóa sẵn cột cho cả 2024 và 2025)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS stage.raw_yellow_taxi_trip (
                VendorID INTEGER,
                tpep_pickup_datetime TIMESTAMP,
                tpep_dropoff_datetime TIMESTAMP,
                passenger_count BIGINT,
                trip_distance DOUBLE,
                RatecodeID BIGINT,
                store_and_fwd_flag VARCHAR,
                PULocationID INTEGER,
                DOLocationID INTEGER,
                payment_type BIGINT,
                fare_amount DOUBLE,
                extra DOUBLE,
                mta_tax DOUBLE,
                tip_amount DOUBLE,
                tolls_amount DOUBLE,
                improvement_surcharge DOUBLE,
                total_amount DOUBLE,
                congestion_surcharge DOUBLE,
                airport_fee DOUBLE,
                cbd_congestion_fee DOUBLE,
                source_file_id VARCHAR,
                source_row_number BIGINT,
                ingested_at TIMESTAMP
            );
        """)

        # 3. Xóa dữ liệu cũ của chính file này (nếu chạy lại) rồi nạp mới kèm cột truy vết
        conn.execute(f"DELETE FROM stage.raw_yellow_taxi_trip WHERE source_file_id = '{file_name}';")
        conn.execute(f"""
            INSERT INTO stage.raw_yellow_taxi_trip
            SELECT
                VendorID,
                tpep_pickup_datetime,
                tpep_dropoff_datetime,
                passenger_count,
                trip_distance,
                RatecodeID,
                store_and_fwd_flag,
                PULocationID,
                DOLocationID,
                payment_type,
                fare_amount,
                extra,
                mta_tax,
                tip_amount,
                tolls_amount,
                improvement_surcharge,
                total_amount,
                congestion_surcharge,
                Airport_fee AS airport_fee,
                NULL::DOUBLE AS cbd_congestion_fee,
                '{file_name}' AS source_file_id,
                file_row_number AS source_row_number,
                CURRENT_TIMESTAMP AS ingested_at
            FROM read_parquet('{parquet_file}', file_row_number = true);
        """)

        # 4. Truy vấn kiểm tra số dòng các bảng trong schema stage
        df_result = conn.execute("""
            SELECT 'stage.raw_taxi_zone_lookup' AS table_name, COUNT(*) AS row_count
            FROM stage.raw_taxi_zone_lookup
            UNION ALL
            SELECT 'stage.raw_yellow_taxi_trip' AS table_name, COUNT(*) AS row_count
            FROM stage.raw_yellow_taxi_trip;
        """).df()

        return df_result
    finally:
        conn.close()


@test
def test_output(output, *args) -> None:
    assert output is not None, 'Output is undefined'
    assert len(output) == 2, 'Thiếu bảng trong schema stage'
    assert output['row_count'].min() > 0, 'Có bảng bị rỗng (0 dòng)'