# Nhận: tín hiệu hoàn tất từ block dbt cube_taxi_trip.
# Làm:  xuất bảng olap.cube_taxi_trip và các bảng dimension trong dds ra file Parquet cho Power BI.
# Trả:  danh sách file Parquet đã xuất kèm số dòng.
import os
import duckdb

if 'data_exporter' not in globals():
    from mage_ai.data_preparation.decorators import data_exporter

TABLES = [
    ('olap', 'cube_taxi_trip'),
    ('dds', 'dim_date'),
    ('dds', 'dim_time'),
    ('dds', 'dim_location'),
    ('dds', 'dim_location_geometry'),
    ('dds', 'dim_vendor'),
    ('dds', 'dim_rate_code'),
    ('dds', 'dim_payment_type'),
    ('dds', 'dim_trip_profile'),
]


@data_exporter
def export_data(*args, **kwargs):
    out_dir = '/home/src/data/export_parquet'
    os.makedirs(out_dir, exist_ok=True)
    con = duckdb.connect(
        os.getenv('DUCKDB_PATH', '/home/src/warehouse/taxi_t3.duckdb'),
        config={'temp_directory': os.getenv('DUCKDB_TEMP_DIR', '/home/src/tmp')},
    )
    exported = {}
    try:
        for schema, table in TABLES:
            out_path = os.path.join(out_dir, f'{table}.parquet')
            con.execute(f"copy (select * from {schema}.{table}) to '{out_path}' (format parquet, compression zstd)")
            exported[table] = con.execute(f'select count(*) from {schema}.{table}').fetchall()[0][0]
    finally:
        con.close()
    return exported
