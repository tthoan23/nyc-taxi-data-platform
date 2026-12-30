# Nhận: không có đầu vào (khởi chạy đầu pipeline).
# Làm:  chạy sql/00_schemas.sql, đóng các batch RUNNING còn sót thành FAILED và mở batch RUNNING mới.
# Trả:  mã batch_id vừa tạo (dạng LOAD_yyyymmdd_hhmmss).
import os
from datetime import datetime
import duckdb

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom


@custom
def transform_custom(*args, **kwargs):
    db_path = os.getenv('DUCKDB_PATH', '/home/src/warehouse/taxi_t3.duckdb')
    batch_id = f"LOAD_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    con = duckdb.connect(db_path)
    try:
        con.execute(f"set memory_limit = '{os.getenv('DUCKDB_MEMORY_LIMIT', '2GB')}'")
        con.execute(f"set threads = {os.getenv('DUCKDB_THREADS', '2')}")
        con.execute(f"set temp_directory = '{os.getenv('DUCKDB_TEMP_DIR', '/home/src/tmp')}'")

        with open('/home/src/sql/00_schemas.sql', encoding='utf-8') as f:
            con.execute(f.read())

        # Batch RUNNING còn sót từ lần chạy lỗi trước -> đánh dấu FAILED
        con.execute("""
            update audit.etl_batch
            set status = 'FAILED', ended_at = current_timestamp
            where status = 'RUNNING'
        """)
        con.execute("""
            insert into audit.etl_batch (batch_id, batch_type, status, started_at)
            values (?, 'INCREMENTAL', 'RUNNING', current_timestamp)
        """, [batch_id])
    finally:
        con.close()

    return batch_id
