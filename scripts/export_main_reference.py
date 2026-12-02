"""
Xuất số liệu đối chiếu từ warehouse.duckdb cũ của nhánh main ra CSV (chỉ đọc, không sửa file cũ),
để có thể chuyển file cũ đi mà vẫn đối chiếu được bản mới.

Cách dùng (trong container):
    python scripts/export_main_reference.py /old/warehouse.duckdb docs/doi-chieu-main.csv

Cột CSV: section, object, year_month, vendor_id, metric, value
  table_rows            số dòng của mọi bảng trong file cũ
  raw_by_month_vendor   dòng thô stage.raw_yellow_taxi_trip theo tháng đón x VendorID (chưa làm sạch)
  fact_by_month_vendor  dds.fact_taxi_trip (đã lọc, khử trùng theo thiết kế cũ): số chuyến, tổng total_amount
"""
import csv
import os
import sys

import duckdb

db_path, out_path = sys.argv[1], sys.argv[2]
con = duckdb.connect(db_path, read_only=True)
con.execute("set memory_limit = '3GB'")
tmp = os.environ.get('DUCKDB_TEMP_DIR', '/home/src/tmp')
os.makedirs(tmp, exist_ok=True)
con.execute(f"set temp_directory = '{tmp}'")
con.execute('set preserve_insertion_order = false')

rows = []
tables = con.execute("""
    select table_schema, table_name from information_schema.tables
    where table_schema not in ('information_schema', 'pg_catalog') order by 1, 2
""").fetchall()
have = {f'{s}.{t}' for s, t in tables}
for s, t in tables:
    n, = con.execute(f'select count(*) from "{s}"."{t}"').fetchone()
    rows.append(('table_rows', f'{s}.{t}', '', '', 'rows', n))
    print(f'{s}.{t}: {n:,}', flush=True)

if 'stage.raw_yellow_taxi_trip' in have:
    for ym, v, n in con.execute("""
        select strftime(tpep_pickup_datetime, '%Y-%m'), VendorID, count(*)
        from stage.raw_yellow_taxi_trip group by 1, 2 order by 1, 2
    """).fetchall():
        rows.append(('raw_by_month_vendor', 'stage.raw_yellow_taxi_trip', ym, v, 'rows', n))

if 'dds.fact_taxi_trip' in have and 'dds.dim_vendor' in have:
    for ym, v, n, rev in con.execute("""
        select strftime(f.pu_datetime, '%Y-%m'), d.vendor_id, count(*), round(sum(f.total_amount), 2)
        from dds.fact_taxi_trip f left join dds.dim_vendor d using (vendor_key)
        group by 1, 2 order by 1, 2
    """).fetchall():
        rows.append(('fact_by_month_vendor', 'dds.fact_taxi_trip', ym, v, 'trips', n))
        rows.append(('fact_by_month_vendor', 'dds.fact_taxi_trip', ym, v, 'total_amount_sum', rev))

with open(out_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['section', 'object', 'year_month', 'vendor_id', 'metric', 'value'])
    w.writerows(rows)
print(f'Đã ghi {len(rows)} dòng vào {out_path}')
