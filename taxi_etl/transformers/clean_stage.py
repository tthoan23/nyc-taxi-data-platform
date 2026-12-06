# Nhận: tóm tắt batch (batch_id, file_ids) từ duckdbloader.
# Làm:  đọc và chạy 3 bước SQL trong sql/clean_stage.sql (khử trùng TV01/TV02, chuẩn hóa TV03, áp cờ + cột đếm + Trip Profile) để tạo stage.clean_trip.
# Trả:  tóm tắt số dòng sạch và số dòng trùng đã ghi vào audit.duplicate_log.
import os, duckdb

if 'transformer' not in globals():
    from mage_ai.data_preparation.decorators import transformer

SQL_PATH = '/home/src/sql/clean_stage.sql'


def run_clean_sql(con, file_ids):
    ids_sql = ', '.join(str(int(x)) for x in file_ids) if file_ids else '-1'
    ids_str = ', '.join(f"'{int(x)}'" for x in file_ids) if file_ids else "'-1'"
    with open(SQL_PATH, encoding='utf-8') as f:
        sql = f.read().format(file_ids=ids_sql, file_ids_str=ids_str)
    con.execute(sql)


@transformer
def transform(load_summary, *args, **kwargs):
    con = duckdb.connect(os.getenv('DUCKDB_PATH', '/home/src/warehouse/taxi_t3.duckdb'))
    try:
        con.execute(f"set memory_limit = '{os.getenv('DUCKDB_MEMORY_LIMIT', '2GB')}'")
        con.execute(f"set threads = {os.getenv('DUCKDB_THREADS', '2')}")
        con.execute(f"set temp_directory = '{os.getenv('DUCKDB_TEMP_DIR', '/home/src/tmp')}'")
        file_ids = load_summary.get('file_ids', [])
        run_clean_sql(con, file_ids)
        n_clean = con.execute('select count(*) from stage.clean_trip').fetchall()[0][0]
        n_dup = con.execute('select count(*) from audit.duplicate_log').fetchall()[0][0]
    finally:
        con.close()
    return {'batch_id': load_summary['batch_id'], 'file_ids': file_ids, 'clean_rows': n_clean, 'duplicate_rows': n_dup}
