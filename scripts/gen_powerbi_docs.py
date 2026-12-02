"""
Sinh bộ tài liệu dựng dashboard Power BI vào docs/powerbi/ từ schema THẬT của data/export_parquet/*.parquet.

Sinh: tu-dien-du-lieu.md, power-query.md, quan-he.md, measures.tmdl, measures.md.
Kiểm tra: mọi bảng[cột] và [measure] trong measure, quan hệ và trong docs/powerbi/trang-dashboard.md (viết tay) phải tồn tại;
có tham chiếu sai thì in lỗi và thoát mã 1 (không ghi file).

Cách dùng (trong container):  python scripts/gen_powerbi_docs.py [thư mục parquet] [thư mục docs/powerbi]
"""
import glob
import json
import os
import re
import sys

import duckdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import powerbi_model as M  # noqa: E402

PARQUET_DIR = sys.argv[1] if len(sys.argv) > 1 else '/home/src/data/export_parquet'
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else '/home/src/docs/powerbi'
SUFFIX = ' (trả)'

PBI_TYPE = {'INTEGER': 'Whole number', 'BIGINT': 'Whole number', 'DECIMAL': 'Fixed decimal number', 'DOUBLE': 'Decimal number',
            'VARCHAR': 'Text', 'DATE': 'Date', 'TIME': 'Time', 'TIMESTAMP': 'Date/time', 'BOOLEAN': 'True/False'}
M_TYPE = {'INTEGER': 'Int64.Type', 'BIGINT': 'Int64.Type', 'DECIMAL': 'Currency.Type', 'DOUBLE': 'type number',
          'VARCHAR': 'type text', 'DATE': 'type date', 'TIME': 'type time', 'TIMESTAMP': 'type datetime', 'BOOLEAN': 'type logical'}


def base_type(t):
    return 'DECIMAL' if t.startswith('DECIMAL') else t


# ------------------------------------------------------------------------------------------------ schema thật
con = duckdb.connect(':memory:')
SCHEMA, ROWS = {}, {}
for path in sorted(glob.glob(os.path.join(PARQUET_DIR, '*.parquet'))):
    name = os.path.basename(path)[:-len('.parquet')]
    SCHEMA[name] = [(r[0], r[1]) for r in con.execute(f"describe select * from read_parquet('{path}')").fetchall()]
    ROWS[name] = con.execute(f"select count(*) from read_parquet('{path}')").fetchone()[0]
assert len(SCHEMA) == 16, f'Cần 16 file parquet, có {len(SCHEMA)}'

topo = json.load(open(os.path.join(PARQUET_DIR, 'taxi_zones.topojson'), encoding='utf-8'))

# Schema của mô hình sau Power Query: dim_location thêm cột, dim_location_dropoff là bản Reference có hậu tố
MODEL = {t: list(c) for t, c in SCHEMA.items() if t != 'dim_location_geometry'}
MODEL['dim_location'] = [c for c in MODEL['dim_location'] if c[0] != 'dw_updated_at'] + [
    ('centroid_lat', 'DOUBLE'), ('centroid_lon', 'DOUBLE'), ('location_key_text', 'VARCHAR'), ('zone_label', 'VARCHAR')]
MODEL['dim_location_dropoff'] = [(c + SUFFIX, t) for c, t in MODEL['dim_location']]
for tname, spec in M.CALC_TABLES.items():
    MODEL[tname] = [(c, t) for c, t in spec['columns']]
MODEL['_Measures'] = [('_', 'INTEGER')]
for _t, _c, _dax, _d in M.CALC_COLUMNS:
    MODEL[_t].append((_c, 'VARCHAR'))
MEASURE_NAMES = {m[0] for m in M.MEASURES}

# ------------------------------------------------------------------------------------------------ kiểm tra tham chiếu
errors = []
COL_REF = re.compile(r"(?:(?<=[\s(,=+\-*/<>!&|])|^)('[^']+'|[A-Za-z_][A-Za-z_0-9]*)\[([^\]]+)\]")


def check_text(text, where):
    """Mọi bảng[cột] phải có trong MODEL, mọi [tên] đứng riêng phải là measure."""
    found_cols = set()
    for m in COL_REF.finditer(text):
        table, col = m.group(1).strip("'"), m.group(2)
        found_cols.add((m.start(), m.end()))
        if table not in MODEL:
            errors.append(f'{where}: bảng không tồn tại: {table}[{col}]')
        elif col not in [c for c, _ in MODEL[table]] and col not in MEASURE_NAMES:
            errors.append(f'{where}: cột không tồn tại: {table}[{col}]')
    for m in re.finditer(r"\[([^\[\]]+)\]", text):
        if any(s <= m.start() < e for s, e in found_cols):
            continue
        if m.group(1) not in MEASURE_NAMES:
            errors.append(f'{where}: measure không tồn tại: [{m.group(1)}]')


for name, folder, reads, fmt, dax, desc in M.MEASURES:
    check_text(dax, f'measure "{name}"')
    if reads not in MODEL:
        errors.append(f'measure "{name}": bảng nguồn không tồn tại: {reads}')
for _t, _c, _dax, _d in M.CALC_COLUMNS:
    check_text(_dax, f'cột tính {_t}[{_c}]')
for many, mc, one, oc, _ in M.RELATIONSHIPS:
    if mc not in [c for c, _ in MODEL[many]]:
        errors.append(f'quan hệ: {many}[{mc}] không tồn tại')
    if oc not in [c for c, _ in MODEL[one]]:
        errors.append(f'quan hệ: {one}[{oc}] không tồn tại')
for t, c, s in M.SORT_BY:
    for col in (c, s):
        if col not in [x for x, _ in MODEL[t]]:
            errors.append(f'sort by: {t}[{col}] không tồn tại')
for t, cols in M.HIDDEN_COLUMNS.items():
    for col in cols:
        if col not in [x for x, _ in MODEL[t]]:
            errors.append(f'cột ẩn: {t}[{col}] không tồn tại')
page_file = os.path.join(OUT_DIR, 'trang-dashboard.md')
if os.path.exists(page_file):
    page_text = open(page_file, encoding='utf-8').read()
    # chỉ kiểm tra phần trong dấu `...` (tên trường đặt trong backtick)
    for span in re.findall(r"`([^`]+)`", page_text):
        if '[' in span:
            check_text(span, 'trang-dashboard.md')
if errors:
    print('\n'.join(sorted(set(errors))))
    sys.exit(1)

os.makedirs(OUT_DIR, exist_ok=True)


def write(name, text):
    with open(os.path.join(OUT_DIR, name), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text.rstrip('\n') + '\n')
    print(f'Đã ghi {name}')


# ------------------------------------------------------------------------------------------------ tu-dien-du-lieu.md
def table_kind(t):
    return 'agg' if t.startswith('agg_') else 'cube' if t.startswith('cube_') else 'dim'


CUBE_DIMS = {'date_level', 'geo_level', 'year', 'quarter', 'month', 'day', 'borough', 'vendor_name', 'location_group', 'zone_name'}
SORT_HELPERS = {s for _, _, s in M.SORT_BY}
FK = {(m, c): (o, oc) for m, c, o, oc, _ in M.RELATIONSHIPS}


def role_of(t, col):
    k = table_kind(t)
    if k == 'dim':
        if t == 'dim_location_geometry':
            return 'Khóa (PK, nối dim_location)' if col == 'location_key' else 'Thuộc tính'
        if col == t[len('dim_'):] + '_key':
            return 'Khóa (PK)'
        if col in SORT_HELPERS or col.endswith('_order') or col in ('day_of_week_number', 'month_number'):
            return 'Thuộc tính (cột sắp xếp)'
        return 'Thuộc tính'
    if k == 'agg':
        if (t, col) in FK:
            return f'Khóa ngoại → {FK[(t, col)][0]}.{FK[(t, col)][1]}'
        return 'Measure (tổng tử số hoặc mẫu số)'
    if col in CUBE_DIMS:
        return 'Thuộc tính (chiều của cube)'
    if col == 'grouping_id':
        return 'Kỹ thuật (mặt nạ GROUPING)'
    return 'Measure (tổng tử số hoặc mẫu số)'


def hidden_of(t, col):
    k = table_kind(t)
    if k == 'agg':
        return 'Ẩn (cả bảng)'
    if k == 'cube':
        return '' if (col in CUBE_DIMS or col == 'grouping_id') else 'Ẩn'
    return 'Ẩn' if col in M.HIDDEN_COLUMNS.get(t, []) else ('Không nạp' if col == 'dw_updated_at' else '')


def desc_of(t, col):
    return M.TABLE_COLUMN_DESC.get((t, col)) or M.COLUMN_DESC.get(col, '')


FILE_NOTE = {
    'dim_date': 'Dimension ngày, 733 dòng: khóa 0 (Missing) + 732 ngày từ 2024-01-01 đến 2026-01-01. **Đánh dấu Mark as date table** bằng `full_date`.',
    'dim_time': 'Dimension giờ phút, 1.441 dòng: khóa 0 (Missing) + 1.440 phút trong ngày.',
    'dim_location': 'Dimension zone, 266 dòng (khóa 0 và LocationID 1–265). Khóa zone bằng LocationID. Power Query ghép tâm zone và thêm hai cột.',
    'dim_location_geometry': 'Bảng hình học, 263 zone có hình (không có 0, 264, 265). Parquet chỉ có 4 cột, **không có WKT**; bản đồ dùng `taxi_zones.topojson`. Chỉ dùng làm truy vấn trung gian (Enable load tắt), tâm zone được ghép vào `dim_location`.',
    'dim_vendor': 'Dimension Vendor, 5 dòng.',
    'dim_rate_code': 'Dimension Rate Code, 8 dòng.',
    'dim_payment_type': 'Dimension hình thức thanh toán, 8 dòng.',
    'dim_trip_profile': 'Dimension hồ sơ chuyến (junk dimension), 73 dòng = 4 nhóm khách × 6 nhóm quãng đường × 3 cờ store_and_forward + khóa 0.',
}
AGG_NOTE = {
    M.P: 'Theo thời điểm **đón**. Phục vụ BQ01–03, 07–11, 13. Có đủ bộ measure và 10 thành phần tiền của doanh thu.',
    M.H: 'Theo thời điểm **đón**, cấp giờ. Phục vụ BQ02 (theo giờ), BQ04, BQ13. `time_key` là khóa của phút đầu giờ.',
    M.D: 'Theo thời điểm **trả**, cấp giờ. Phục vụ BQ04 (lượt trả), BQ12. Ngày trả ngoài 2024–2025 có `date_key` = 0 (3 dòng) và ngày 2026-01-01 có 771 dòng.',
    M.O: 'Theo tháng **đón**. Phục vụ BQ06 (Top N tuyến). `date_key` là ngày 1 của tháng: chỉ dùng từ cấp tháng trở lên.',
    M.F: 'Theo tháng **đón**. Phục vụ BQ05, BQ08. `date_key` là ngày 1 của tháng: chỉ dùng từ cấp tháng trở lên.',
    M.Q: 'Theo tháng **đón**. Phục vụ BQ14. `date_key` là ngày 1 của tháng: chỉ dùng từ cấp tháng trở lên.',
    'cube_revenue': 'Cube minh họa OLAP: có dòng tổng nhãn `ALL` nên **không nối** vào mô hình; chỉ dùng cho trang OLAP. Theo thời điểm **đón**, borough là borough đón.',
    'cube_zone': 'Cube minh họa OLAP: có dòng tổng nhãn `ALL`, **không nối**. Theo thời điểm **đón**, zone là zone đón.',
}

out = ['# Từ điển dữ liệu Power BI', '',
       'Sinh tự động từ schema thật của `data/export_parquet/*.parquet` bằng `scripts/gen_powerbi_docs.py` (ngày chạy trong lịch sử git). '
       'Thư mục nguồn trên Windows: `C:\\nyc-taxi\\export\\`. Mọi tên cột dưới đây là tên trong parquet; cột nào do Power Query thêm thì ghi rõ.', '',
       '## Quy ước', '',
       '- **Kiểu Power BI:** INTEGER, BIGINT là Whole number; DECIMAL(18,2) là Fixed decimal number (tiền); DOUBLE là Decimal number; VARCHAR là Text; DATE, TIME, TIMESTAMP, BOOLEAN giữ nguyên kiểu.',
       '- **Vai trò:** Khóa, Khóa ngoại, Thuộc tính (dùng làm trục, bộ lọc), Measure (cột tổng tử số hoặc mẫu số, không kéo trực tiếp vào visual mà dùng measure DAX ở `measures.tmdl`).',
       '- **Ẩn:** khóa, cột sắp xếp và cột kỹ thuật ẩn khỏi Report view; mọi cột của `agg_*` ẩn (chỉ dùng qua measure); cube ẩn các cột measure.',
       '- Khóa 0 trong mọi dimension là dòng **Missing** (A18): giá trị NULL hoặc mã không có trong dimension nhận khóa 0.', '',
       '## Mục lục', '', '| Bảng | Dòng | Vai trò |', '|---|---:|---|']
order = ['dim_date', 'dim_time', 'dim_location', 'dim_location_geometry', 'dim_vendor', 'dim_rate_code', 'dim_payment_type',
         'dim_trip_profile', M.P, M.H, M.D, M.O, M.F, M.Q, 'cube_revenue', 'cube_zone']
for t in order:
    kind = {'dim': 'Dimension', 'agg': 'Bảng tổng hợp (fact của Power BI)', 'cube': 'Cube OLAP (không nối)'}[table_kind(t)]
    out.append(f'| [{t}](#{t.replace("_", "_")}) | {ROWS[t]:,} | {kind} |'.replace(',', '.'))
out.append('')
for t in order:
    out += [f'## {t}', '', f'`{t}.parquet`, {ROWS[t]:,} dòng. '.replace(',', '.') + (FILE_NOTE.get(t) or AGG_NOTE.get(t, '')), '']
    if t in M.GRAIN:
        out += [f'**Grain:** {M.GRAIN[t]}.', '']
    out += ['| Cột | Kiểu parquet | Kiểu Power BI | Vai trò | Ẩn | Mô tả |', '|---|---|---|---|---|---|']
    for col, ty in SCHEMA[t]:
        out.append(f'| `{col}` | {ty} | {PBI_TYPE[base_type(ty)]} | {role_of(t, col)} | {hidden_of(t, col)} | {desc_of(t, col)} |')
    for ct, cc, cdax, cd in M.CALC_COLUMNS:
        if ct == t:
            out.append(f'| `{cc}` | (DAX) | Text | Thuộc tính (cột tính) | | {cd} |')
    if t == 'dim_location':
        for col, ty, d in (('centroid_lat', 'DOUBLE', ''), ('centroid_lon', 'DOUBLE', ''), ('location_key_text', 'VARCHAR', ''), ('zone_label', 'VARCHAR', '')):
            out.append(f'| `{col}` | (Power Query) | {PBI_TYPE[ty]} | Thuộc tính | | {M.COLUMN_DESC[col]} |')
    out.append('')
out += ['## dim_location_dropoff (bảng tạo trong Power Query)', '',
        'Bản **Reference** của `dim_location`, mọi tên cột thêm hậu tố ` (trả)` (ví dụ `zone_label (trả)`, `location_key (trả)`). '
        'Dùng cho vai trò zone trả của `agg_od_monthly`. Ẩn `location_key (trả)`.', '',
        '## Bảng tính DAX (không nối)', '',
        '| Bảng | Cột | Ý nghĩa |', '|---|---|---|',
        '| `Thành phần` | `Thành phần`, `Thứ tự` | 10 thành phần tiền của doanh thu (fare, extra, mta_tax, tip, tolls, improvement, congestion, airport, cbd, residual) để vẽ waterfall BQ10 |',
        '| `Cờ chất lượng` | `Cờ`, `Mô tả`, `Thứ tự` | 13 cờ chất lượng của Fact để vẽ cột theo từng cờ (BQ14) |',
        '| `_Measures` | `_` (ẩn) | Bảng chứa toàn bộ measure |', '']

# TopoJSON
obj_name = list(topo['objects'].keys())[0]
geoms = topo['objects'][obj_name]['geometries']
props = sorted({k for g in geoms for k in g['properties']})
ids = [g['properties']['location_key'] for g in geoms]
names = {}
for g in geoms:
    names.setdefault(g['properties']['zone_name'], []).append(g['properties']['location_key'])
dups = {n: k for n, k in names.items() if len(k) > 1}
tr = topo['transform']
out += ['## taxi_zones.topojson', '',
        f'`taxi_zones.topojson`, {os.path.getsize(os.path.join(PARQUET_DIR, "taxi_zones.topojson")):,} byte. Kiểm tra trực tiếp trên file:'.replace(',', '.'), '',
        '| Mục | Giá trị |', '|---|---|',
        f'| Kiểu | `{topo["type"]}` (TopoJSON, có `transform` lượng tử hóa) |',
        f'| Tên object | `{obj_name}` (duy nhất), kiểu `{topo["objects"][obj_name]["type"]}`, {len(geoms)} hình |',
        f'| Thuộc tính của mỗi hình | {", ".join("`" + p + "`" for p in props)} |',
        f'| **Thuộc tính khóa để khớp zone** | `location_key` (số nguyên {min(ids)}–{max(ids)}, {len(set(ids))} giá trị duy nhất, bằng `dim_location.location_key`) |',
        f'| Thuộc tính không dùng để khớp | `zone_name` bị trùng ({", ".join(dups)}), nên không dùng làm khóa; `borough_name` chỉ là nhóm |',
        '| `id` của hình | Số thứ tự 0–262 trong file, **không** phải LocationID: không dùng |',
        f'| Hệ tọa độ | Kinh độ, vĩ độ WGS84 (EPSG:4326). Giải lượng tử bằng `transform`: scale = [{tr["scale"][0]:.3e}, {tr["scale"][1]:.3e}], translate = [{tr["translate"][0]:.5f}, {tr["translate"][1]:.5f}] |',
        f'| Hộp bao (bbox) | {", ".join(f"{v:.4f}" for v in topo["bbox"])} (kinh độ min, vĩ độ min, kinh độ max, vĩ độ max) |',
        '| Zone không có hình | 0 (Missing), 264 (Unknown), 265 (Outside of NYC): không có trong file; `dim_location.has_geometry` = 0 |', '',
        'Khi dùng Shape map, trường Location phải khớp thuộc tính `location_key`: dùng cột văn bản `dim_location[location_key_text]` (Power Query thêm). '
        'Chi tiết các điểm chưa chắc chắn của Shape map ở `huong-dan-tung-buoc.md`.']
write('tu-dien-du-lieu.md', '\n'.join(out))


# ------------------------------------------------------------------------------------------------ power-query.md
def m_types(cols):
    return ', '.join('{"%s", %s}' % (c, M_TYPE[base_type(t)]) for c, t in cols)


def m_file(name):
    return f'Parquet.Document(File.Contents(Text.TrimEnd(ThuMucDuLieu, "\\") & "\\{name}.parquet"))'


def m_generic(name, comment=''):
    return (f'let\n    Nguon = {m_file(name)},\n    DatKieu = Table.TransformColumnTypes(Nguon, {{{m_types(SCHEMA[name])}}})\nin\n    DatKieu')


q = {}
q['ThuMucDuLieu'] = '"C:\\nyc-taxi\\export\\" meta [IsParameterQuery = true, IsParameterQueryRequired = true, Type = "Text"]'
text_cols = ['day_of_week_name', 'month_name', 'year_month', 'year_quarter', 'holiday_name']
q['dim_date'] = (
    'let\n'
    f'    Nguon = {m_file("dim_date")},\n'
    f'    DatKieu = Table.TransformColumnTypes(Nguon, {{{m_types(SCHEMA["dim_date"])}}}),\n'
    '    // Khóa 0 (Missing) có full_date trống: gán 2023-12-31 để dải ngày liên tục (2023-12-31 → 2026-01-01), dùng được Mark as date table\n'
    '    GanNgay = Table.ReplaceValue(DatKieu, null, #date(2023, 12, 31), Replacer.ReplaceValue, {"full_date"}),\n'
    '    // Nhãn "Missing": parquet đã có "Missing" ở day_of_week_name, month_name, year_month, year_quarter của khóa 0; chỉ holiday_name còn trống\n'
    '    GanNhan = Table.ReplaceValue(\n'
    '        GanNgay, each [holiday_name], each if [date_key] = 0 then "Missing" else [holiday_name], Replacer.ReplaceValue, {"holiday_name"}\n'
    '    )\n'
    'in\n    GanNhan')
q['dim_time'] = m_generic('dim_time')
q['dim_location_geometry'] = m_generic('dim_location_geometry')
loc_cols = [c for c in SCHEMA['dim_location']]
q['dim_location'] = (
    'let\n'
    f'    Nguon = {m_file("dim_location")},\n'
    f'    DatKieu = Table.TransformColumnTypes(Nguon, {{{m_types(loc_cols)}}}),\n'
    '    BoCotKyThuat = Table.RemoveColumns(DatKieu, {"dw_updated_at"}),\n'
    '    // Ghép tâm zone từ dim_location_geometry (zone 0, 264, 265 không có hình nên tâm để trống)\n'
    '    GhepTam = Table.NestedJoin(BoCotKyThuat, {"location_key"}, dim_location_geometry, {"location_key"}, "tam", JoinKind.LeftOuter),\n'
    '    MoTam = Table.ExpandTableColumn(GhepTam, "tam", {"centroid_lat", "centroid_lon"}),\n'
    '    // Văn bản của khóa, dùng làm trường Location của Shape map (khớp thuộc tính location_key của TopoJSON)\n'
    '    ThemKhoaChu = Table.AddColumn(MoTam, "location_key_text", each Text.From([location_key]), type text),\n'
    '    // Nhãn zone duy nhất: tên zone trùng (Corona, Governor\'s Island/Ellis Island/Liberty Island) thêm (LocationID)\n'
    '    DanhSachTen = List.Buffer(ThemKhoaChu[zone_name]),\n'
    '    ThemNhan = Table.AddColumn(\n'
    '        ThemKhoaChu, "zone_label",\n'
    '        each if List.Count(List.Select(DanhSachTen, (x) => x = [zone_name])) > 1\n'
    '             then [zone_name] & " (" & Text.From([location_id]) & ")" else [zone_name],\n'
    '        type text\n'
    '    )\n'
    'in\n    ThemNhan')
q['dim_location_dropoff'] = (
    '// Tạo bằng Reference (chuột phải dim_location > Reference), rồi dán mã này vào Advanced Editor\n'
    'let\n'
    '    Nguon = dim_location,\n'
    f'    DoiTen = Table.TransformColumnNames(Nguon, each _ & "{SUFFIX}")\n'
    'in\n    DoiTen')
for t in ['dim_vendor', 'dim_rate_code', 'dim_payment_type', 'dim_trip_profile']:
    q[t] = m_generic(t)
for t in [M.P, M.H, M.D, M.O, M.F, M.Q, 'cube_revenue', 'cube_zone']:
    q[t] = m_generic(t)

pq = ['# Power Query (M)', '',
      'Mã M cho từng bảng, sinh từ schema thật của parquet. Thư mục dữ liệu là **tham số** `ThuMucDuLieu` = `C:\\nyc-taxi\\export\\`; '
      'đổi tham số là mọi truy vấn trỏ sang thư mục mới (mã tự thêm hoặc bớt dấu `\\` cuối).', '',
      '## Cách tạo', '',
      '1. **Transform data** để mở Power Query Editor.',
      '2. Tạo tham số: **Manage Parameters > New Parameter**, Name `ThuMucDuLieu`, Type `Text`, Current Value `C:\\nyc-taxi\\export\\`. '
      '(Hoặc New Source > Blank Query, mở Advanced Editor và dán mã của mục `ThuMucDuLieu` bên dưới.)',
      '3. Với mỗi bảng: **New Source > Blank Query**, **Advanced Editor**, xóa nội dung, dán mã, **Done**, rồi đổi tên truy vấn đúng như tiêu đề mục.',
      '4. Tạo theo **đúng thứ tự** của danh sách dưới (`dim_location` cần `dim_location_geometry`; `dim_location_dropoff` cần `dim_location`).',
      '5. Chuột phải `dim_location_geometry` > bỏ chọn **Enable load** (truy vấn trung gian, tâm zone đã được ghép vào `dim_location`).',
      '6. **Close & Apply**. Nạp lần đầu `agg_pickup_hourly` (4,1 triệu dòng) và `agg_dropoff_hourly` (3,1 triệu dòng) mất vài chục giây.', '',
      '## Quy ước kiểu dữ liệu', '',
      '| Parquet | Kiểu M | Kiểu Power BI |', '|---|---|---|',
      '| INTEGER, BIGINT (mọi khóa, số đếm) | `Int64.Type` | Whole number |',
      '| DECIMAL(18,2) (mọi khoản tiền) | `Currency.Type` | Fixed decimal number |',
      '| DOUBLE (tâm zone, tổng quãng đường, tốc độ, tip %) | `type number` | Decimal number |',
      '| VARCHAR, DATE, TIME, TIMESTAMP, BOOLEAN | `type text`, `type date`, `type time`, `type datetime`, `type logical` | Text, Date, Time, Date/time, True/False |', '',
      'Ép kiểu rõ ràng ở bước `DatKieu` của mọi truy vấn để Power BI không tự đoán kiểu. Fixed decimal cộng tiền chính xác tới 4 chữ số thập phân.', '',
      '## Truy vấn', '']
seq = ['ThuMucDuLieu', 'dim_date', 'dim_time', 'dim_location_geometry', 'dim_location', 'dim_location_dropoff', 'dim_vendor', 'dim_rate_code',
       'dim_payment_type', 'dim_trip_profile', M.P, M.H, M.D, M.O, M.F, M.Q, 'cube_revenue', 'cube_zone']
notes = {
    'ThuMucDuLieu': 'Tham số (kiểu Text).',
    'dim_date': 'Khóa 0 gán `full_date` = 2023-12-31 (dải ngày liên tục 2023-12-31 → 2026-01-01, 733 dòng, không trống, không trùng) và nhãn `Missing`. '
                'Sau Close & Apply: Table tools > **Mark as date table** > cột `full_date`. Cột số `calendar_year`, `month_number`, `quarter_number`, `day_of_month`, `day_of_week_number` của khóa 0 vẫn trống: ô lọc năm sẽ có mục (Blank), bỏ chọn.',
    'dim_time': 'Giữ nguyên, khóa 0 là Missing.',
    'dim_location_geometry': 'Truy vấn trung gian, **tắt Enable load**.',
    'dim_location': 'Bỏ `dw_updated_at`, ghép `centroid_lat`, `centroid_lon`, thêm `location_key_text` và `zone_label`.',
    'dim_location_dropoff': 'Reference từ `dim_location`, thêm hậu tố ` (trả)` vào tên mọi cột. Vai trò zone trả của `agg_od_monthly`.',
}
for t in seq:
    pq += [f'### {t}', '']
    if t in notes:
        pq += [notes[t], '']
    elif t in AGG_NOTE:
        pq += [f'{ROWS[t]:,} dòng. Grain: {M.GRAIN[t]}.'.replace(',', '.'), '']
    pq += ['```m', q[t], '```', '']
pq += ['## Sort by column', '',
       'Chọn cột ở cột "Sắp xếp", rồi Column tools > **Sort by column** > chọn cột ở cột "Theo". Cột "Theo" là cột ẩn.', '',
       '| Bảng | Cột cần sắp xếp | Sắp xếp theo | Ghi chú |', '|---|---|---|---|']
sort_notes = {('dim_date', 'month_name'): 'January … December thay cho A–Z', ('dim_date', 'day_of_week_name'): 'Thứ Hai … Chủ Nhật',
              ('dim_time', 'time_period'): 'Early Morning … Night', ('dim_trip_profile', 'passenger_group'): 'Solo, Small Group, Large Group, Unknown',
              ('dim_trip_profile', 'distance_band'): 'Short … Invalid', ('dim_trip_profile', 'store_and_forward'): 'Y, N, Unknown',
              ('dim_vendor', 'vendor_name'): 'Theo khóa (một-một)', ('dim_vendor', 'vendor_label'): 'Theo khóa (một-một)',
              ('dim_rate_code', 'rate_code_name'): 'Theo khóa (một-một)', ('dim_payment_type', 'payment_type_name'): 'Theo khóa (một-một)',
              ('Thành phần', 'Thành phần'): 'Thứ tự của waterfall', ('Cờ chất lượng', 'Mô tả'): 'Thứ tự 13 cờ'}
for t, c, s in M.SORT_BY:
    pq.append(f'| `{t}` | `{c}` | `{s}` | {sort_notes.get((t, c), "")} |')
pq += ['', 'Không cần Sort by column: `year_month` và `year_quarter` (chuỗi YYYY-MM, YYYY-Qn đã đúng thứ tự khi sắp A–Z), `hour_number`, `calendar_year`. '
       '`rate_code_group` và `payment_group` **không** sắp xếp theo khóa được (nhiều khóa chung một nhóm); để sắp A–Z.', '',
       '## Cột ẩn (Report view)', '', '| Bảng | Cột ẩn |', '|---|---|']
for t, cols in M.HIDDEN_COLUMNS.items():
    pq.append(f'| `{t}` | {", ".join("`" + c + "`" for c in cols)} |')
pq.append('| `agg_*` (6 bảng) | Ẩn mọi cột (chỉ dùng qua measure); chọn bảng trong Model view, chọn tất cả cột, Properties > Is hidden |')
pq.append('| `cube_revenue`, `cube_zone` | Ẩn mọi cột measure (số đếm, tiền, tổng); giữ cột chiều và `grouping_id` |')
write('power-query.md', '\n'.join(pq))

# ------------------------------------------------------------------------------------------------ quan-he.md
rel = ['# Quan hệ', '',
       'Mô hình hình sao: 6 bảng `agg_*` ở giữa, 8 dimension xung quanh. Mọi quan hệ **một-nhiều (1:*)**, hướng lọc **Single** (từ dimension xuống bảng tổng hợp), **Active**. '
       'Tạo trong Model view bằng cách kéo cột khóa từ dimension (phía 1) sang bảng tổng hợp (phía *).', '',
       '| # | Từ (phía 1) | → | Đến (phía *) | Cardinality | Hướng lọc | Trạng thái | Ghi chú |', '|---:|---|---|---|---|---|---|---|']
for i, (many, mc, one, oc, note) in enumerate(M.RELATIONSHIPS, 1):
    rel.append(f'| {i} | `{one}.{oc}` | → | `{many}.{mc}` | 1:* | single | active | {note} |')
rel += ['', f'Tổng cộng {len(M.RELATIONSHIPS)} quan hệ, đều active, không có quan hệ inactive và không có chu trình.', '',
        '## Điểm cần nhớ', '',
        '- **Lượt đón và lượt trả dùng chung dimension.** `agg_dropoff_hourly` nối `dim_date`, `dim_time`, `dim_location` bằng khóa ngày, giờ, zone **trả** (active). '
        'Nhờ vậy một slicer năm, tháng, borough và một bản đồ lọc được cả `[Lượt đón]` lẫn `[Lượt trả]`. Hệ quả: slicer ngày lọc `agg_pickup_*` theo ngày **đón** nhưng lọc `agg_dropoff_hourly` theo ngày **trả**; '
        'mỗi trang ghi rõ "theo thời điểm đón" hoặc "theo thời điểm trả".',
        '- **`agg_od_monthly` có hai vai trò zone.** `pickup_location_key` → `dim_location` (đón), `dropoff_location_key` → `dim_location_dropoff` (trả, bản Reference có hậu tố ` (trả)`). '
        'Nhờ đó Top N tuyến có hai trường tách biệt: `dim_location[zone_label]` và `dim_location_dropoff[zone_label (trả)]`.',
        '- **Bảng theo tháng** (`agg_od_monthly`, `agg_profile_monthly`, `agg_quality_monthly`) nối `dim_date` qua `date_key` của **ngày 1** trong tháng. '
        '**Visual của các bảng này chỉ dùng từ cấp tháng trở lên** (trục `year_month`, `month_name`, `calendar_year`, `year_quarter`). Không đặt `full_date` hay `day_of_month` lên trục: toàn bộ số của tháng dồn vào ngày 1; '
        'slicer chọn khoảng ngày giữa tháng sẽ làm mất số.',
        '- **Bảng `dim_trip_profile` chỉ lọc được `agg_profile_monthly`.** Muốn cắt theo nhóm khách hay nhóm quãng đường phải dùng các measure có hậu tố `(hồ sơ)`; `[Số chuyến]` không phản ứng với `dim_trip_profile`.',
        '- **`dim_payment_type` chỉ lọc `agg_pickup_daily`.** `agg_pickup_hourly`, `agg_dropoff_hourly` không có Payment Type: không dùng `[Doanh thu theo giờ]` với trục hình thức thanh toán.',
        '- **Khóa 0 (Missing).** Mọi khóa trong `agg_*` đều có trong dimension (đã kiểm: 0 khóa mồ côi), nên không có dòng (Blank) do quan hệ; '
        'dòng Missing hiện thành "Missing". Lượt trả có `date_key` = 0 (3 dòng) rơi vào ngày 2023-12-31 của `dim_date`.', '',
        '## Bảng không nối', '',
        '| Bảng | Lý do |', '|---|---|',
        '| `cube_revenue`, `cube_zone` | Có dòng tổng nhãn `ALL`; nối vào dimension sẽ làm slicer cộng trùng. Chỉ dùng cho trang OLAP, tự có cột năm, quý, tháng, borough, Vendor |',
        '| `Thành phần` | Bảng tính DAX 10 dòng, điều khiển measure `[Tiền mỗi chuyến theo thành phần]` (waterfall BQ10) |',
        '| `Cờ chất lượng` | Bảng tính DAX 13 dòng, điều khiển measure `[Số dòng theo cờ]` và `[Tỷ lệ theo cờ]` (BQ14) |',
        '| `_Measures` | Chỉ chứa measure |', '',
        '## Mark as date table', '',
        'Chọn `dim_date` > Table tools > **Mark as date table** > `full_date`. Cần cho `PARALLELPERIOD` trong MoM, YoY. Điều kiện: cột không trống, không trùng, liên tục: '
        'đã đảm bảo nhờ Power Query gán 2023-12-31 cho khóa 0.']
write('quan-he.md', '\n'.join(rel))

# ------------------------------------------------------------------------------------------------ measures.tmdl, measures.md
T = '\t'


def tmdl_name(n):
    return "'" + n + "'"


tm = ['createOrReplace', '']
for tname, spec in M.CALC_TABLES.items():
    tm.append(f'{T}table {tmdl_name(tname)}')
    for cname, ctype in spec['columns']:
        tm.append(f'{T * 2}column {tmdl_name(cname)}')
        tm.append(f'{T * 3}dataType: {ctype}')
        if cname in M.HIDDEN_COLUMNS.get(tname, []):
            tm.append(f'{T * 3}isHidden')
        tm.append(f'{T * 3}sourceColumn: [{cname}]')
        tm.append(f'{T * 3}summarizeBy: none')
        for t, c, s in M.SORT_BY:
            if t == tname and c == cname:
                tm.append(f'{T * 3}sortByColumn: {tmdl_name(s)}')
    rows = ',\n'.join(f'{T * 6}{{' + ', '.join(f'"{v}"' if isinstance(v, str) else str(v) for v in r) + '}' for r in spec['rows'])
    cols = ', '.join(f'"{c}", {"STRING" if ty == "string" else "INTEGER"}' for c, ty in spec['columns'])
    tm += [f'{T * 2}partition {tmdl_name(tname)} = calculated', f'{T * 3}mode: import', f'{T * 3}source = ```',
           f'{T * 4}DATATABLE(', f'{T * 5}{cols},', f'{T * 5}{{', rows, f'{T * 5}}}', f'{T * 4})', f'{T * 4}```', '']
tm += [f'{T}table _Measures', '']
for name, folder, reads, fmt, dax, desc in M.MEASURES:
    tm.append(f'{T * 2}/// {desc}. Đọc từ {reads}.')
    if '\n' in dax:
        tm.append(f'{T * 2}measure {tmdl_name(name)} = ```')
        for line in dax.split('\n'):
            tm.append(f'{T * 4}{line}')
        tm.append(f'{T * 4}```')
    else:
        tm.append(f'{T * 2}measure {tmdl_name(name)} = {dax}')
    tm.append(f'{T * 3}formatString: {fmt}')
    tm.append(f'{T * 3}displayFolder: {folder}')
    tm.append('')
tm += [f'{T * 2}column _', f'{T * 3}dataType: int64', f'{T * 3}isHidden', f'{T * 3}sourceColumn: [_]', f'{T * 3}summarizeBy: none', '',
       f'{T * 2}partition _Measures = calculated', f'{T * 3}mode: import', f'{T * 3}source = ROW("_", 1)']
write('measures.tmdl', '\n'.join(tm))

md = ['# Measure (DAX thuần)', '',
      f'{len(M.MEASURES)} measure, đặt trong bảng `_Measures`, chia display folder theo trang. File này giống `measures.tmdl` nhưng là DAX thuần để dán tay '
      '(Modeling > New measure) phòng khi TMDL view lỗi. Quy ước: mọi tỷ lệ dùng `DIVIDE(tổng tử số, tổng mẫu số)`; mẫu số bằng 0 trả BLANK. '
      'Mỗi measure ghi **đọc từ bảng nào** và grain của bảng đó.', '',
      '## Tạo hai bảng tính trước', '',
      'Modeling > New table, dán lần lượt:', '']
for tname, spec in M.CALC_TABLES.items():
    cols = ', '.join(f'"{c}", {"STRING" if ty == "string" else "INTEGER"}' for c, ty in spec['columns'])
    rows = ',\n        '.join('{' + ', '.join(f'"{v}"' if isinstance(v, str) else str(v) for v in r) + '}' for r in spec['rows'])
    md += [f'`{tname}`:', '', '```dax', f"{tname} =\nDATATABLE(\n    {cols},\n    {{\n        {rows}\n    }}\n)", '```', '']
md += ['## Tạo cột tính (calculated column)', '', 'Chọn bảng, Table tools > New column:', '']
for ct, cc, cdax, cd in M.CALC_COLUMNS:
    md += [f'`{ct}[{cc}]`: {cd}.', '', '```dax', f'{cc} =', cdax, '```', '']
md += ['Sau đó: chọn cột `Thứ tự` > Column tools > ẩn; chọn cột `Thành phần` (hoặc `Mô tả`) > Sort by column > `Thứ tự`. Tạo bảng `_Measures` bằng `_Measures = ROW("_", 1)` rồi ẩn cột `_`; '
       'tạo measure vào bảng này (chọn bảng khi New measure) và đặt Display folder ở Model view.', '',
       '## Mục lục theo trang', '']
folders = []
for m_ in M.MEASURES:
    if m_[1] not in folders:
        folders.append(m_[1])
folders.sort()
for f in folders:
    md.append(f'- **{f}**: ' + ', '.join(f'`{m_[0]}`' for m_ in M.MEASURES if m_[1] == f))
md.append('')
for f in folders:
    md += [f'## {f}', '']
    for name, folder, reads, fmt, dax, desc in M.MEASURES:
        if folder != f:
            continue
        md += [f'### {name}', '', f'{desc}.', '',
               f'- **Đọc từ:** `{reads}` (grain: {M.GRAIN.get(reads, "")})', f'- **Định dạng:** `{fmt}`', '',
               '```dax', f'{name} =', *dax.split('\n'), '```', '']
write('measures.md', '\n'.join(md))
print(f'{len(M.MEASURES)} measure, {len(M.RELATIONSHIPS)} quan hệ, {len(SCHEMA)} bảng parquet')
