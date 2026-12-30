# Nhận: bảng etl.metadata từ get_lset_cet (chỉ để giữ thứ tự luồng).
# Làm:  đọc file taxi_zone_lookup.csv, giữ nguyên chuỗi "N/A" không đổi thành NULL (báo cáo 5.4).
# Trả:  DataFrame 265 vùng taxi.
import pandas as pd

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader


@data_loader
def load_data(df_meta, *args, **kwargs):
    return pd.read_csv('/home/src/data/raw/taxi_zone_lookup.csv', keep_default_na=False)
