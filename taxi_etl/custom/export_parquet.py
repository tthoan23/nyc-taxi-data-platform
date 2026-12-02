"""
Block Mage (Custom, Python): xuất bảng DDS cho Power BI ra data/export_parquet (báo cáo mục 7, 7.1).

Xuất 6 bảng tổng hợp agg_* và các dimension kèm dim_location_geometry (WKT). Không xuất fact_taxi_trip:
gần 90 triệu dòng, dashboard đọc các bảng tổng hợp (mục 7.1). TopoJSON do build_location_geometry ghi cùng thư mục.

- Mỗi bảng ra một file <tên bảng>.parquet, nén zstd. Ghi vào file .part rồi đổi tên, nên file đang dùng
  không bao giờ bị ghi dở; chạy lại ghi đè bằng bản mới.
- Đọc lại từng file để kiểm số dòng với bảng nguồn; lệch thì dừng với lỗi.

Biến của pipeline (đều tùy chọn):
  export_dir   mặc định /home/src/data/export_parquet
"""
import os

import duckdb

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test

DUCKDB_PATH = os.environ.get('DUCKDB_PATH', '/home/src/warehouse/taxi.duckdb')
MEMORY_LIMIT = os.environ.get('DUCKDB_MEMORY_LIMIT', '3GB')
TEMP_DIR = os.environ.get('DUCKDB_TEMP_DIR', '/home/src/tmp')
THREADS = os.environ.get('DUCKDB_THREADS', '2')

AGG_TABLES = ['agg_pickup_daily', 'agg_pickup_hourly', 'agg_dropoff_hourly',
              'agg_od_monthly', 'agg_profile_monthly', 'agg_quality_monthly']
DIM_TABLES = ['dim_date', 'dim_time', 'dim_location', 'dim_location_geometry',
              'dim_vendor', 'dim_rate_code', 'dim_payment_type', 'dim_trip_profile']
EXPORT_TABLES = AGG_TABLES + DIM_TABLES


def export_tables(con, export_dir, tables=EXPORT_TABLES, schema='dwh'):
    """Xuất từng bảng ra parquet và trả về {tên bảng: số dòng}, đã đối chiếu với bảng nguồn."""
    os.makedirs(export_dir, exist_ok=True)
    counts = {}
    for name in tables:
        final = os.path.join(export_dir, f'{name}.parquet')
        part = final + '.part'
        con.execute(f"copy (select * from {schema}.{name}) to '{part}' (format parquet, compression zstd)")
        n_src = con.execute(f'select count(*) from {schema}.{name}').fetchone()[0]
        n_out = con.execute(f"select count(*) from read_parquet('{part}')").fetchone()[0]
        if n_src != n_out:
            os.remove(part)
            raise RuntimeError(f'{name}: bảng nguồn {n_src} dòng nhưng file xuất {n_out} dòng')
        os.replace(part, final)
        counts[name] = n_out
    return counts


@custom
def export_parquet(*args, **kwargs):
    export_dir = kwargs.get('export_dir', '/home/src/data/export_parquet')
    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        con.execute(f"set memory_limit = '{MEMORY_LIMIT}'")
        con.execute(f"set threads = {int(THREADS)}")
        con.execute('set preserve_insertion_order = false')
        con.execute(f"set temp_directory = '{TEMP_DIR}'")
        counts = export_tables(con, export_dir)
    finally:
        con.close()
    for name, n in counts.items():
        size_mb = os.path.getsize(os.path.join(export_dir, f'{name}.parquet')) / 1e6
        print(f'{name}.parquet: {n:,} dòng, {size_mb:.2f} MB')
    return counts


@test
def test_output(output, *args) -> None:
    assert output is not None, 'Output is undefined'
    assert set(output) == set(EXPORT_TABLES), f'Thiếu bảng xuất: {set(EXPORT_TABLES) - set(output)}'
    assert all(n > 0 for n in output.values()), 'Có bảng xuất rỗng'
