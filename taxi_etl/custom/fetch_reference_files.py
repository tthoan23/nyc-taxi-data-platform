"""
Block Mage (Custom, Python): đưa 2 file tham chiếu của TLC vào data/raw, không phụ thuộc thư mục Downloads.

  taxi_zone_lookup.csv  (Taxi Zones Lookup, 265 dòng)
  taxi_zones.zip        (Taxi Zones Boundary, shapefile 263 hình)

- File đã có trong raw_dir thì chỉ kiểm tra và ghi manifest; chưa có thì tải từ TLC.
- Tải về file .part, kiểm tra cấu trúc (CSV: tiêu đề và 265 dòng; ZIP: không hỏng, đủ .shp/.shx/.dbf/.prj),
  rồi mới thay vào chỗ chính. File tải hỏng không bao giờ ghi đè file đang tốt.
- Ghi audit.reference_file: URL, SHA-256, kích thước, ETag, Last-Modified, đã tải hay có sẵn.
- Nếu không tải được (mất mạng): đặt tay hai file vào data/raw rồi chạy lại, xem README.

Biến của pipeline (đều tùy chọn):
  raw_dir         mặc định /home/src/data/raw
  force_download  true: tải lại dù file đã có
Biến môi trường TLC_REFERENCE_BASE_URL đổi nguồn tải (mặc định CloudFront của TLC; dùng cho test).
"""
import csv
import hashlib
import io
import os
import urllib.request
import zipfile
from datetime import datetime

import duckdb

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test

BASE_URL = os.environ.get('TLC_REFERENCE_BASE_URL', 'https://d37ci6vzurychx.cloudfront.net/misc')
DUCKDB_PATH = os.environ.get('DUCKDB_PATH', '/home/src/warehouse/taxi.duckdb')
SCHEMA_SQL = os.environ.get('SCHEMA_SQL', '/home/src/sql/00_schemas_audit.sql')
MAX_BYTES = 50 * 1024 * 1024
MAX_UNZIPPED = 200 * 1024 * 1024
LOOKUP_HEADER = ['LocationID', 'Borough', 'Zone', 'service_zone']
LOOKUP_ROWS = 265


def validate_lookup(path):
    with open(path, encoding='utf-8', newline='') as f:
        rows = list(csv.reader(f))
    if not rows or rows[0] != LOOKUP_HEADER:
        raise ValueError(f'{os.path.basename(path)}: tiêu đề phải là {LOOKUP_HEADER}')
    ids = [r[0] for r in rows[1:]]
    if len(ids) != LOOKUP_ROWS or sorted(int(i) for i in ids) != list(range(1, LOOKUP_ROWS + 1)):
        raise ValueError(f'{os.path.basename(path)}: cần đúng {LOOKUP_ROWS} dòng, LocationID 1-{LOOKUP_ROWS}')


def validate_zip(path):
    if not zipfile.is_zipfile(path):
        raise ValueError(f'{os.path.basename(path)}: không phải file ZIP')
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        if bad:
            raise ValueError(f'{os.path.basename(path)}: file con hỏng: {bad}')
        if sum(i.file_size for i in z.infolist()) > MAX_UNZIPPED:
            raise ValueError(f'{os.path.basename(path)}: giải nén vượt {MAX_UNZIPPED} byte')
        exts = {os.path.splitext(n)[1].lower() for n in z.namelist()}
    missing = {'.shp', '.shx', '.dbf', '.prj'} - exts
    if missing:
        raise ValueError(f'{os.path.basename(path)}: thiếu {sorted(missing)}')


REFERENCE_FILES = {'taxi_zone_lookup.csv': validate_lookup, 'taxi_zones.zip': validate_zip}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest):
    """Tải về dest + '.part' rồi trả về (đường dẫn .part, etag, last_modified)."""
    part = dest + '.part'
    with urllib.request.urlopen(url, timeout=60) as r, open(part, 'wb') as f:
        etag, modified = r.headers.get('ETag'), r.headers.get('Last-Modified')
        size = 0
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_BYTES:
                f.close(); os.remove(part)
                raise ValueError(f'{url}: vượt {MAX_BYTES} byte')
            f.write(chunk)
    return part, etag, modified


def record(con, name, url, path, action, etag, modified):
    now = datetime.now()
    sha = sha256_of(path)
    old = con.execute('select sha256 from audit.reference_file where source_name = ?', [name]).fetchone()
    con.execute("""
        insert into audit.reference_file values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        on conflict (source_name) do update set
            url = excluded.url, local_path = excluded.local_path, sha256 = excluded.sha256,
            size_bytes = excluded.size_bytes,
            http_etag = coalesce(excluded.http_etag, audit.reference_file.http_etag),
            http_last_modified = coalesce(excluded.http_last_modified, audit.reference_file.http_last_modified),
            action = excluded.action, checked_at = excluded.checked_at
    """, [name, url, path, sha, os.path.getsize(path), etag, modified, action, now, now])
    return sha, (old is not None and old[0] != sha)


@custom
def fetch_reference_files(*args, **kwargs):
    raw_dir = kwargs.get('raw_dir', '/home/src/data/raw')
    force = str(kwargs.get('force_download', 'false')).lower() == 'true'
    os.makedirs(raw_dir, exist_ok=True)
    results = []
    con = duckdb.connect(DUCKDB_PATH)
    try:
        with open(SCHEMA_SQL, encoding='utf-8') as f:
            con.execute(f.read())
        for name, validate in REFERENCE_FILES.items():
            path = os.path.join(raw_dir, name)
            url = f'{BASE_URL}/{name}'
            etag = modified = None
            if os.path.exists(path) and not force:
                validate(path)
                action = 'EXISTING'
            else:
                try:
                    part, etag, modified = download(url, path)
                except Exception as ex:
                    raise RuntimeError(
                        f'Không tải được {url}: {ex}. Đặt tay {name} vào {raw_dir} rồi chạy lại (xem README).') from ex
                try:
                    validate(part)
                except Exception:
                    os.remove(part)
                    raise
                os.replace(part, path)
                action = 'DOWNLOADED'
            sha, changed = record(con, name, url, path, action, etag, modified)
            print(f'{action:<10} {name}: sha256 {sha[:12]}…{" (NỘI DUNG ĐÃ ĐỔI so với lần ghi trước)" if changed else ""}')
            results.append({'file': name, 'action': action, 'sha256': sha, 'changed': changed})
    finally:
        con.close()
    return results


@test
def test_output(*outputs) -> None:
    # Mage giải list kết quả thành từng đối số khi chạy test (trong scheduler), nên gom lại bằng *outputs
    assert len(outputs) == len(REFERENCE_FILES) and all(o is not None for o in outputs), 'Thiếu file tham chiếu'
