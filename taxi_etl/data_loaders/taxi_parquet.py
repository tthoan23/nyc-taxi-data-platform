# Nhận: bảng etl.metadata (lset và SHA-256 lần nạp SUCCESS gần nhất).
# Làm:  lập danh sách tối đa 2 file tháng mới hơn lset (điểm A) và file tháng cũ đổi SHA-256 (điểm B).
# Trả:  DataFrame danh sách file cần nạp; chưa đọc dữ liệu chuyến đi.
import glob
import hashlib
import json
import os
import pandas as pd

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


@data_loader
def load_data(df_meta, *args, **kwargs):
    lset = df_meta.set_index('source_name').loc['taxi_parquet', 'lset']
    manifest = json.loads(df_meta['manifest_json'].iloc[0])
    max_files = int(kwargs.get('max_files', os.getenv('MAX_FILES_PER_RUN', '2')))

    new_files, reposted = [], []
    for path in sorted(glob.glob('/home/src/data/raw/yellow_tripdata_*.parquet')):
        name = os.path.basename(path)
        month = name[16:23]                                   # '2024-01'
        month_end = pd.Period(month, 'M').end_time.floor('s') # 2024-01-31 23:59:59
        row = {
            'file_path': path,
            'source_file': name,
            'source_file_id': int(month.replace('-', '')),
            'month_end': month_end,
            'source_checksum': _sha256(path),
        }
        if month_end > lset:
            new_files.append({**row, 'is_reposted': False})
        elif name not in manifest or row['source_checksum'] != manifest[name]:
            reposted.append({**row, 'is_reposted': True})

    cols = ['file_path', 'source_file', 'source_file_id', 'month_end', 'source_checksum', 'is_reposted']
    return pd.DataFrame((reposted + new_files)[:max_files], columns=cols)
