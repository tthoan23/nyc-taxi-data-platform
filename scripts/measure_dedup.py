"""
Đo trực tiếp trên file Parquet (không tạo file DuckDB, chỉ đọc) để đối soát báo cáo:
  - TV01: dòng trùng toàn bộ 20 cột nguồn (cùng record_hash)
  - TV02: dòng còn lại SAU khi loại TV01 mà cùng khóa 7 cột với >= 1 dòng khác
  - A1  : phần lệch total_amount so với tổng các khoản thành phần (khoản trống tính 0)

Khóa 7 cột: VendorID, giờ đón, giờ trả, vùng đón, vùng trả, fare_amount, total_amount.
Dòng được giữ trong nhóm TV01 là dòng có (source_file_id, source_row_number) nhỏ nhất.

Để vừa bộ nhớ, dữ liệu chia thành N bucket theo hash của khóa 7 cột (các dòng trùng luôn cùng bucket).

Cách dùng (trong container, thư mục dự án mount ở /home/src):
    python scripts/measure_dedup.py /landing [số_bucket]
"""
import glob
import os
import sys
import time

import duckdb

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'taxi_etl', 'custom'))
from ingest_parquet import TRIP_RE, lit, record_hash_sql, source_file_id, trips_select  # noqa: E402

KEY7 = ('VendorID', 'tpep_pickup_datetime', 'tpep_dropoff_datetime',
        'PULocationID', 'DOLocationID', 'fare_amount', 'total_amount')
LO, HI = "timestamp '2024-01-01'", "timestamp '2026-01-01'"   # TV03: giờ đón trong 2024–2025


def typed_source(con, path):
    """Câu SELECT ép kiểu giống hệt block ingest (cùng trips_select), kèm file_row_number."""
    src = f"read_parquet({lit(path)}, union_by_name = true, file_row_number = true)"
    cols = [r[0] for r in con.execute(f"describe select * from read_parquet({lit(path)}, union_by_name = true)").fetchall()]
    return f"select {trips_select(cols)}, file_row_number from {src}"


def measure_dedup(con, files, buckets):
    acc = {}

    def add(k, v):
        acc[k] = acc.get(k, 0) + (v or 0)

    key_cols = ', '.join(KEY7)
    for b in range(buckets):
        t0 = time.time()
        con.execute('drop table if exists bk')
        con.execute(f"""create table bk (fid integer, rn bigint, rec uhugeint, in_range boolean,
                        {', '.join(f'{c} varchar' for c in KEY7)})""")
        for path in files:
            fid = source_file_id(os.path.basename(path))
            con.execute(f"""
                insert into bk
                select {fid}, t.file_row_number, {record_hash_sql('t')},
                       t.tpep_pickup_datetime >= {LO} and t.tpep_pickup_datetime < {HI},
                       {', '.join(f'cast(t.{c} as varchar)' for c in KEY7)}
                from ({typed_source(con, path)}) t
                where hash({key_cols}) % {buckets} = {b}
            """)
        for scope, cond in (('all', 'true'), ('in_range', 'in_range')):
            n, = con.execute(f'select count(*) from bk where {cond}').fetchone()
            add(f'{scope}.rows', n)
            # TV01: nhóm cùng record_hash
            g, rows, removed, cross = con.execute(f"""
                select count(*), sum(n), sum(n - 1), count(*) filter (where nf > 1) from (
                    select count(*) n, count(distinct fid) nf from bk where {cond} group by rec having count(*) > 1)
            """).fetchone()
            add(f'{scope}.tv01_groups', g); add(f'{scope}.tv01_rows_in_groups', rows)
            add(f'{scope}.tv01_rows_removed', removed); add(f'{scope}.tv01_groups_cross_file', cross)
            # Khóa 7 cột TRƯỚC khi loại TV01 (để so với con số 16 / "5 là tập con" trong báo cáo)
            g, rows, removed = con.execute(f"""
                select count(*), sum(n), sum(n - 1) from (
                    select count(*) n from bk where {cond} group by {key_cols} having count(*) > 1)
            """).fetchone()
            add(f'{scope}.key7_before_tv01_groups', g); add(f'{scope}.key7_before_tv01_rows', rows)
            add(f'{scope}.key7_before_tv01_extra_rows', removed)
            # TV02: sau khi loại TV01
            g, rows = con.execute(f"""
                with kept as (
                    select * from bk where {cond}
                    qualify row_number() over (partition by rec order by fid, rn) = 1)
                select count(*), sum(n) from (
                    select count(*) n from kept group by {key_cols} having count(*) > 1)
            """).fetchone()
            add(f'{scope}.tv02_groups', g); add(f'{scope}.tv02_rows_flagged', rows)
        print(f'bucket {b + 1}/{buckets}: {time.time() - t0:.0f}s', flush=True)
    con.execute('drop table if exists bk')
    return acc


def measure_residual(con, files):
    """A1: amount_residual = total_amount - known_component_sum (DECIMAL(18,2), khoản trống tính 0)."""
    acc = {}
    comps = ['fare_amount', 'extra', 'mta_tax', 'tip_amount', 'tolls_amount', 'improvement_surcharge',
             'congestion_surcharge', 'Airport_fee', 'cbd_congestion_fee']
    for path in files:
        known = ' + '.join(f'coalesce(cast({c} as decimal(18,2)), 0)' for c in comps)
        miss = ' or '.join([f'{c} is null' for c in comps[:-1]]
                           + ["(cbd_congestion_fee is null and tpep_pickup_datetime >= timestamp '2025-01-05')"])
        row = con.execute(f"""
            with t as (
                select tpep_pickup_datetime >= {LO} and tpep_pickup_datetime < {HI} as in_range,
                       payment_type = 0 as flex,
                       total_amount is null as no_total,
                       ({miss}) as missing,
                       cast(total_amount as decimal(18,2)) - ({known}) as res
                from ({typed_source(con, path)}))
            select scope, count(*),
                   count(*) filter (where res <> 0),
                   count(*) filter (where abs(res) > 0.01),
                   count(*) filter (where res <> 0 and flex),
                   count(*) filter (where res <> 0 and not flex),
                   count(*) filter (where missing),
                   count(*) filter (where flex),
                   count(*) filter (where flex and missing),
                   count(*) filter (where not flex and missing),
                   count(*) filter (where not flex and not missing and res <> 0),
                   count(*) filter (where not flex and not missing and abs(res) > 0.01),
                   count(*) filter (where flex and not missing and res <> 0),
                   count(*) filter (where res <> 0 and missing),
                   count(*) filter (where res <> 0 and not missing),
                   count(*) filter (where no_total)
            from t, (values ('all'), ('in_range')) s(scope)
            where scope = 'all' or in_range
            group by scope
        """).fetchall()
        names = ['rows', 'res_ne0', 'abs_gt_001', 'res_ne0_flex', 'res_ne0_nonflex', 'missing_any', 'flex',
                 'flex_missing', 'nonflex_missing', 'nonflex_complete_res_ne0', 'nonflex_complete_gt001',
                 'flex_complete_res_ne0', 'res_ne0_missing', 'res_ne0_complete', 'total_null']
        for r in row:
            for n, v in zip(names, r[1:]):
                k = f'{r[0]}.{n}'
                acc[k] = acc.get(k, 0) + (v or 0)
    return acc


if __name__ == '__main__':
    raw = sys.argv[1]
    buckets = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    files = sorted(p for p in glob.glob(os.path.join(raw, 'yellow_tripdata_*.parquet'))
                   if TRIP_RE.match(os.path.basename(p)))
    print(f'{len(files)} file Parquet trong {raw}', flush=True)
    con = duckdb.connect()
    con.execute(f"set memory_limit = '{os.environ.get('DUCKDB_MEMORY_LIMIT', '3GB')}'")
    tmp = os.environ.get('DUCKDB_TEMP_DIR', '/home/src/tmp')
    os.makedirs(tmp, exist_ok=True)
    con.execute(f"set temp_directory = '{tmp}'")
    con.execute('set preserve_insertion_order = false')
    res = measure_residual(con, files)
    print('\n== A1: amount_residual ==')
    for k in sorted(res):
        print(f'{k:40s} {res[k]:>14,}')
    ded = measure_dedup(con, files, buckets)
    print('\n== TV01 / TV02 ==')
    for k in sorted(ded):
        print(f'{k:40s} {ded[k]:>14,}')
