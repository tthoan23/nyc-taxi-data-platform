# Nhận: batch_id từ block init_duckdb.
# Làm:  đọc bảng etl.metadata và SHA-256 gần nhất (batch SUCCESS) từ audit.source_manifest.
# Trả:  DataFrame metadata kèm batch_id và manifest_json để 3 block đọc nguồn chạy song song không mở DuckDB.
import json
import os
import duckdb

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom


@custom
def transform_custom(batch_id, *args, **kwargs):
    db_path = os.getenv('DUCKDB_PATH', '/home/src/warehouse/taxi_t3.duckdb')

    con = duckdb.connect(db_path)
    try:
        df_meta = con.execute('select source_name, lset, cet from etl.metadata').df()
        rows = con.execute("""
            select m.source_file, m.source_checksum
            from audit.source_manifest m
            join audit.etl_batch b on b.batch_id = m.batch_id
            where b.status = 'SUCCESS'
            qualify row_number() over (partition by m.source_file order by b.batch_seq desc) = 1
        """).fetchall()
    finally:
        con.close()

    df_meta['batch_id'] = batch_id
    df_meta['manifest_json'] = json.dumps(dict(rows))
    return df_meta
