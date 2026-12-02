"""
Chạy các phép OLAP trong sql/olap_demo.sql (chỉ đọc) và ghi câu lệnh cùng kết quả vào docs/olap-demo-ket-qua.md.
Mỗi khối trong file SQL bắt đầu bằng "-- ## tên"; dòng "-- > ..." là lời giải thích. Mỗi câu hiển thị tối đa 10 dòng.

Cách dùng (trong container):
    python scripts/run_olap_demo.py [sql/olap_demo.sql] [docs/olap-demo-ket-qua.md]
"""
import os
import re
import sys
from datetime import datetime
from decimal import Decimal

import duckdb

DUCKDB_PATH = os.environ.get('DUCKDB_PATH', '/home/src/warehouse/taxi.duckdb')
sql_path = sys.argv[1] if len(sys.argv) > 1 else 'sql/olap_demo.sql'
out_path = sys.argv[2] if len(sys.argv) > 2 else 'docs/olap-demo-ket-qua.md'
MAX_ROWS = 10


PLAIN_COLS = {'year', 'quarter', 'month', 'day'}   # không dùng dấu phẩy ngăn cách hàng nghìn


def fmt(v, col=''):
    if v is None:
        return 'NULL'
    if isinstance(v, Decimal):
        return f'{v:,.2f}'
    if isinstance(v, float):
        return f'{v:,.2f}'
    if isinstance(v, int) and not isinstance(v, bool) and col not in PLAIN_COLS:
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


with open(sql_path, encoding='utf-8') as f:
    items = [b for b in blocks(f.read())]

con = duckdb.connect(DUCKDB_PATH, read_only=True)
con.execute("set memory_limit = '2GB'")
out = [
    '# Kết quả các phép OLAP trên cube (Topic 3)',
    '',
    f'Chạy ngày {datetime.now():%d/%m/%Y} trên `{os.path.basename(DUCKDB_PATH)}` (24 tháng, 89.892.258 chuyến). '
    'Câu lệnh nằm ở `sql/olap_demo.sql`; kết quả sinh bằng `python scripts/run_olap_demo.py`. '
    f'Mỗi câu hiển thị tối đa {MAX_ROWS} dòng. Doanh thu là `revenue_amount` (tập Revenue Eligible, USD); '
    'nhãn `ALL` là chiều đã được gộp.',
    '',
    'Hai cube dùng cho các phép này:',
    '',
    '| Cube | Cách tạo | Dòng |',
    '|---|---|---:|',
]
for t, how in (('cube_revenue', 'ROLLUP(year, quarter, month, day) × CUBE(borough, vendor_name)'),
               ('cube_zone', 'ROLLUP(location_group, borough, zone_name) × ROLLUP(year, quarter, month)')):
    n = con.execute(f'select count(*) from olap.{t}').fetchone()[0]
    out.append(f'| `olap.{t}` | `{how}` | {n:,} |')
out.append('')

for b in items:
    sql = '\n'.join(b['sql']).strip().rstrip(';')
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    out += [f'## {b["title"]}', '']
    if b['notes']:
        out += [' '.join(b['notes']), '']
    out += ['```sql', sql + ';', '```', '']
    out.append('| ' + ' | '.join(cols) + ' |')
    out.append('|' + '|'.join('---' for _ in cols) + '|')
    for r in rows[:MAX_ROWS]:
        out.append('| ' + ' | '.join(fmt(v, c) for v, c in zip(r, cols)) + ' |')
    out.append('')
    out.append(f'{len(rows):,} dòng kết quả' + (f', hiển thị {MAX_ROWS} dòng đầu.' if len(rows) > MAX_ROWS else '.'))
    out.append('')
con.close()
with open(out_path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(out) + '\n')
print(f'Đã ghi {len(items)} câu vào {out_path}')
