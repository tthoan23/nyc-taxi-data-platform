import os
import duckdb
import pandas as pd

if 'data_exporter' not in globals():
    from mage_ai.data_preparation.decorators import data_exporter


@data_exporter
def export_data(data_1, data_2, *args, **kwargs):
    df_zone = data_1 if (isinstance(data_1, pd.DataFrame) and 'LocationID' in data_1.columns) else (
        data_2 if (isinstance(data_2, pd.DataFrame) and 'LocationID' in data_2.columns) else pd.DataFrame()
    )
    df_parquet_files = data_1 if (isinstance(data_1, pd.DataFrame) and 'file_path' in data_1.columns) else (
        data_2 if (isinstance(data_2, pd.DataFrame) and 'file_path' in data_2.columns) else pd.DataFrame()
    )

    db_path = os.getenv('DUCKDB_DATABASE_PATH', '/home/src/data/duckdb/warehouse.duckdb')
    os.makedirs('/home/src/tmp', exist_ok=True)
    con = duckdb.connect(db_path)

    try:
        con.execute("SET memory_limit = '3GB';")
        con.execute("SET temp_directory = '/home/src/tmp';")
        con.execute("CREATE SCHEMA IF NOT EXISTS stage;")

        # 1. Nạp Taxi Zone CSV
        con.execute("""
            CREATE TABLE IF NOT EXISTS stage.raw_taxi_zone_lookup (
                LocationID VARCHAR,
                Borough VARCHAR,
                Zone VARCHAR,
                service_zone VARCHAR
            );
        """)
        if not df_zone.empty:
            con.execute("TRUNCATE TABLE stage.raw_taxi_zone_lookup;")
            con.register("zone_data", df_zone)
            con.execute("INSERT INTO stage.raw_taxi_zone_lookup SELECT * FROM zone_data;")
            con.execute("""
                UPDATE etl.metadata
                SET lset = CURRENT_TIMESTAMP, cet = CURRENT_TIMESTAMP
                WHERE source_name = 'taxi_zone_csv';
            """)

        # 2. Nạp Yellow Taxi Parquet (tự xử lý lệch cột cbd_congestion_fee 2024 vs 2025)
        con.execute("""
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
        if not df_parquet_files.empty:
            for _, row in df_parquet_files.iterrows():
                fpath = row['file_path']
                fname = row['file_name']
                period_end = row['period_end']

                cols = [c[0].lower() for c in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{fpath}');").fetchall()]
                cbd_expr = "cbd_congestion_fee" if "cbd_congestion_fee" in cols else "NULL::DOUBLE"

                con.execute(f"DELETE FROM stage.raw_yellow_taxi_trip WHERE source_file_id = '{fname}';")
                con.execute(f"""
                    INSERT INTO stage.raw_yellow_taxi_trip
                    SELECT
                        VendorID, tpep_pickup_datetime, tpep_dropoff_datetime,
                        passenger_count, trip_distance, RatecodeID, store_and_fwd_flag,
                        PULocationID, DOLocationID, payment_type, fare_amount, extra,
                        mta_tax, tip_amount, tolls_amount, improvement_surcharge,
                        total_amount, congestion_surcharge,
                        Airport_fee AS airport_fee,
                        {cbd_expr} AS cbd_congestion_fee,
                        '{fname}' AS source_file_id,
                        file_row_number AS source_row_number,
                        CURRENT_TIMESTAMP AS ingested_at
                    FROM read_parquet('{fpath}', file_row_number = true);
                """)
                con.execute(f"""
                    UPDATE etl.metadata
                    SET lset = TIMESTAMP '{period_end}', cet = CURRENT_TIMESTAMP
                    WHERE source_name = 'taxi_parquet';
                """)

        print(con.execute("SELECT * FROM etl.metadata;").fetchdf())
        return con.execute("""
            SELECT 'stage.raw_taxi_zone_lookup' AS table_name, COUNT(*) AS rows FROM stage.raw_taxi_zone_lookup
            UNION ALL
            SELECT 'stage.raw_yellow_taxi_trip', COUNT(*) FROM stage.raw_yellow_taxi_trip;
        """).fetchdf()
    finally:
        con.close()