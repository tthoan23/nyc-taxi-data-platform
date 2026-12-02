"""
Block Mage (Custom, Python): dựng dwh.dim_location_geometry từ shapefile bằng GeoPandas (báo cáo mục 5.5).

- Đọc taxi_zones.zip (shapefile Taxi Zones, EPSG:2263 NAD83 / New York Long Island, đơn vị feet).
- Kiểm tra: đúng 263 hình, LocationID 1-263 duy nhất, không có 264/265, hình hợp lệ và không rỗng.
- Centroid tính trong hệ tọa độ phẳng EPSG:2263 rồi đổi sang EPSG:4326 (tính trên độ/vĩ độ sẽ lệch).
- Hình đổi sang EPSG:4326, lưu dạng WKT (6 chữ số thập phân, ~0,1 m) vào bảng dwh.dim_location_geometry:
  location_key, geometry, geometry_type, centroid_lat, centroid_lon. Mỗi zone một dòng; 264, 265 và khóa 0 không có dòng.
- Xuất TopoJSON cho Shape Map của Power BI (thuộc tính: location_key, zone_name, borough_name).

Biến của pipeline (đều tùy chọn):
  raw_dir        mặc định /home/src/data/raw (file taxi_zones.zip do block fetch_reference_files đưa vào)
  shapefile_zip  mặc định <raw_dir>/taxi_zones.zip
  topojson_path  mặc định /home/src/data/export_parquet/taxi_zones.topojson
"""
import os
import zipfile

import duckdb
import geopandas as gpd
import topojson as tp

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test

DUCKDB_PATH = os.environ.get('DUCKDB_PATH', '/home/src/warehouse/taxi.duckdb')
MEMORY_LIMIT = os.environ.get('DUCKDB_MEMORY_LIMIT', '3GB')
SOURCE_CRS = 2263
EXPECTED_ZONES = 263
WKT_PRECISION = 6          # chữ số thập phân của độ: ~0,1 m
TOPO_QUANTIZE = 100000     # lượng tử hóa tọa độ TopoJSON, giữ file nhỏ cho Power BI


def load_zones(zip_path):
    """Đọc và kiểm tra shapefile; trả về GeoDataFrame (EPSG:2263) sắp theo LocationID."""
    if not os.path.exists(zip_path):
        raise FileNotFoundError(f'Không thấy {zip_path}. Đặt taxi_zones.zip vào data/raw/.')
    with zipfile.ZipFile(zip_path) as z:
        shp = [n for n in z.namelist() if n.lower().endswith('.shp')]
    if len(shp) != 1:
        raise ValueError(f'{zip_path} phải có đúng một file .shp, thấy {shp}')
    zones = gpd.read_file(f'zip://{zip_path}!{shp[0]}')
    if zones.crs is None or zones.crs.to_epsg() != SOURCE_CRS:
        raise ValueError(f'Hệ tọa độ nguồn phải là EPSG:{SOURCE_CRS}, thấy {zones.crs}')
    ids = zones['LocationID'].astype(int)
    if len(zones) != EXPECTED_ZONES or ids.duplicated().any():
        raise ValueError(f'Cần {EXPECTED_ZONES} hình, LocationID duy nhất; thấy {len(zones)} hình')
    if sorted(ids) != list(range(1, EXPECTED_ZONES + 1)):
        raise ValueError('LocationID trong shapefile phải là 1-263 (không có 264, 265)')
    if not zones.geometry.is_valid.all() or zones.geometry.is_empty.any():
        raise ValueError('Có hình không hợp lệ hoặc rỗng')
    zones = zones.assign(LocationID=ids).sort_values('LocationID').reset_index(drop=True)
    return zones


def build_tables(zones):
    centroids = zones.geometry.centroid.to_crs(4326)
    geo = zones.to_crs(4326)
    table = {
        'location_key': zones['LocationID'].astype('int32'),
        'geometry': geo.geometry.to_wkt(rounding_precision=WKT_PRECISION),
        'geometry_type': geo.geometry.geom_type,
        'centroid_lat': centroids.y,
        'centroid_lon': centroids.x,
    }
    import pandas as pd
    df = pd.DataFrame(table)
    topo_src = geo[['geometry']].assign(
        location_key=zones['LocationID'].astype(int),
        zone_name=zones['zone'], borough_name=zones['borough'])
    return df, topo_src


@custom
def build_location_geometry(*args, **kwargs):
    raw_dir = kwargs.get('raw_dir', '/home/src/data/raw')
    zip_path = kwargs.get('shapefile_zip', os.path.join(raw_dir, 'taxi_zones.zip'))
    topo_path = kwargs.get('topojson_path', '/home/src/data/export_parquet/taxi_zones.topojson')
    zones = load_zones(zip_path)
    df, topo_src = build_tables(zones)

    con = duckdb.connect(DUCKDB_PATH)
    try:
        con.execute(f"set memory_limit = '{MEMORY_LIMIT}'")
        con.execute('create schema if not exists dwh')
        con.register('geometry_df', df)
        con.execute('create or replace table dwh.dim_location_geometry as select * from geometry_df')
        n = con.execute('select count(*) from dwh.dim_location_geometry').fetchone()[0]
    finally:
        con.close()

    os.makedirs(os.path.dirname(topo_path), exist_ok=True)
    topo = tp.Topology(topo_src, prequantize=TOPO_QUANTIZE)
    topo.to_json(topo_path)
    size_mb = os.path.getsize(topo_path) / 1e6
    print(f'dwh.dim_location_geometry: {n} dòng; {topo_path}: {size_mb:.2f} MB')
    return {'rows': n, 'topojson_mb': round(size_mb, 2)}


@test
def test_output(output, *args) -> None:
    assert output is not None, 'Output is undefined'
    assert output['rows'] == EXPECTED_ZONES, f"Cần {EXPECTED_ZONES} dòng hình học, có {output['rows']}"
