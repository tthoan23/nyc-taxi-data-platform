# Nhận: kết quả từ block dbt fact_taxi_trip.
# Làm:  chạy dbt test, ghi toàn bộ kết quả vào audit.test_log; đạt hết thì batch SUCCESS và gán LSET = CET, có lỗi thì batch FAILED, giữ nguyên LSET và báo lỗi.
# Trả:  tóm tắt batch_id, trạng thái và số test pass/fail.
import json, os
import duckdb
from dbt.cli.main import dbtRunner

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom


@custom
def transform_custom(*args, **kwargs):
    res = dbtRunner().invoke([
        'test', '--threads', '1',
        '--project-dir', '/home/src/taxi_dbt',
        '--profiles-dir', '/home/src/taxi_dbt',
    ])

    results_path = '/home/src/taxi_dbt/target/run_results.json'
    run_results = json.load(open(results_path, encoding='utf-8')) if os.path.exists(results_path) else {'results': []}
    inv_id = run_results.get('metadata', {}).get('invocation_id')
    tests = run_results.get('results', [])

    con = duckdb.connect(
        os.getenv('DUCKDB_PATH', '/home/src/warehouse/taxi_t3.duckdb'),
        config={'temp_directory': os.getenv('DUCKDB_TEMP_DIR', '/home/src/tmp')},
    )
    try:
        batch_id = con.execute("select batch_id from audit.etl_batch where status = 'RUNNING' order by batch_seq desc limit 1").fetchall()[0][0]
        n_pass, n_fail = 0, 0
        for r in tests:
            uid = r.get('unique_id', '')
            name = uid.split('.')[-1] if uid else 'unknown'
            status = r.get('status', 'error')
            if status == 'pass':
                n_pass += 1
            else:
                n_fail += 1
            con.execute("""
                insert into audit.test_log
                    (batch_id, suite, dbt_invocation_id, test_name, model_name, column_name, status, failures, execution_seconds, message)
                values (?, 'STRUCTURE', ?, ?, null, null, ?, ?, ?, ?)
            """, [batch_id, inv_id, name, status, r.get('failures'), r.get('execution_time'), (r.get('message') or '')[:500]])

        if res.success and n_fail == 0:
            con.execute("update audit.etl_batch set status = 'SUCCESS', ended_at = current_timestamp where batch_id = ?", [batch_id])
            con.execute("update etl.metadata set lset = greatest(lset, cet) where source_name = 'taxi_parquet'")
        else:
            con.execute("update audit.etl_batch set status = 'FAILED', ended_at = current_timestamp where batch_id = ?", [batch_id])
            raise RuntimeError(f'dbt test failed: {n_fail} failed, {n_pass} passed')
    finally:
        con.close()

    return {'batch_id': batch_id, 'status': 'SUCCESS', 'passed': n_pass, 'failed': n_fail}
