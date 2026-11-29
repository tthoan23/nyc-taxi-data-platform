import os
import subprocess
import duckdb

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@custom
def run_dbt_dds(*args, **kwargs):
    dbt_dir = '/home/src/mage_taxi/dbt'
    env = os.environ.copy()
    env['DBT_PROFILES_DIR'] = dbt_dir

    for cmd in [['dbt', 'seed'], ['dbt', 'run']]:
        result = subprocess.run(
            cmd,
            cwd=dbt_dir,
            env=env,
            capture_output=True,
            text=True,
        )
        print(result.stdout)
        if result.returncode != 0:
            print(result.stderr)
            raise RuntimeError(f"Lệnh {' '.join(cmd)} thất bại:\n{result.stderr or result.stdout}")

    db_path = os.getenv('DUCKDB_DATABASE_PATH', '/home/src/data/duckdb/warehouse.duckdb')
    con = duckdb.connect(db_path, read_only=True)
    try:
        return con.execute("""
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema IN ('dds', 'etl')
            ORDER BY table_schema, table_name;
        """).df()
    finally:
        con.close()


@test
def test_output(output, *args) -> None:
    assert output is not None, 'Output is undefined'
    assert 'fact_taxi_trip' in output['table_name'].values, 'Thiếu bảng dds.fact_taxi_trip'