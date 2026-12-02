"""
Đối chiếu Fact mới với số của bản cũ (docs/doi-chieu-main.csv), theo tháng đón x vendor.

Đếm các dòng của dwh.fact_taxi_trip thỏa ĐÚNG điều kiện lọc cũ của main (mage_taxi/transformers/clean_stage.py):
  rn = 1 theo khóa 7 cột (vendor, giờ đón, giờ trả, zone đón, zone trả, fare, total; thứ tự source_file_id, source_row_number)
  trip_distance > 0, fare_amount >= 0, total_amount > 0, giờ trả >= giờ đón, thời lượng <= 86.400 giây, giờ đón trong 2024-2025
rồi so với dòng fact_by_month_vendor của CSV. Chỉ đọc file DuckDB, ghi kết quả ra CSV.

Cách dùng (trong container):
    python scripts/reconcile_main.py warehouse/taxi_24m.duckdb docs/doi-chieu-main.csv tmp/doi-chieu-ket-qua.csv
"""
import csv
import os
import sys

import duckdb

db_path, ref_path, out_path = sys.argv[1:4]
con = duckdb.connect(db_path, read_only=True)
con.execute("set memory_limit = '3GB'; set threads = 2; set preserve_insertion_order = false")
tmp = os.environ.get('DUCKDB_TEMP_DIR', '/home/src/tmp/spill_24m')
os.makedirs(tmp, exist_ok=True)
con.execute(f"set temp_directory = '{tmp}'")

ref = {}
with open(ref_path, encoding='utf-8') as f:
    for r in csv.DictReader(f):
        if r['section'] == 'fact_by_month_vendor':
            ref[(r['year_month'], int(r['vendor_id']) if r['vendor_id'] else None, r['metric'])] = float(r['value'])

new = con.execute("""
    with ranked as (
        select f.pickup_ts, f.dropoff_ts, f.trip_distance, f.fare_amount, f.total_amount, f.trip_duration_seconds, f.vendor_key,
               row_number() over (partition by f.vendor_key, f.pickup_ts, f.dropoff_ts, f.pickup_location_key,
                                  f.dropoff_location_key, f.fare_amount, f.total_amount
                                  order by f.source_file_id, f.source_row_number) as rn
        from dwh.fact_taxi_trip f)
    select strftime(r.pickup_ts, '%Y-%m') ym, v.vendor_id, count(*) trips, round(sum(r.total_amount), 2) total
    from ranked r left join dwh.dim_vendor v using (vendor_key)
    where r.rn = 1 and r.trip_distance > 0 and r.fare_amount >= 0 and r.total_amount > 0
      and r.dropoff_ts >= r.pickup_ts and r.trip_duration_seconds <= 86400
    group by 1, 2 order by 1, 2
""").fetchall()

keys = {(ym, v) for ym, v, _ in {(k[0], k[1], 0) for k in ref}} | {(ym, v) for ym, v, _, _ in new}
newd = {(ym, v): (n, t) for ym, v, n, t in new}
rows, tot_new, tot_old = [], 0, 0
for ym, v in sorted(keys, key=lambda k: (k[0], -1 if k[1] is None else k[1])):
    n, t = newd.get((ym, v), (0, 0.0))
    on, ot = ref.get((ym, v, 'trips'), 0.0), ref.get((ym, v, 'total_amount_sum'), 0.0)
    tot_new += n; tot_old += on
    rows.append([ym, v, int(on), n, n - int(on), ot, float(t), round(float(t) - ot, 2)])
with open(out_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['year_month', 'vendor_id', 'trips_old', 'trips_new_old_filter', 'trips_diff', 'total_old', 'total_new_old_filter', 'total_diff'])
    w.writerows(rows)
print(f'tổng cũ {int(tot_old):,} | tổng Fact mới thỏa điều kiện cũ {tot_new:,} | chênh {tot_new - int(tot_old):,}')
print(f'số cặp tháng x vendor lệch số chuyến: {sum(1 for r in rows if r[4] != 0)} / {len(rows)}')
print(f'số cặp lệch tiền > 0,01: {sum(1 for r in rows if abs(r[7]) > 0.01)}')
