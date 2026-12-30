# Nhận: 6 chuyến mẫu A-F dựng trong DuckDB bộ nhớ.
# Làm:  chạy đúng 3 câu SQL của block clean_stage (run_clean_sql) trên 6 chuyến mẫu.
# Trả:  in bảng kết quả và assert khớp kỳ vọng cho từng chuyến.
import sys
import duckdb
import pandas as pd

sys.path.insert(0, '/home/src/taxi_etl')
from data_exporters.duckdbloader import CREATE_YELLOW_TRIP
from transformers.clean_stage import run_clean_sql

con = duckdb.connect()
with open('/home/src/sql/00_schemas.sql', encoding='utf-8') as f:
    con.execute(f.read())
con.execute(CREATE_YELLOW_TRIP)

# 6 chuyến mẫu đón ngày 10/03/2025 (is_cbd_applicable = 1)
# Cột: (VendorID, pickup, dropoff, passenger_count, trip_distance, RatecodeID, store_and_fwd_flag,
#       PULocationID, DOLocationID, payment_type, fare, extra, mta_tax, tip, tolls, imp, total, cong, airport, cbd,
#       source_file_id, source_row_number, source_batch_id)
TRIPS = [
    # A: 3.0 dặm, 15 phút, 1 khách, thẻ, fare 17.70, tip 4.49, total 26.94, cộng đúng 26.94
    (1, '2025-03-10 10:00:00', '2025-03-10 10:15:00', 1, 3.0, 1, 'N', 161, 236, 1,
     17.70, 0.0, 0.50, 4.49, 0.0, 1.00, 26.94, 2.50, 0.0, 0.75, 202503, 1, 'TEST'),
    # B: giống A nhưng quãng đường = 0 (khác giờ đón để không trùng 7 cột TV02 với A)
    (1, '2025-03-10 11:00:00', '2025-03-10 11:15:00', 1, 0.0, 1, 'N', 161, 236, 1,
     17.70, 0.0, 0.50, 4.49, 0.0, 1.00, 26.94, 2.50, 0.0, 0.75, 202503, 2, 'TEST'),
    # C: Flex (payment 0), 3.0 dặm, 15 phút; passenger, ratecode, congestion, airport = NULL; known=22.25, total=24.75
    (2, '2025-03-10 10:00:00', '2025-03-10 10:15:00', None, 3.0, None, None, 161, 236, 0,
     20.00, 0.0, 0.50, 0.0, 0.0, 1.00, 24.75, None, None, 0.75, 202503, 3, 'TEST'),
    # D: Dispute (payment 4), 3.0 dặm, 15 phút, 1 khách, fare -17.70, total -26.94, cộng đúng -26.94
    (2, '2025-03-10 10:00:00', '2025-03-10 10:15:00', 1, 3.0, 1, 'N', 161, 236, 4,
     -17.70, 0.0, -0.50, -4.49, 0.0, -1.00, -26.94, -2.50, 0.0, -0.75, 202503, 4, 'TEST'),
    # E: thẻ, 150 dặm trong 15 phút, total 1200 USD (cộng đúng 1200)
    (1, '2025-03-10 10:00:00', '2025-03-10 10:15:00', 1, 150.0, 1, 'N', 161, 236, 1,
     995.25, 0.0, 0.50, 200.00, 0.0, 1.00, 1200.00, 2.50, 0.0, 0.75, 202503, 5, 'TEST'),
    # F: tiền mặt (payment 2), 8 khách, giờ trả trước giờ đón
    (1, '2025-03-10 10:15:00', '2025-03-10 10:00:00', 8, 3.0, 1, 'N', 161, 236, 2,
     17.70, 0.0, 0.50, 0.0, 0.0, 1.00, 22.45, 2.50, 0.0, 0.75, 202503, 6, 'TEST'),
]

con.executemany("""
    insert into stage.yellow_trip values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?, current_timestamp)
""", TRIPS)

run_clean_sql(con, [202503])

df = con.execute("""
    select source_row_number as id, valid_trip_count as valid, revenue_eligible_count as rev,
           passenger_eligible_count as pax, speed_eligible_count as spd, tip_eligible_count as tip,
           pickup_eligible_count as pu, dropoff_eligible_count as do_,
           known_component_sum, amount_residual, is_total_inconsistent,
           is_distance_outlier, is_speed_outlier, is_invalid_duration, is_passenger_unknown,
           is_fee_component_missing, is_negative_fare, is_negative_total, quality_issue_count,
           passenger_group, distance_band
    from stage.clean_trip order by source_row_number
""").df()
print(df.to_string(index=False))

rows = {r['id']: r for _, r in df.iterrows()}
# A
assert (rows[1]['valid'], rows[1]['pax'], rows[1]['spd'], rows[1]['tip'], rows[1]['rev'], rows[1]['quality_issue_count']) == (1, 1, 1, 1, 1, 0)
# B
assert (rows[2]['valid'], rows[2]['pax'], rows[2]['spd'], rows[2]['tip'], rows[2]['rev'], rows[2]['quality_issue_count']) == (0, 0, 0, 0, 1, 0)
# C
assert (rows[3]['valid'], rows[3]['spd'], rows[3]['rev'], rows[3]['pax'], rows[3]['tip'], rows[3]['quality_issue_count']) == (1, 1, 1, 0, 0, 2)
assert float(rows[3]['known_component_sum']) == 22.25 and float(rows[3]['amount_residual']) == 2.50
assert pd.isna(rows[3]['is_total_inconsistent'])
# D
assert (rows[4]['valid'], rows[4]['rev'], rows[4]['pu'], rows[4]['do_'], rows[4]['quality_issue_count']) == (0, 0, 1, 1, 2)
assert (rows[4]['is_negative_fare'], rows[4]['is_negative_total']) == (1, 1)
# E
assert (rows[5]['valid'], rows[5]['rev'], rows[5]['pax'], rows[5]['spd'], rows[5]['tip'], rows[5]['quality_issue_count']) == (0, 0, 0, 0, 0, 2)
assert (rows[5]['is_distance_outlier'], rows[5]['is_speed_outlier'], rows[5]['distance_band']) == (1, 1, 'Outlier')
# F
assert (rows[6]['valid'], rows[6]['rev'], rows[6]['pu'], rows[6]['do_'], rows[6]['quality_issue_count']) == (0, 1, 1, 0, 2)
assert (rows[6]['is_invalid_duration'], rows[6]['is_passenger_unknown'], rows[6]['passenger_group']) == (1, 1, 'Unknown')
assert pd.isna(rows[6]['is_speed_outlier'])

print('\nALL 6 SAMPLE TRIPS (A-F) PASSED!')
