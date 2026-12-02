"""
Block Mage (Custom, Python): chạy dbt seed + dbt run, rồi đóng batch nạp là SUCCESS.

Thứ tự model: intermediate.clean_yellow_taxi_trip, audit.duplicate_log, rồi dim/fact trong schema dwh.
Batch do ingest_parquet mở ở trạng thái INGESTED; chỉ khi dbt chạy xong mới chuyển sang SUCCESS.
Từ GĐ2: schema dwh gồm các dimension (Fact được thêm ở GĐ3).
"""
import os
import subprocess

import duckdb

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test

DBT_DIR = os.environ.get('DBT_PROJECT_DIR', '/home/src/taxi_dbt')
DUCKDB_PATH = os.environ.get('DUCKDB_PATH', '/home/src/warehouse/taxi.duckdb')


def close_batch(status, error=None):
    """Đổi mọi batch đang INGESTED (và lần chạy của chúng) sang SUCCESS hoặc FAILED.

    dbt luôn dựng từ toàn bộ staging nên một lần dbt xong là phủ mọi batch đã nạp trước đó."""
    con = duckdb.connect(DUCKDB_PATH)
    try:
        con.execute("update audit.etl_batch set status = ?, ended_at = now() where status = 'INGESTED'", [status])
        con.execute("""
            update audit.etl_run set status = ?, ended_at = now(), error_message = ?
            where status = 'INGESTED'
        """, [status, error])
    finally:
        con.close()


@custom
def run_dbt_dds(*args, **kwargs):
    env = os.environ.copy()
    env['DBT_PROFILES_DIR'] = DBT_DIR

    for cmd in [['dbt', 'seed'], ['dbt', 'run']]:
        result = subprocess.run(cmd, cwd=DBT_DIR, env=env, capture_output=True, text=True)
        print(result.stdout)
        if result.returncode != 0:
            msg = f"Lệnh {' '.join(cmd)} thất bại:\n{result.stderr or result.stdout}"
            close_batch('FAILED', msg[:2000])
            raise RuntimeError(msg)

    close_batch('SUCCESS')

    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        return con.execute("""
            select table_schema, table_name
            from information_schema.tables
            where table_schema in ('intermediate', 'dwh', 'audit')
            order by table_schema, table_name
        """).df()
    finally:
        con.close()


@test
def test_output(output, *args) -> None:
    assert output is not None, 'Output is undefined'
    expected = {'dim_date', 'dim_time', 'dim_location', 'dim_vendor', 'dim_rate_code', 'dim_payment_type',
                'dim_trip_profile', 'dim_location_geometry'}
    missing = expected - set(output['table_name'].values)
    assert not missing, f'Thiếu bảng trong dwh: {sorted(missing)}'   # Fact được thêm ở GĐ3
