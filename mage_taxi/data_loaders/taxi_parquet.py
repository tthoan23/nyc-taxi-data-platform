import glob
import os
import calendar
import pandas as pd

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@data_loader
def load_parquet_manifest(df_meta, *args, **kwargs):
    row = df_meta[df_meta['source_name'] == 'taxi_parquet']
    lset = pd.to_datetime(row['lset'].iloc[0]) if not row.empty else pd.Timestamp('1990-01-01')

    files = sorted(glob.glob('/home/src/data/landing/yellow_tripdata_*.parquet'))
    new_files = []
    for f in files:
        fname = os.path.basename(f)
        ym = fname.replace('yellow_tripdata_', '').replace('.parquet', '')
        year, month = map(int, ym.split('-'))
        last_day = calendar.monthrange(year, month)[1]
        period_end = pd.Timestamp(year=year, month=month, day=last_day, hour=23, minute=59, second=59)

        if period_end > lset:
            new_files.append({
                'file_path': f,
                'file_name': fname,
                'period_end': str(period_end)
            })

    return pd.DataFrame(new_files)


@test
def test_output(output, *args) -> None:
    assert output is not None, 'The output is undefined'