from os import path
from mage_ai.io.duckdb import DuckDB
from mage_ai.io.config import ConfigFileLoader
from mage_ai.settings.repo import get_repo_path

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@data_loader
def load_data(*args, **kwargs):
    config_path = path.join(get_repo_path(), 'io_config.yaml')
    config_profile = 'duckdb_warehouse'

    with DuckDB.with_config(ConfigFileLoader(config_path, config_profile)) as loader:
        df_meta = loader.load("SELECT source_name, lset FROM etl.metadata;")

    return df_meta


@test
def test_output(output, *args) -> None:
    assert output is not None, 'The output is undefined'