# Nhận: tóm tắt từ block clean_stage.
# Làm:  chạy dbt seed để nạp 3 dimension mã cố định (dim_vendor, dim_rate_code, dim_payment_type) vào schema dds.
# Trả:  tóm tắt kết quả để chuyển tiếp sang các block dbt phía sau.
import subprocess

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom


@custom
def transform_custom(clean_summary, *args, **kwargs):
    cmd = ['dbt', 'seed', '--project-dir', '/home/src/taxi_dbt', '--profiles-dir', '/home/src/taxi_dbt']
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError(f'dbt seed failed (exit {res.returncode})')
    return clean_summary
