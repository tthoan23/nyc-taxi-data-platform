FROM python:3.11-slim

WORKDIR /home/src

RUN apt-get update && apt-get install -y --no-install-recommends build-essential git && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "duckdb>=1.1.0" "pandas>=2.1.0,<3.0.0" "mage-ai>=0.9.73" "dbt-core>=1.8.0" "dbt-duckdb>=1.8.0"

# Xử lý shapefile và xuất TopoJSON (báo cáo mục 5.5). Chỉ dùng wheel của pip, không cần GDAL cài bằng apt.
RUN pip install --no-cache-dir geopandas==1.0.1 shapely==2.2.0 pyogrio==0.13.0 pyproj==3.7.2 topojson==1.9

EXPOSE 6789
