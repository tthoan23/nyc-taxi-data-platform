# Nhận: bảng etl.metadata từ get_lset_cet (chỉ để giữ thứ tự luồng).
# Làm:  đọc shapefile taxi_zones.zip bằng GeoPandas, chuẩn hóa hình hợp lệ và đổi sang EPSG:4326 (báo cáo 5.5).
# Trả:  DataFrame gồm LocationID, geometry_wkt, geometry_type, centroid_lat, centroid_lon.
import geopandas as gpd
import pandas as pd

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader


@data_loader
def load_data(df_meta, *args, **kwargs):
    gdf = gpd.read_file('zip:///home/src/data/raw/taxi_zones.zip!taxi_zones/taxi_zones.shp')
    gdf['geometry'] = gdf.geometry.make_valid()

    # Tính centroid trên hệ chiếu phẳng EPSG:2263 rồi mới đổi sang EPSG:4326
    centroids = gdf.geometry.centroid.to_crs(epsg=4326)
    geom_4326 = gdf.geometry.to_crs(epsg=4326)

    return pd.DataFrame({
        'LocationID': gdf['LocationID'].astype(int),
        'geometry_wkt': geom_4326.to_wkt(),
        'geometry_type': geom_4326.geom_type,
        'centroid_lat': centroids.y,
        'centroid_lon': centroids.x,
    })
