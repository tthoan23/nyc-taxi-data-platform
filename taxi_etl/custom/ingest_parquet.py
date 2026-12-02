"""
Block Mage (Custom, Python): nạp tăng dần Parquet Yellow Taxi và Taxi Zone Lookup vào DuckDB.

- yellow_tripdata_YYYY-MM.parquet -> staging.yellow_trips (giữ tên cột gốc, kể cả Airport_fee).
- taxi_zone_lookup.csv            -> staging.taxi_zone_lookup (mọi cột dạng text).
- Mỗi dòng có thêm cột truy vết (mục 4.4 báo cáo): source_file, source_file_id (YYYYMM của file,
  0 cho CSV lookup), source_row_number (số dòng trong file, tính từ 0, lấy bằng file_row_number),
  record_hash (md5 của 20 cột nguồn có mã hóa độ dài, kiểu UHUGEINT), source_batch_id, ingested_at.
- Đọc bằng SQL của DuckDB, không qua pandas.

Nạp tăng dần theo audit.etl_metadata (mỗi nguồn một dòng):
    LSET = mốc dữ liệu đã nạp tới (yellow_trips: cuối tháng của file mới nhất đã nạp).
    CET  = thời điểm bắt đầu trích xuất của lần chạy này.
  Mỗi file được quyết định như sau:
    NEW          tháng của file >= LSET                       -> nạp
    BACKFILL     tháng < LSET nhưng chưa từng nạp             -> nạp
    CHANGED      đã nạp nhưng checksum SHA-256 khác lần trước  -> nạp lại
    UNCHANGED    còn lại                                      -> bỏ qua (SKIPPED)
    FULL_REFRESH full_refresh = true                          -> nạp lại tất cả
  Chạy lại không trùng: mỗi file xóa theo source_file rồi chèn lại, trong một transaction
  (cùng transaction cập nhật manifest, profile, step_log và LSET/CET nên mốc luôn khớp dữ liệu).
  Mỗi lần chạy tự tạo một batch (mã LOAD_yyyymmdd_hhmmss), không cần truyền tham số.

Làm sạch vừa đủ để nạp (không xoá dòng nào):
  - Cột lạ hoặc thiếu (trừ cbd_congestion_fee) hoặc file rỗng: dừng với lỗi rõ ràng.
  - Ghép tên cột không phân biệt hoa thường, ép kiểu bằng try_cast, cột vắng mặt nhận NULL.
  - Ghi khảo sát từng file vào audit.data_profile. Việc loại hay sửa dòng bẩn thuộc Task 3 (dbt).

Biến của pipeline (đều tùy chọn):
  raw_dir       thư mục chứa file nguồn, mặc định /home/src/data/raw
  full_refresh  true: đặt lại LSET và nạp lại toàn bộ. Mặc định false
"""
import glob
import hashlib
import os
import re
from datetime import datetime

import duckdb

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom

DUCKDB_PATH = os.environ.get('DUCKDB_PATH', '/home/src/warehouse/taxi.duckdb')
SCHEMA_SQL = '/home/src/sql/00_schemas_audit.sql'
MEMORY_LIMIT = os.environ.get('DUCKDB_MEMORY_LIMIT', '3GB')
TEMP_DIR = os.environ.get('DUCKDB_TEMP_DIR', '/home/src/tmp')
THREADS = os.environ.get('DUCKDB_THREADS', '3')
LOOKUP_FILE = 'taxi_zone_lookup.csv'
TRIP_RE = re.compile(r'^yellow_tripdata_(\d{4}-\d{2})\.parquet$')
NULL_SENTINEL = '__NULL__'   # khác chuỗi rỗng, để chuỗi 'N/A' không bị hiểu thành NULL
EPOCH = datetime(1990, 1, 1)

# 19 cột của 2024 + cbd_congestion_fee của 2025. File 2024 không có cột cuối nên nhận NULL.
TRIP_COLS = [
    ('VendorID', 'integer'), ('tpep_pickup_datetime', 'timestamp'),
    ('tpep_dropoff_datetime', 'timestamp'), ('passenger_count', 'bigint'),
    ('trip_distance', 'double'), ('RatecodeID', 'bigint'), ('store_and_fwd_flag', 'varchar'),
    ('PULocationID', 'integer'), ('DOLocationID', 'integer'), ('payment_type', 'bigint'),
    ('fare_amount', 'double'), ('extra', 'double'), ('mta_tax', 'double'),
    ('tip_amount', 'double'), ('tolls_amount', 'double'), ('improvement_surcharge', 'double'),
    ('total_amount', 'double'), ('congestion_surcharge', 'double'),
    ('Airport_fee', 'double'), ('cbd_congestion_fee', 'double'),
]
OPTIONAL_COLS = {'cbd_congestion_fee'}

TRIPS_DDL = ('create table if not exists staging.yellow_trips (\n'
             + ',\n'.join(f'    {n} {t}' for n, t in TRIP_COLS)
             + ',\n    source_file varchar,\n    source_file_id integer,\n    source_row_number bigint,\n    record_hash uhugeint,\n    source_batch_id varchar,\n    ingested_at timestamp\n)')
ADD_TRACE_COLS = [   # bảng tạo từ bản cũ chưa có các cột truy vết này
    f'alter table staging.{t} add column if not exists {c}'
    for t in ('yellow_trips', 'taxi_zone_lookup')
    for c in ('source_file_id integer', 'source_row_number bigint', 'record_hash uhugeint')
]
LOOKUP_DDL = """
create table if not exists staging.taxi_zone_lookup (
    LocationID      varchar,
    Borough         varchar,
    Zone            varchar,
    service_zone    varchar,
    source_file     varchar,
    source_file_id  integer,
    source_row_number bigint,
    record_hash     uhugeint,
    source_batch_id varchar,
    ingested_at     timestamp
)"""


def record_hash_sql(alias):
    """md5 của 20 cột nguồn đã ép kiểu, theo thứ tự TRIP_COLS.

    Mỗi cột được mã hóa là '<độ dài>:<giá trị>', NULL là '-', các cột nối bằng '|'. Có tiền tố độ dài nên
    không thể nhầm NULL với chuỗi bất kỳ (kể cả '-', '~', rỗng), và (NULL, 'a') khác ('a', NULL).
    Số thực và timestamp ép sang chuỗi bằng định dạng cố định của DuckDB (số thực: dạng ngắn nhất đọc lại
    đúng giá trị; timestamp: YYYY-MM-DD HH:MM:SS[.ffffff]), nên cùng giá trị luôn ra cùng chuỗi."""
    parts = ', '.join(
        f"coalesce(length(cast({alias}.{n} as varchar))::varchar || ':' || cast({alias}.{n} as varchar), '-')"
        for n, _ in TRIP_COLS)
    return f"md5_number(concat_ws('|', {parts}))"


def source_file_id(fname):
    """yellow_tripdata_2024-01.parquet -> 202401; file lookup -> 0."""
    m = TRIP_RE.match(fname)
    return int(m.group(1).replace('-', '')) if m else 0


def lit(path):
    return "'" + path.replace("'", "''") + "'"


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def month_bounds(ym):
    """'2024-01' -> (2024-01-01, 2024-02-01)."""
    y, m = int(ym[:4]), int(ym[5:7])
    return datetime(y, m, 1), datetime(y + (m == 12), m % 12 + 1, 1)


def kind_of(fname):
    return 'trips' if TRIP_RE.match(fname) else 'lookup'


def label(fname):
    return ('yellow_trips/' if kind_of(fname) == 'trips' else 'taxi_zone_lookup/') + fname


def last_checksum(con, fname):
    r = con.execute("""
        select m.source_checksum from audit.source_manifest m
        join audit.etl_batch b using (batch_id)
        where m.source_file = ? order by b.batch_seq desc limit 1
    """, [fname]).fetchone()
    return r[0] if r else None


def decide(con, fname, checksum, lset, full_refresh):
    """Trả về lý do nạp (NEW, BACKFILL, CHANGED, FULL_REFRESH) hoặc UNCHANGED."""
    if full_refresh:
        return 'FULL_REFRESH'
    last = last_checksum(con, fname)
    if kind_of(fname) == 'trips' and month_bounds(TRIP_RE.match(fname).group(1))[0] >= lset:
        return 'NEW'
    if last is None:
        return 'BACKFILL' if kind_of(fname) == 'trips' else 'NEW'
    return 'CHANGED' if last != checksum else 'UNCHANGED'


def check_structure(fname, cols, file_rows):
    if file_rows == 0:
        raise ValueError(f'{fname}: file rỗng')
    known = {n.lower() for n, _ in TRIP_COLS}
    got = {c.lower() for c in cols}
    unknown = sorted(got - known)
    missing = sorted(known - got - {c.lower() for c in OPTIONAL_COLS})
    if unknown or missing:
        raise ValueError(f'{fname}: cột lạ {unknown}, thiếu cột {missing}')


def trips_select(cols):
    have = {c.lower(): c for c in cols}
    parts = []
    for name, typ in TRIP_COLS:
        s = have.get(name.lower())
        parts.append(f'try_cast("{s}" as {typ}) as {name}' if s else f'cast(null as {typ}) as {name}')
    return ', '.join(parts)


def profile_trips(con, src, start, end):
    return con.execute(f"""
        select count(*), min(tpep_pickup_datetime), max(tpep_pickup_datetime),
               count(*) filter (where tpep_pickup_datetime is null),
               count(*) filter (where tpep_dropoff_datetime is null),
               count(*) filter (where tpep_pickup_datetime < ? or tpep_pickup_datetime >= ?),
               count(*) filter (where tpep_dropoff_datetime < tpep_pickup_datetime),
               count(*) filter (where PULocationID is null or DOLocationID is null),
               count(*) filter (where passenger_count is null),
               count(*) filter (where trip_distance <= 0),
               count(*) filter (where fare_amount < 0),
               count(*) filter (where total_amount < 0)
        from {src}
    """, [start, end]).fetchone()


def load_file(con, path, checksum, batch_id, run_id, cet):
    """Nạp một file trong một transaction. Trả về số dòng đã nạp."""
    fname = os.path.basename(path)
    trips = kind_of(fname) == 'trips'
    if trips:
        table = 'yellow_trips'
        src = f"read_parquet({lit(path)}, union_by_name = true)"
        start, end = month_bounds(TRIP_RE.match(fname).group(1))
    else:
        table = 'taxi_zone_lookup'
        src = (f"read_csv({lit(path)}, header = true, all_varchar = true, "
               f"nullstr = '{NULL_SENTINEL}')")
    cols = [r[0] for r in con.execute(f'describe select * from {src}').fetchall()]
    file_rows = con.execute(f'select count(*) from {src}').fetchone()[0]
    if trips:
        check_structure(fname, cols, file_rows)
        select_list = trips_select(cols)
        prof = profile_trips(con, src, start, end)
    else:
        select_list = '*'

    con.begin()
    try:
        # Nạp lại file (checksum mới, backfill, full refresh): xóa toàn bộ dòng của file rồi chèn lại,
        # cùng một transaction. File trips xóa theo source_file_id (YYYYMM), lookup xóa theo tên file.
        if trips:
            con.execute('delete from staging.yellow_trips where source_file_id = ?', [source_file_id(fname)])
        else:
            con.execute('delete from staging.taxi_zone_lookup where source_file = ?', [fname])
        if trips:
            # file_row_number chỉ dùng khi chèn; không đưa vào src để check_structure không coi là cột lạ
            insert_src = f"read_parquet({lit(path)}, union_by_name = true, file_row_number = true)"
            rows_loaded = con.execute(f"""
                insert into staging.yellow_trips by name
                select t.* exclude (file_row_number), {record_hash_sql('t')} as record_hash,
                       ? as source_file, ? as source_file_id, t.file_row_number as source_row_number,
                       ? as source_batch_id, now()::timestamp as ingested_at
                from (select {select_list}, file_row_number from {insert_src}) t
            """, [fname, source_file_id(fname), batch_id]).fetchone()[0]
        else:
            rows_loaded = con.execute(f"""
                insert into staging.taxi_zone_lookup by name
                select t.*, null::uhugeint as record_hash, ? as source_file, 0 as source_file_id,
                       null::bigint as source_row_number, ? as source_batch_id,
                       now()::timestamp as ingested_at
                from {src} t
            """, [fname, batch_id]).fetchone()[0]
        if rows_loaded != file_rows:
            raise RuntimeError(f'{fname}: đọc {file_rows} dòng nhưng nạp {rows_loaded}')
        if trips:
            con.execute("""
                insert into audit.data_profile
                    (batch_id, source_file, period_start, n_rows, min_pickup, max_pickup,
                     n_null_pickup, n_null_dropoff, n_pickup_out_of_month, n_dropoff_before_pickup,
                     n_null_location, n_null_passenger, n_nonpositive_distance,
                     n_negative_fare, n_negative_total)
                values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [batch_id, fname, start, *prof])
        con.execute("""
            insert into audit.source_manifest values (?, ?, ?, ?, ?)
            on conflict (batch_id, source_file) do update
            set source_checksum = excluded.source_checksum,
                row_count = excluded.row_count, column_list = excluded.column_list
        """, [batch_id, fname, checksum, file_rows, ','.join(cols)])
        con.execute("""
            insert into audit.etl_step_log
                (run_id, step, table_name, rows_read, rows_loaded, rows_rejected, status)
            values (?, 'ingest', ?, ?, ?, 0, 'SUCCESS')
        """, [run_id, label(fname), file_rows, rows_loaded])
        # LSET/CET cập nhật trong cùng transaction với dữ liệu
        if trips:
            con.execute("""
                update audit.etl_metadata
                set lset = greatest(lset, ?), cet = ?, last_batch_id = ?
                where source_name = 'yellow_trips'
            """, [end, cet, batch_id])
        else:
            con.execute("""
                update audit.etl_metadata set lset = ?, cet = ?, last_batch_id = ?
                where source_name = 'taxi_zone_lookup'
            """, [cet, cet, batch_id])
        con.commit()
    except Exception:
        con.rollback()
        raise
    return rows_loaded


@custom
def ingest_parquet(*args, **kwargs):
    raw_dir = kwargs.get('raw_dir', '/home/src/data/raw')
    full_refresh = str(kwargs.get('full_refresh', 'false')).lower() == 'true'
    cet = datetime.now()   # CET: thời điểm bắt đầu trích xuất của lần chạy này
    batch_id = f'LOAD_{cet:%Y%m%d_%H%M%S}'
    batch_type = 'FULL' if full_refresh else 'INCREMENTAL'

    trips = {}
    for p in glob.glob(os.path.join(raw_dir, 'yellow_tripdata_*.parquet')):
        m = TRIP_RE.match(os.path.basename(p))
        if m:
            trips[m.group(1)] = p
    if not trips:
        raise FileNotFoundError(f'Không có file yellow_tripdata_*.parquet trong {raw_dir}')
    lookup_path = os.path.join(raw_dir, LOOKUP_FILE)
    if not os.path.exists(lookup_path):
        raise FileNotFoundError(f'Không tìm thấy {lookup_path}')
    jobs = [lookup_path] + [trips[k] for k in sorted(trips)]

    con = duckdb.connect(DUCKDB_PATH)
    try:
        con.execute(f"set memory_limit = '{MEMORY_LIMIT}'")
        con.execute(f'set threads = {int(THREADS)}')
        os.makedirs(TEMP_DIR, exist_ok=True)
        con.execute(f"set temp_directory = '{TEMP_DIR}'")
        con.execute('set preserve_insertion_order = false')

        # 1) Tạo schema, bảng audit, bảng staging nếu chưa có
        with open(SCHEMA_SQL, encoding='utf-8') as f:
            con.execute(f.read())
        con.execute(TRIPS_DDL)
        con.execute(LOOKUP_DDL)
        for ddl in ADD_TRACE_COLS:
            con.execute(ddl)
        if full_refresh:
            con.execute("update audit.etl_metadata set lset = ? where source_name = 'yellow_trips'", [EPOCH])
        lset = con.execute("select lset from audit.etl_metadata where source_name = 'yellow_trips'").fetchone()[0]

        # 2) Mở batch và tạo một lần chạy mới
        con.execute("""
            insert into audit.etl_batch (batch_id, batch_type, status, started_at)
            values (?, ?, 'RUNNING', now())
        """, [batch_id, batch_type])
        run_id = con.execute("""
            insert into audit.etl_run (batch_id, attempt, status, started_at)
            values (?, 1, 'RUNNING', now()) returning run_id
        """, [batch_id]).fetchone()[0]

        results, current = [], None
        try:
            for path in jobs:
                fname = current = os.path.basename(path)
                checksum = sha256(path)
                reason = decide(con, fname, checksum, lset, full_refresh)
                if reason == 'UNCHANGED':
                    con.execute("""
                        insert into audit.etl_step_log
                            (run_id, step, table_name, rows_read, rows_loaded, rows_rejected, status)
                        values (?, 'ingest', ?, 0, 0, 0, 'SKIPPED')
                    """, [run_id, label(fname)])
                    print(f'SKIPPED      {fname}: không có gì mới')
                    results.append({'file': fname, 'reason': reason, 'rows_loaded': 0})
                    continue
                rows = load_file(con, path, checksum, batch_id, run_id, cet)
                print(f'{reason:<12} {fname}: {rows:,} dòng')
                results.append({'file': fname, 'reason': reason, 'rows_loaded': rows})
            # Nạp xong: INGESTED. SUCCESS chỉ ghi sau khi dbt build và test xong (Task 3).
            con.execute("update audit.etl_run set status = 'INGESTED' where run_id = ?", [run_id])
            con.execute("update audit.etl_batch set status = 'INGESTED' where batch_id = ?", [batch_id])
        except Exception as ex:
            msg = str(ex)[:2000]
            con.execute("""
                insert into audit.etl_step_log (run_id, step, table_name, status, error_message)
                values (?, 'ingest', ?, 'FAILED', ?)
            """, [run_id, current, msg])
            con.execute("""update audit.etl_run set status = 'FAILED', ended_at = now(), error_message = ?
                           where run_id = ?""", [msg, run_id])
            con.execute("update audit.etl_batch set status = 'FAILED', ended_at = now() where batch_id = ?",
                        [batch_id])
            raise
    finally:
        con.close()   # đóng kết nối để chương trình khác (dbt, DBeaver) mở được file

    return results