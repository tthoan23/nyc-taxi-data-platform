# Nhận: danh sách file parquet cần nạp, bảng zone CSV và bảng hình học zone từ 3 block đọc nguồn.
# Làm:  ghi CET, nạp từng file parquet trong 1 transaction vào stage.yellow_trip (file 2024 thiếu cbd_congestion_fee -> NULL), nạp zone/shape và ghi audit.
# Trả:  tóm tắt batch gồm batch_id, số file, tổng số dòng và CET.
import os, time, duckdb

if 'data_exporter' not in globals():
    from mage_ai.data_preparation.decorators import data_exporter

RAW_COLS = [
    'VendorID', 'tpep_pickup_datetime', 'tpep_dropoff_datetime', 'passenger_count',
    'trip_distance', 'RatecodeID', 'store_and_fwd_flag', 'PULocationID', 'DOLocationID',
    'payment_type', 'fare_amount', 'extra', 'mta_tax', 'tip_amount', 'tolls_amount',
    'improvement_surcharge', 'total_amount', 'congestion_surcharge', 'Airport_fee',
]

CREATE_YELLOW_TRIP = """
create table if not exists stage.yellow_trip (
    VendorID integer, tpep_pickup_datetime timestamp, tpep_dropoff_datetime timestamp,
    passenger_count bigint, trip_distance double, RatecodeID bigint, store_and_fwd_flag varchar,
    PULocationID integer, DOLocationID integer, payment_type bigint, fare_amount double,
    extra double, mta_tax double, tip_amount double, tolls_amount double,
    improvement_surcharge double, total_amount double, congestion_surcharge double,
    Airport_fee double, cbd_congestion_fee double,
    source_file_id integer, source_row_number bigint, source_batch_id varchar, loaded_at timestamp
)
"""


@data_exporter
def export_data(df_files, df_zone, df_shape, *args, **kwargs):
    con = duckdb.connect(os.getenv('DUCKDB_PATH', '/home/src/warehouse/taxi_t3.duckdb'))
    try:
        con.execute(f"set memory_limit = '{os.getenv('DUCKDB_MEMORY_LIMIT', '2GB')}'")
        con.execute(f"set threads = {os.getenv('DUCKDB_THREADS', '2')}")
        con.execute(f"set temp_directory = '{os.getenv('DUCKDB_TEMP_DIR', '/home/src/tmp')}'")
        con.execute(CREATE_YELLOW_TRIP)

        batch_id = con.execute("select batch_id from audit.etl_batch where status = 'RUNNING' order by batch_seq desc limit 1").fetchall()[0][0]
        lset = con.execute("select lset from etl.metadata where source_name = 'taxi_parquet'").fetchall()[0][0]

        con.register('df_zone_view', df_zone)
        con.execute('create or replace table stage.taxi_zone as select * from df_zone_view')
        con.register('df_shape_view', df_shape)
        con.execute('create or replace table stage.taxi_zone_shape as select * from df_shape_view')

        total_rows = 0
        for row in df_files.itertuples(index=False):
            t0 = time.monotonic()
            cols = [c[0] for c in con.execute('describe select * from read_parquet(?)', [row.file_path]).fetchall()]
            missing = set(RAW_COLS) - set(cols)
            if missing:
                raise ValueError(f'{row.source_file} thiếu cột bắt buộc: {sorted(missing)}')
            cbd_expr = 'cbd_congestion_fee' if 'cbd_congestion_fee' in cols else 'cast(null as double) as cbd_congestion_fee'  # TV17
            select_cols = ', '.join(RAW_COLS + [cbd_expr])

            con.execute('begin transaction')
            try:
                con.execute('delete from stage.yellow_trip where source_file_id = ?', [row.source_file_id])
                con.execute(f"""
                    insert into stage.yellow_trip
                    select {select_cols}, ?, row_number() over (), ?, current_timestamp
                    from read_parquet(?)
                """, [row.source_file_id, batch_id, row.file_path])
                n_rows = con.execute('select count(*) from stage.yellow_trip where source_file_id = ?', [row.source_file_id]).fetchall()[0][0]
                elapsed = round(time.monotonic() - t0, 2)
                con.execute("""
                    insert into audit.source_manifest (batch_id, source_file_id, source_file, source_checksum, row_count, column_list)
                    values (?, ?, ?, ?, ?, ?)
                """, [batch_id, row.source_file_id, row.source_file, row.source_checksum, n_rows, ','.join(cols)])
                con.execute("""
                    insert into audit.etl_step_log (batch_id, step, table_name, rows_read, rows_loaded, rows_rejected, status, error_message)
                    values (?, 'duckdbloader', ?, ?, ?, 0, 'SUCCESS', ?)
                """, [batch_id, row.source_file, n_rows, n_rows, f'{elapsed}s'])
                con.execute('commit')
                total_rows += n_rows
            except Exception as exc:
                con.execute('rollback')
                con.execute("insert into audit.etl_step_log (batch_id, step, table_name, status, error_message) values (?, 'duckdbloader', ?, 'FAILED', ?)", [batch_id, row.source_file, str(exc)[:500]])
                raise

        new_cet = max(lset, df_files['month_end'].max().to_pydatetime()) if len(df_files) > 0 else lset
        con.execute("update etl.metadata set cet = ? where source_name = 'taxi_parquet'", [new_cet])
    finally:
        con.close()
    return {
        'batch_id': batch_id,
        'file_ids': df_files['source_file_id'].astype(int).tolist(),
        'files_loaded': len(df_files),
        'rows_loaded': total_rows,
        'cet': str(new_cet),
    }
