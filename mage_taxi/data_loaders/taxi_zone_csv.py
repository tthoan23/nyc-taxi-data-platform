import os
import pandas as pd

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@data_loader
def load_data_from_file(df_meta, *args, **kwargs):
    file_path = '/home/src/data/landing/taxi_zone_lookup.csv'
    row = df_meta[df_meta['source_name'] == 'taxi_zone_csv']
    lset = row['lset'].iloc[0] if not row.empty else None

    file_mtime = pd.to_datetime(os.path.getmtime(file_path), unit='s')
    if lset is not None and file_mtime <= pd.to_datetime(lset):
        return pd.DataFrame()

    return pd.read_csv(file_path, keep_default_na=False)


@test
def test_output(output, *args) -> None:
    assert output is not None, 'The output is undefined'