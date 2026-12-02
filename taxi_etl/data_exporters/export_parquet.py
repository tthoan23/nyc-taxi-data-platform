"""
Block Mage (Data Exporter, Python generic): xuất bảng DDS và OLAP cho Power BI ra data/export_parquet (báo cáo mục 7, 7.1).

Xuất bằng COPY ... TO parquet nén zstd:
  - 7 dimension (schema dwh): dim_date, dim_time, dim_location, dim_vendor, dim_rate_code, dim_payment_type, dim_trip_profile
  - dim_location_geometry: chỉ cột không phải hình học (location_key, geometry_type, centroid_lat, centroid_lon);
    cột WKT quá lớn và Power BI vẽ bản đồ bằng taxi_zones.topojson do build_location_geometry ghi cùng thư mục
  - 6 bảng agg_* và 2 cube_* (schema olap)
KHÔNG xuất fact_taxi_trip: gần 90 triệu dòng (khoảng 6,4 GB trong DuckDB), máy 7,6 GB RAM không nạp nổi vào Power BI.
Dashboard đọc các bảng agg_* đã cộng sẵn (mục 7.1); chi tiết từng chuyến chỉ truy vấn trong DuckDB.

- Mỗi bảng ra một file <tên bảng>.parquet. Ghi vào file .part rồi đổi tên, nên file đang dùng không bao giờ bị ghi dở.
- Đọc lại từng file để kiểm số dòng với bảng nguồn; lệch thì dừng với lỗi.

Biến của pipeline (đều tùy chọn):
  export_dir   mặc định /home/src/data/export_parquet
"""
import os

import duckdb

if 'data_exporter' not in globals():
    from mage_ai.data_preparation.decorators import data_exporter
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test

DUCKDB_PATH = os.environ.get('DUCKDB_PATH', '/home/src/warehouse/taxi.duckdb')
MEMORY_LIMIT = os.environ.get('DUCKDB_MEMORY_LIMIT', '3GB')
TEMP_DIR = os.environ.get('DUCKDB_TEMP_DIR', '/home/src/tmp')
THREADS = os.environ.get('DUCKDB_THREADS', '2')

DIM_TABLES = ['dim_date', 'dim_time', 'dim_location', 'dim_vendor', 'dim_rate_code', 'dim_payment_type', 'dim_trip_profile']
AGG_TABLES = ['agg_pickup_daily', 'agg_pickup_hourly', 'agg_dropoff_hourly',
              'agg_od_monthly', 'agg_profile_monthly', 'agg_quality_monthly']
CUBE_TABLES = ['cube_revenue', 'cube_zone']
GEOMETRY_COLUMNS = 'location_key, geometry_type, centroid_lat, centroid_lon'   # bỏ cột geometry (WKT)

# tên file -> (bảng nguồn, danh sách cột)
EXPORTS = {name: (f'dwh.{name}', '*') for name in DIM_TABLES}
EXPORTS['dim_location_geometry'] = ('dwh.dim_location_geometry', GEOMETRY_COLUMNS)
EXPORTS.update({name: (f'olap.{name}', '*') for name in AGG_TABLES + CUBE_TABLES})


def export_tables(con, export_dir, exports=EXPORTS):
    """Xuất từng bảng ra parquet và trả về {tên file: số dòng}, đã đối chiếu với bảng nguồn."""
    os.makedirs(export_dir, exist_ok=True)
    counts = {}
    for name, (table, columns) in exports.items():
        final = os.path.join(export_dir, f'{name}.parquet')
        part = final + '.part'
        con.execute(f"copy (select {columns} from {table}) to '{part}' (format parquet, compression zstd)")
        n_src = con.execute(f'select count(*) from {table}').fetchone()[0]
        n_out = con.execute(f"select count(*) from read_parquet('{part}')").fetchone()[0]
        if n_src != n_out:
            os.remove(part)
            raise RuntimeError(f'{name}: bảng nguồn {n_src} dòng nhưng file xuất {n_out} dòng')
        os.replace(part, final)
        counts[name] = n_out
    return counts


@data_exporter
def export_data(data, *args, **kwargs):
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
    assert set(output) == set(EXPORTS), f'Thiếu bảng xuất: {set(EXPORTS) - set(output)}'
    assert all(n > 0 for n in output.values()), 'Có bảng xuất rỗng'
