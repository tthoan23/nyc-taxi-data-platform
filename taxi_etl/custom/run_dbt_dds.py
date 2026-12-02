"""
Block Mage (Custom, Python): chạy dbt seed + dbt run, rồi đóng batch nạp là SUCCESS.

Thứ tự model: intermediate.clean_yellow_taxi_trip, audit.duplicate_log, rồi dim/fact trong schema dwh.
Batch do ingest_parquet mở ở trạng thái INGESTED; chỉ khi dbt chạy xong mới chuyển sang SUCCESS.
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
    """Đổi batch INGESTED gần nhất (và lần chạy của nó) sang SUCCESS hoặc FAILED."""
    con = duckdb.connect(DUCKDB_PATH)
    try:
        row = con.execute("""
            select batch_id from audit.etl_batch where status = 'INGESTED'
            order by batch_seq desc limit 1
        """).fetchone()
        if row is None:
            return
        batch_id = row[0]
        con.execute("update audit.etl_batch set status = ?, ended_at = now() where batch_id = ?",
                    [status, batch_id])
        con.execute("""
            update audit.etl_run set status = ?, ended_at = now(), error_message = ?
            where batch_id = ? and status = 'INGESTED'
        """, [status, error, batch_id])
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
    assert 'fact_taxi_trip' in output['table_name'].values, 'Thiếu bảng dwh.fact_taxi_trip'
