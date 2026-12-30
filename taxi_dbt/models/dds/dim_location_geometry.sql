-- Nhận: bảng stage.taxi_zone_shape (263 vùng có hình học EPSG:4326 từ taxi_zones.zip).
-- Làm:  tạo bảng hỗ trợ dim_location_geometry (quan hệ 1:0..1 với dim_location, khóa = LocationID) (báo cáo 5.5, TV15).
-- Trả:  263 dòng trong dds.dim_location_geometry.
{{ config(materialized='incremental', unique_key='location_key', schema='dds') }}

select
    LocationID::integer as location_key,
    geometry_wkt as geometry,
    geometry_type,
    centroid_lat,
    centroid_lon
from {{ source('stage', 'taxi_zone_shape') }}
