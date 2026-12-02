"""
Chạy sql/powerbi_so_doi_chieu.sql (chỉ đọc) trên các file parquet Power BI đọc và ghi kết quả vào docs/powerbi/so-doi-chieu.md.
Mỗi khối SQL bắt đầu bằng "-- ## tiêu đề"; dòng "-- > ..." là lời giải thích.

Cách dùng (trong container):  python scripts/run_powerbi_reference.py [thư mục parquet] [sql] [md]
"""
import glob
import os
import re
import sys
from datetime import datetime
from decimal import Decimal

import duckdb

PARQUET_DIR = sys.argv[1] if len(sys.argv) > 1 else '/home/src/data/export_parquet'
SQL_PATH = sys.argv[2] if len(sys.argv) > 2 else 'sql/powerbi_so_doi_chieu.sql'
OUT_PATH = sys.argv[3] if len(sys.argv) > 3 else 'docs/powerbi/so-doi-chieu.md'
MAX_ROWS = 30


PLAIN_COLS = {'Năm', 'year', 'quarter', 'month', 'day', 'Hạng', 'Số ngày T5', 'Số ngày T6'}   # không dùng dấu phẩy hàng nghìn


def fmt(v, col=''):
    if v is None or (isinstance(v, float) and v != v):
        return 'NULL'
    if col in PLAIN_COLS:
        return str(v)
    if isinstance(v, (Decimal, float)):
        return f'{v:,.4f}'.rstrip('0').rstrip('.') if abs(v) < 1000 else f'{v:,.2f}'
    if isinstance(v, int) and not isinstance(v, bool):
        return f'{v:,}'
    return str(v)


def blocks(text):
    cur = None
    for line in text.splitlines():
        m = re.match(r'^-- ## (.+)$', line)
        if m:
            if cur:
                yield cur
            cur = {'title': m.group(1).strip(), 'notes': [], 'sql': []}
        elif cur is not None:
            n = re.match(r'^-- > ?(.*)$', line)
            if n:
                cur['notes'].append(n.group(1))
            else:
                cur['sql'].append(line)
    if cur:
        yield cur


con = duckdb.connect(':memory:')
con.execute("set memory_limit = '1GB'")
for path in sorted(glob.glob(os.path.join(PARQUET_DIR, '*.parquet'))):
    name = os.path.basename(path)[:-len('.parquet')]
    con.execute(f"create view {name} as select * from read_parquet('{path}')")

items = list(blocks(open(SQL_PATH, encoding='utf-8').read()))
out = ['# Số đối chiếu Power BI', '',
       f'Tính bằng SQL trên DuckDB (ngày {datetime.now():%d/%m/%Y}), đọc trực tiếp các file parquet trong `data/export_parquet` — '
       'đúng dữ liệu Power BI nạp từ `C:\\nyc-taxi\\export\\`. Câu lệnh nằm ở `sql/powerbi_so_doi_chieu.sql`, sinh lại bằng '
       '`python scripts/run_powerbi_reference.py`. Tên cột kết quả trùng tên measure DAX. Số phần trăm ở đây là **điểm phần trăm** '
       '(12,34 nghĩa là 12,34%); Power BI hiển thị theo định dạng của measure.', '',
       '**Cách đối chiếu:** dựng visual theo `trang-dashboard.md`, đặt slicer như ghi ở lời giải thích từng khối, so từng số. '
       'Tiền chính xác đến cent (Fixed decimal); tỷ lệ so tới 4 chữ số thập phân. Lệch ở số đếm là lỗi mô hình (quan hệ, kiểu dữ liệu hoặc nạp thiếu), '
       'không phải sai số làm tròn.', '']
for b in items:
    sql = '\n'.join(b['sql']).strip().rstrip(';')
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    out += [f'## {b["title"]}', '']
    if b['notes']:
        out += [' '.join(b['notes']), '']
    out += ['<details><summary>SQL</summary>', '', '```sql', sql + ';', '```', '', '</details>', '']
    out.append('| ' + ' | '.join(cols) + ' |')
    out.append('|' + '|'.join('---' for _ in cols) + '|')
    for r in rows[:MAX_ROWS]:
        out.append('| ' + ' | '.join(fmt(v, c) for v, c in zip(r, cols)) + ' |')
    out += ['', f'{len(rows):,} dòng kết quả' + (f', hiển thị {MAX_ROWS} dòng đầu.' if len(rows) > MAX_ROWS else '.'), '']
with open(OUT_PATH, 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(out).rstrip('\n') + '\n')
print(f'Đã ghi {len(items)} khối vào {OUT_PATH}')
