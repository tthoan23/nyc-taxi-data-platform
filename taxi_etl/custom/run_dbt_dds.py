"""
Block Mage (Custom, Python): chạy dbt seed, run, test rồi đóng đúng các batch mà lần chạy này xử lý.

Các bước:
  1. Chụp danh sách batch đang INGESTED và các source_file_id của chúng (batch_ids, source_file_ids).
     Batch nạp thêm sau thời điểm chụp không bị đóng nhầm.
  2. dbt seed; dbt run cho mọi model, trừ model incremental và schema olap (agg_*, cube_*: các khối DBT của Mage dựng sau Fact).
  3. Với mỗi model incremental (Fact): chạy từng file một, dbt run --select <model> --vars
     '{"source_file_ids": [id], "batch_ids": [...]}'. Fact xóa rồi chèn lại theo source_file_id, không dùng
     mốc thời gian; chạy từng file giữ bộ nhớ nhỏ và nối theo thứ tự thời gian. Model chưa có bảng thì
     dựng từ mọi file trong staging. full_refresh = true dựng lại từ đầu.
  4. dbt test (bỏ tag acceptance và test của schema olap, chạy ở block test_olap). Kết quả từng test ghi vào audit.test_log, gắn với batch mới nhất của lần chạy,
     kể cả khi có test lỗi. Tất cả qua thì chuyển ĐÚNG các batch đã chụp sang SUCCESS.
  5. run_acceptance = true: dựng audit.acceptance_check và chạy test nghiệm thu đối soát profiling (mức warn,
     không làm lần chạy thất bại), ghi vào audit.test_log với suite ACCEPTANCE. Dùng một lần sau khi nạp đủ 24 tháng.
Nếu có bước lỗi: lần chạy (etl_run) ghi FAILED kèm lỗi, batch giữ INGESTED để lần sau chạy lại.
"""
import json
import os
import subprocess

import duckdb

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test

DBT_DIR = os.environ.get('DBT_PROJECT_DIR', '/home/src/taxi_dbt')
DUCKDB_PATH = os.environ.get('DUCKDB_PATH', '/home/src/warehouse/taxi.duckdb')
EXPECTED_DWH = {'dim_date', 'dim_time', 'dim_location', 'dim_vendor', 'dim_rate_code', 'dim_payment_type',
                'dim_trip_profile', 'dim_location_geometry', 'fact_taxi_trip'}


def dbt(args, vars_=None, check=True):
    cmd = ['dbt'] + args + (['--vars', json.dumps(vars_)] if vars_ else [])
    env = dict(os.environ, DBT_PROFILES_DIR=DBT_DIR)
    result = subprocess.run(cmd, cwd=DBT_DIR, env=env, capture_output=True, text=True)
    print(result.stdout)
    if check and result.returncode != 0:
        raise RuntimeError(f"Lệnh {' '.join(cmd)} thất bại:\n{result.stderr or result.stdout}")
    return result


def snapshot():
    """Batch đang INGESTED và các file (source_file_id) mà chúng đã nạp."""
    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        batches = [b for (b,) in con.execute(
            "select batch_id from audit.etl_batch where status = 'INGESTED' order by batch_seq").fetchall()]
        files = []
        if batches:
            files = [f for (f,) in con.execute(
                "select distinct source_file_id from staging.yellow_trips where source_batch_id in "
                f"({','.join('?' for _ in batches)}) order by 1", batches).fetchall()]
        all_files = [f for (f,) in con.execute(
            'select distinct source_file_id from staging.yellow_trips order by 1').fetchall()]
        return batches, files, all_files
    finally:
        con.close()


def table_exists(name):
    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        return con.execute('select count(*) from information_schema.tables where table_name = ?', [name]).fetchone()[0] > 0
    finally:
        con.close()


def log_tests(batch_id, suite):
    """Ghi kết quả của lần dbt test vừa chạy (target/run_results.json) vào audit.test_log, mỗi test một dòng."""
    with open(os.path.join(DBT_DIR, 'target', 'run_results.json'), encoding='utf-8') as f:
        run_results = json.load(f)
    with open(os.path.join(DBT_DIR, 'target', 'manifest.json'), encoding='utf-8') as f:
        nodes = json.load(f)['nodes']
    invocation = run_results['metadata']['invocation_id']
    rows = []
    for r in run_results['results']:
        node = nodes.get(r['unique_id'], {})
        if node.get('resource_type') != 'test':
            continue
        attached = (node.get('attached_node') or '').split('.')[-1] or None
        rows.append([batch_id, suite, invocation, node.get('name', r['unique_id']), attached, node.get('column_name'),
                     r['status'], r.get('failures'), r.get('execution_time'), (r.get('message') or None)])
    if not rows:
        return 0
    con = duckdb.connect(DUCKDB_PATH)
    try:
        con.executemany("""insert into audit.test_log (batch_id, suite, dbt_invocation_id, test_name, model_name,
                              column_name, status, failures, execution_seconds, message)
                              values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", rows)
    finally:
        con.close()
    return len(rows)


def latest_batch():
    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        row = con.execute('select batch_id from audit.etl_batch order by batch_seq desc limit 1').fetchone()
        return row[0] if row else None
    finally:
        con.close()


def finish(batches, status, error=None):
    """Đổi trạng thái đúng các batch trong danh sách (và lần chạy của chúng)."""
    if not batches:
        return
    marks = ','.join('?' for _ in batches)
    con = duckdb.connect(DUCKDB_PATH)
    try:
        if status == 'SUCCESS':
            con.execute(f"update audit.etl_batch set status = 'SUCCESS', ended_at = now() where batch_id in ({marks})", batches)
        con.execute(f"""update audit.etl_run set status = ?, ended_at = now(), error_message = ?
                        where batch_id in ({marks}) and status = 'INGESTED'""", [status, error] + batches)
    finally:
        con.close()


@custom
def run_dbt_dds(*args, **kwargs):
    full_refresh = str(kwargs.get('full_refresh', 'false')).lower() == 'true'
    run_acceptance = str(kwargs.get('run_acceptance', 'false')).lower() == 'true'
    batches, files, all_files = snapshot()
    base_vars = {'batch_ids': batches}
    log_batch = batches[-1] if batches else latest_batch()
    try:
        dbt(['seed'], base_vars)
        incremental = [m for m in dbt(['ls', '--resource-type', 'model', '--select', 'config.materialized:incremental',
                                       '--output', 'name', '--quiet']).stdout.split() if m and not m.startswith('[')]
        dbt(['run', '--exclude'] + incremental + ['tag:olap', 'tag:acceptance'], base_vars)   # schema olap do các khối DBT của Mage dựng sau
        for model in incremental:
            ids = all_files if (full_refresh or not table_exists(model)) else files
            for i, file_id in enumerate(ids):
                flags = ['--full-refresh'] if (full_refresh and i == 0) else []
                dbt(['run', '--select', model] + flags, dict(base_vars, source_file_ids=[file_id]))
        tested = dbt(['test', '--exclude', 'tag:acceptance', 'path:models/olap', 'path:tests/olap'], base_vars, check=False)   # test olap chạy ở test_olap
        if log_batch:
            print(f'audit.test_log: {log_tests(log_batch, "STRUCTURE")} dòng cho batch {log_batch}')
        if tested.returncode != 0:
            raise RuntimeError(f"dbt test thất bại:\n{tested.stderr or tested.stdout}")
    except Exception as ex:
        finish(batches, 'FAILED', str(ex)[:2000])    # batch giữ INGESTED để chạy lại
        raise
    finish(batches, 'SUCCESS')

    if run_acceptance:   # mức warn: test lệch không làm lần chạy thất bại, chi tiết ở audit.acceptance_check
        dbt(['run', '--select', 'tag:acceptance'], base_vars)
        dbt(['test', '--select', 'tag:acceptance'], base_vars)
        print(f'audit.test_log: {log_tests(log_batch, "ACCEPTANCE")} dòng cho batch {log_batch}')

    con = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        return con.execute("""
            select table_schema, table_name from information_schema.tables
            where table_schema in ('intermediate', 'dwh', 'audit') order by table_schema, table_name
        """).df()
    finally:
        con.close()


@test
def test_output(output, *args) -> None:
    assert output is not None, 'Output is undefined'
    missing = EXPECTED_DWH - set(output['table_name'].values)
    assert not missing, f'Thiếu bảng trong dwh: {sorted(missing)}'
