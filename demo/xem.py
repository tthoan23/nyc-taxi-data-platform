# Nhận: kho demo sau mỗi lần chạy.
# Làm:  chỉ đọc, in LSET/CET, số dòng từng tháng qua các tầng, chuyến bị loại/gắn cờ và nhật ký batch.
# Trả:  5 bảng ngắn để vừa chiếu vừa giải thích.
import os
import duckdb

if not os.path.exists(os.environ['DUCKDB_PATH']):
    raise SystemExit('Kho demo đang trống: chưa chạy pipeline lần nào.')
con = duckdb.connect(os.environ['DUCKDB_PATH'], read_only=True)


def xem(tieu_de, sql):
    print(f'\n== {tieu_de}')
    df = con.execute(sql).df()
    print(df.to_string(index=False) if len(df) else '(không có dòng nào)')


xem('1. Mốc LSET / CET (etl.metadata)', 'select * from etl.metadata')
xem('2. Số dòng từng tháng: stage - trùng (TV01) - sai năm (TV03) = fact', """
    with s as (select source_file_id as thang, count(*) as stage,
                      count(*) filter (where year(tpep_pickup_datetime) not in (2024, 2025)) as tv03
               from stage.yellow_trip group by 1),
         d as (select source_file_id::integer as thang, count(*) as tv01 from audit.duplicate_log group by 1),
         f as (select source_file_id as thang, count(*) as fact, sum(valid_trip_count)::int as chuyen_hop_le,
                      sum(total_amount * revenue_eligible_count) as doanh_thu
               from dds.fact_taxi_trip group by 1)
    select thang, stage, coalesce(tv01, 0) as tv01, tv03, fact, chuyen_hop_le, doanh_thu
    from s left join d using (thang) left join f using (thang) order by 1""")
xem('3. Chuyến bị gắn cờ lỗi: vẫn giữ trong fact', """
    select source_file_id as thang, source_row_number as dong, trip_distance as dam, trip_duration_seconds as giay,
           passenger_count::integer as khach, fare_amount as cuoc, total_amount as tong,
           valid_trip_count as hop_le, revenue_eligible_count as tinh_dt, quality_issue_count as so_loi
    from dds.fact_taxi_trip where valid_trip_count = 0 or quality_issue_count > 0 order by 1, 2""")
xem('4. Nhật ký các lần chạy (audit.etl_batch)', """
    select b.batch_seq as lan, b.status, date_diff('second', b.started_at, b.ended_at) as giay,
           coalesce(string_agg(m.source_file_id::varchar, ', ' order by m.source_file_id), '(không có file)') as thang_da_nap
    from audit.etl_batch b left join audit.source_manifest m using (batch_id)
    group by all order by 1""")
xem('5. Kiểm thử dbt theo lần chạy (audit.test_log)', """
    select b.batch_seq as lan, count(*) filter (t.status = 'pass') as dat, count(*) filter (t.status <> 'pass') as loi
    from audit.test_log t join audit.etl_batch b using (batch_id) group by 1 order by 1""")
