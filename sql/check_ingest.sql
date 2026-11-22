-- 1. Số dòng theo file
select source_file, count(*) as n_rows from staging.yellow_trips group by 1 order by 1;
-- 2. Số dòng theo năm
select substr(source_file, 17, 4) as year, count(*) as n_rows from staging.yellow_trips group by 1 order by 1;
-- 3. Tổng
select count(*) as total_rows from staging.yellow_trips;
-- 4. Lookup
select count(*) as lookup_rows from staging.taxi_zone_lookup;
-- 5. Chuỗi N/A phải còn là chữ (thường là LocationID 264 và 265)
select LocationID, Borough, Zone, service_zone from staging.taxi_zone_lookup
where 'N/A' in (Borough, Zone, service_zone) order by 1;
-- 6. Cột cbd_congestion_fee tồn tại và 2024 toàn NULL
select
  (select count(*) from information_schema.columns
    where table_schema = 'staging' and table_name = 'yellow_trips'
      and column_name = 'cbd_congestion_fee') as co_cot,
  count(*) filter (where cbd_congestion_fee is not null) as cbd_khac_null_2024
from staging.yellow_trips where source_file like '%2024-%';
-- 7. Manifest khớp staging (không được ra dòng nào)
select m.source_file, m.row_count, s.n
from audit.source_manifest m
join (select source_file, source_batch_id, count(*) as n
      from staging.yellow_trips group by 1, 2) s
  on s.source_file = m.source_file and s.source_batch_id = m.batch_id
where m.row_count <> s.n;
-- 8. Từng lần chạy: file nào được nạp (SUCCESS), file nào bỏ qua (SKIPPED)
select b.batch_seq, b.batch_type, b.status as batch_status, s.status as step_status, count(*) as n_steps
from audit.etl_step_log s
join audit.etl_run r using (run_id)
join audit.etl_batch b on b.batch_id = r.batch_id
where s.step = 'ingest'
group by 1, 2, 3, 4 order by 1, 4;
-- 9. Mốc nạp tăng dần hiện tại
select source_name, lset, cet, last_batch_id from audit.etl_metadata order by 1;
-- 10. Profile khớp staging (không được ra dòng nào)
select p.source_file, p.n_rows, s.n
from audit.data_profile p
join (select source_file, source_batch_id, count(*) as n
      from staging.yellow_trips group by 1, 2) s
  on s.source_file = p.source_file and s.source_batch_id = p.batch_id
where p.n_rows <> s.n;
-- 11. Khảo sát từng file (đối chiếu với báo cáo profiling, không có con số cố định)
select batch_id, source_file, n_rows, min_pickup, max_pickup, n_pickup_out_of_month,
       n_dropoff_before_pickup, n_null_location, n_nonpositive_distance, n_negative_fare, n_negative_total
from audit.data_profile order by source_file, batch_id;
-- 12. So số dòng từng file với báo cáo profiling (không được ra dòng nào)
with expected(source_file, n) as (values
 ('yellow_tripdata_2024-01.parquet', 2964624), ('yellow_tripdata_2024-02.parquet', 3007526),
 ('yellow_tripdata_2024-03.parquet', 3582628), ('yellow_tripdata_2024-04.parquet', 3514289),
 ('yellow_tripdata_2024-05.parquet', 3723833), ('yellow_tripdata_2024-06.parquet', 3539193),
 ('yellow_tripdata_2024-07.parquet', 3076903), ('yellow_tripdata_2024-08.parquet', 2979183),
 ('yellow_tripdata_2024-09.parquet', 3633030), ('yellow_tripdata_2024-10.parquet', 3833771),
 ('yellow_tripdata_2024-11.parquet', 3646369), ('yellow_tripdata_2024-12.parquet', 3668371),
 ('yellow_tripdata_2025-01.parquet', 3475226), ('yellow_tripdata_2025-02.parquet', 3577543),
 ('yellow_tripdata_2025-03.parquet', 4145257), ('yellow_tripdata_2025-04.parquet', 3970553),
 ('yellow_tripdata_2025-05.parquet', 4591845), ('yellow_tripdata_2025-06.parquet', 4322960),
 ('yellow_tripdata_2025-07.parquet', 3898963), ('yellow_tripdata_2025-08.parquet', 3574091),
 ('yellow_tripdata_2025-09.parquet', 4251015), ('yellow_tripdata_2025-10.parquet', 4428699),
 ('yellow_tripdata_2025-11.parquet', 4181444), ('yellow_tripdata_2025-12.parquet', 4305006))
select e.source_file, e.n as expected, s.n as actual
from expected e
left join (select source_file, count(*) as n from staging.yellow_trips group by 1) s using (source_file)
where s.n is distinct from e.n
  and e.source_file in (select source_file from staging.yellow_trips);