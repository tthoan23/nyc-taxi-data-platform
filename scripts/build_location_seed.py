"""
Sinh taxi_dbt/seeds/dim_location.csv từ taxi_zone_lookup.csv (báo cáo mục 5.4, 5.8).
Seed có khóa ghi cứng: location_key = LocationID (1-265), khóa 0 là Missing. Chạy lại chỉ khi lookup đổi.

    python scripts/build_location_seed.py data/raw/taxi_zone_lookup.csv taxi_dbt/seeds/dim_location.csv
"""
import csv
import sys

SEED_DATE = '2026-12-02 00:00:00'          # dw_updated_at: ngày cập nhật seed; đổi khi sửa nội dung
BOROUGHS_NYC = {'Manhattan', 'Brooklyn', 'Queens', 'Bronx', 'Staten Island'}
AIRPORTS = {1, 132, 138}                   # EWR, JFK, LaGuardia


def location_group(location_id, borough):
    if location_id == 264:
        return 'Unknown'
    if location_id == 265:
        return 'Outside NYC'
    if borough == 'EWR':
        return 'EWR'
    if borough in BOROUGHS_NYC:
        return 'NYC'
    raise ValueError(f'Borough lạ ở LocationID {location_id}: {borough!r}')


def main(src, dst):
    with open(src, encoding='utf-8', newline='') as f:
        zones = {int(r['LocationID']): r for r in csv.DictReader(f)}   # "N/A" giữ nguyên chuỗi
    assert sorted(zones) == list(range(1, 266)), 'Lookup phải có đủ LocationID 1-265'
    rows = [[0, '', 'Missing', 'Missing', 'Missing', 'Missing', 0, 0, SEED_DATE]]
    for i in sorted(zones):
        z = zones[i]
        rows.append([i, i, z['Zone'], z['Borough'], z['service_zone'], location_group(i, z['Borough']),
                     int(i in AIRPORTS), int(1 <= i <= 263), SEED_DATE])
    with open(dst, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['location_key', 'location_id', 'zone_name', 'borough_name', 'service_zone',
                    'location_group', 'is_airport', 'has_geometry', 'dw_updated_at'])
        w.writerows(rows)
    print(f'Đã ghi {len(rows)} dòng vào {dst}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
