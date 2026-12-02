"""
Block Mage (Custom, Python): dbt test cho schema olap (agg_*, cube_*, olap_manifest) trước khi xuất parquet.

Chạy `dbt test` trên models/olap và tests/olap (khóa, khóa ngoại tới dimension, grain, đối soát tổng với Fact).
Kết quả từng test ghi vào audit.test_log với suite OLAP. Có test lỗi thì block thất bại và export_parquet không chạy,
nên file parquet cho Power BI luôn đi cùng bảng đã qua kiểm tra. Test của schema dwh nằm ở run_dbt_dds.
"""
import importlib.util
import os

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test

CODE_DIR = os.environ.get('USER_CODE_PATH', '/home/src/taxi_etl')


def load_run_dbt_dds():
    """Dùng lại hàm dbt() và log_tests() của run_dbt_dds để hai block ghi nhật ký giống nhau."""
    spec = importlib.util.spec_from_file_location('run_dbt_dds_mod', os.path.join(CODE_DIR, 'custom', 'run_dbt_dds.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@custom
def test_olap(*args, **kwargs):
    rd = load_run_dbt_dds()
    result = rd.dbt(['test', '--select', 'path:models/olap', 'path:tests/olap'], check=False)
    batch = rd.latest_batch()
    n = rd.log_tests(batch, 'OLAP') if batch else 0
    print(f'audit.test_log: {n} dòng (suite OLAP) cho batch {batch}')
    if result.returncode != 0:
        raise RuntimeError(f'dbt test cho schema olap thất bại:\n{result.stderr or result.stdout}')
    return {'tests': n, 'batch': batch}


@test
def test_output(output, *args) -> None:
    assert output is not None, 'Output is undefined'
    assert output['tests'] > 0, 'Không có test nào chạy'
