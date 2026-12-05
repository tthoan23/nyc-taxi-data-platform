# Nhận: tóm tắt batch (batch_id, file_ids) từ duckdbloader.
# Làm:  lọc stage.yellow_trip theo file của lần chạy này, khử trùng (TV01/TV02), chuẩn hóa (TV03) và áp cờ + cột đếm + Trip Profile vào stage.clean_trip.
# Trả:  tóm tắt số dòng sạch và số dòng trùng đã ghi vào audit.duplicate_log.
import os, duckdb

if 'transformer' not in globals():
    from mage_ai.data_preparation.decorators import transformer

# Bước 1: Khử trùng trong từng file (TV01: trùng toàn bộ -> giữ 1 dòng, ghi phần dư vào duplicate_log; TV02: trùng 7 cột -> gắn cờ).
SQL_STEP1_DEDUP = """
create or replace temp table _step1_ranked as
with hashed as (
    select *,
        md5(cast(source_file_id as varchar) || ':' || cast(source_row_number as varchar)) as trip_key,
        md5(concat_ws('|',
            coalesce(cast(VendorID as varchar),'<N>'), coalesce(cast(tpep_pickup_datetime as varchar),'<N>'),
            coalesce(cast(tpep_dropoff_datetime as varchar),'<N>'), coalesce(cast(passenger_count as varchar),'<N>'),
            coalesce(cast(trip_distance as varchar),'<N>'), coalesce(cast(RatecodeID as varchar),'<N>'),
            coalesce(store_and_fwd_flag,'<N>'), coalesce(cast(PULocationID as varchar),'<N>'),
            coalesce(cast(DOLocationID as varchar),'<N>'), coalesce(cast(payment_type as varchar),'<N>'),
            coalesce(cast(fare_amount as varchar),'<N>'), coalesce(cast(extra as varchar),'<N>'),
            coalesce(cast(mta_tax as varchar),'<N>'), coalesce(cast(tip_amount as varchar),'<N>'),
            coalesce(cast(tolls_amount as varchar),'<N>'), coalesce(cast(improvement_surcharge as varchar),'<N>'),
            coalesce(cast(total_amount as varchar),'<N>'), coalesce(cast(congestion_surcharge as varchar),'<N>'),
            coalesce(cast(Airport_fee as varchar),'<N>'), coalesce(cast(cbd_congestion_fee as varchar),'<N>')
        )) as record_hash
    from stage.yellow_trip where source_file_id in ({file_ids})
)
select *,
    row_number() over (partition by source_file_id, record_hash order by source_row_number) as dup_rank,
    first_value(source_row_number) over (partition by source_file_id, record_hash order by source_row_number) as kept_row_number
from hashed;

delete from audit.duplicate_log where source_file_id in ({file_ids_str});
insert into audit.duplicate_log (trip_key, source_file_id, source_row_number, record_hash, source_batch_id, kept_source_file_id, kept_source_row_number, rule_code, rule_version)
select trip_key, cast(source_file_id as varchar), source_row_number, record_hash, source_batch_id,
    cast(source_file_id as varchar), kept_row_number, 'TV01', 1
from _step1_ranked
where dup_rank > 1 and tpep_pickup_datetime >= timestamp '2024-01-01' and tpep_pickup_datetime < timestamp '2026-01-01';

create or replace temp table _step1_dedup as
select *,
    case when count(*) over (partition by source_file_id, VendorID, tpep_pickup_datetime, tpep_dropoff_datetime, PULocationID, DOLocationID, fare_amount, total_amount) > 1
         then 1 else 0 end as is_suspected_duplicate  -- TV02
from _step1_ranked where dup_rank = 1;
"""

# Bước 2: Chuẩn hóa — lọc giờ đón 2024-2025 (TV03), đổi tên/kiểu, tính thời lượng, tốc độ, tip %, tổng thành phần và phần lệch.
SQL_STEP2_STANDARDIZE = """
create or replace temp table _step2_std as
with base as (
    select
        trip_key, source_file_id, source_row_number, record_hash, source_batch_id, is_suspected_duplicate,
        VendorID as vendor_id, tpep_pickup_datetime as pickup_ts, tpep_dropoff_datetime as dropoff_ts,
        PULocationID as pickup_location_id, DOLocationID as dropoff_location_id,
        RatecodeID as rate_code_id, payment_type, passenger_count, trip_distance, store_and_fwd_flag,
        cast(fare_amount as decimal(18,2)) as fare_amount, cast(extra as decimal(18,2)) as extra_amount,
        cast(mta_tax as decimal(18,2)) as mta_tax, cast(tip_amount as decimal(18,2)) as tip_amount,
        cast(tolls_amount as decimal(18,2)) as tolls_amount, cast(improvement_surcharge as decimal(18,2)) as improvement_surcharge,
        cast(congestion_surcharge as decimal(18,2)) as congestion_surcharge, cast(Airport_fee as decimal(18,2)) as airport_fee,
        cast(cbd_congestion_fee as decimal(18,2)) as cbd_congestion_fee, cast(total_amount as decimal(18,2)) as total_amount,
        date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) as trip_duration_seconds
    from _step1_dedup
    where tpep_pickup_datetime >= timestamp '2024-01-01 00:00:00'
      and tpep_pickup_datetime <  timestamp '2026-01-01 00:00:00'  -- TV03
)
select *,
    case when trip_duration_seconds between 60 and 86400 and trip_distance >= 0.1
         then round(3600.0 * trip_distance / trip_duration_seconds, 2) else null end as trip_speed_mph,  -- TV10
    case when payment_type = 1 and fare_amount >= 3 and tip_amount >= 0
         then round(100.0 * tip_amount / fare_amount, 2) else null end as tip_percentage,                 -- TV11
    cast(coalesce(fare_amount,0) + coalesce(extra_amount,0) + coalesce(mta_tax,0) + coalesce(tip_amount,0)
       + coalesce(tolls_amount,0) + coalesce(improvement_surcharge,0) + coalesce(congestion_surcharge,0)
       + coalesce(airport_fee,0) + coalesce(cbd_congestion_fee,0) as decimal(18,2)) as known_component_sum,  -- TV08
    cast(total_amount - (coalesce(fare_amount,0) + coalesce(extra_amount,0) + coalesce(mta_tax,0) + coalesce(tip_amount,0)
       + coalesce(tolls_amount,0) + coalesce(improvement_surcharge,0) + coalesce(congestion_surcharge,0)
       + coalesce(airport_fee,0) + coalesce(cbd_congestion_fee,0)) as decimal(18,2)) as amount_residual      -- TV08
from base;
"""

# Bước 3: Áp quy tắc nghiệp vụ — 4 cờ mô tả, 9 cờ lỗi, quality_issue_count, 8 cột đếm 0/1 và 3 nhóm Trip Profile.
SQL_STEP3_RULES = """
create or replace table stage.clean_trip as
with flags as (
    select *,
        case when payment_type = 0 then 1 else 0 end as is_flex_fare,                                        -- TV13
        case when pickup_ts >= timestamp '2025-01-05 00:00:00' then 1 else 0 end as is_cbd_applicable,       -- TV17
        case when pickup_location_id is null then null when pickup_location_id between 1 and 263 then 1 else 0 end as is_pickup_mappable,   -- TV15
        case when dropoff_location_id is null then null when dropoff_location_id between 1 and 263 then 1 else 0 end as is_dropoff_mappable, -- TV15
        case when fare_amount is null then null when fare_amount < 0 then 1 else 0 end as is_negative_fare,  -- TV05
        case when total_amount is null then null when total_amount < 0 then 1 else 0 end as is_negative_total, -- TV05
        case when pickup_ts is null or dropoff_ts is null then null
             when trip_duration_seconds <= 0 or trip_duration_seconds > 86400 then 1 else 0 end as is_invalid_duration, -- TV10
        case when trip_distance is null then null when trip_distance > 100 then 1 else 0 end as is_distance_outlier,    -- TV09
        case when trip_speed_mph is null then null when trip_speed_mph > 80 then 1 else 0 end as is_speed_outlier,      -- TV10
        case when passenger_count is null or passenger_count <= 0 or passenger_count > 6 then 1 else 0 end as is_passenger_unknown, -- TV12
        case when extra_amount is null or mta_tax is null or tolls_amount is null or improvement_surcharge is null
               or congestion_surcharge is null or airport_fee is null
               or (pickup_ts >= timestamp '2025-01-05 00:00:00' and cbd_congestion_fee is null)
             then 1 else 0 end as is_fee_component_missing,                                                  -- TV13
        case when trip_duration_seconds > 0 and trip_duration_seconds <= 86400
              and trip_distance > 0 and trip_distance <= 100 and fare_amount >= 0 and total_amount > 0
             then 1 else 0 end as valid_trip_count                                                           -- TV04, TV09
    from _step2_std
),
scored as (
    select *,
        case when total_amount is null or fare_amount is null or tip_amount is null or is_fee_component_missing = 1 then null
             when abs(amount_residual) > 0.01 then 1 else 0 end as is_total_inconsistent                     -- TV08
    from flags
)
select *,
    coalesce(is_negative_fare,0) + coalesce(is_negative_total,0) + coalesce(is_invalid_duration,0)
  + coalesce(is_distance_outlier,0) + coalesce(is_speed_outlier,0) + coalesce(is_passenger_unknown,0)
  + coalesce(is_total_inconsistent,0) + coalesce(is_fee_component_missing,0) + coalesce(is_suspected_duplicate,0) as quality_issue_count, -- TV16
    1 as recorded_trip_count,                                                                                -- TV04
    case when total_amount > 0 and total_amount <= 1000 and fare_amount >= 0 and fare_amount <= 1000
          and coalesce(payment_type, -1) not in (3, 4) then 1 else 0 end as revenue_eligible_count,          -- TV05, TV06, TV07
    case when valid_trip_count = 1 and passenger_count between 1 and 6 then 1 else 0 end as passenger_eligible_count, -- TV12
    case when valid_trip_count = 1 and trip_speed_mph is not null and trip_speed_mph <= 80 then 1 else 0 end as speed_eligible_count, -- TV10
    case when valid_trip_count = 1 and payment_type = 1 and fare_amount >= 3 and tip_amount >= 0 then 1 else 0 end as tip_eligible_count, -- TV11
    1 as pickup_eligible_count,                                                                              -- TV04
    case when dropoff_ts > pickup_ts then 1 else 0 end as dropoff_eligible_count,                            -- TV10
    case when passenger_count = 1 then 'Solo' when passenger_count between 2 and 4 then 'Small Group'
         when passenger_count between 5 and 6 then 'Large Group' else 'Unknown' end as passenger_group,      -- TV12
    case when trip_distance > 100 then 'Outlier' when trip_distance >= 10 then 'Very Long'
         when trip_distance >= 5 then 'Long' when trip_distance >= 2 then 'Medium'
         when trip_distance > 0 then 'Short' else 'Invalid' end as distance_band,                            -- TV09
    case when store_and_fwd_flag in ('Y', 'N') then store_and_fwd_flag else 'Unknown' end as store_and_fwd_group
from scored;
"""


def run_clean_sql(con, file_ids):
    ids_sql = ', '.join(str(int(x)) for x in file_ids) if file_ids else '-1'
    ids_str = ', '.join(f"'{int(x)}'" for x in file_ids) if file_ids else "'-1'"
    con.execute(SQL_STEP1_DEDUP.format(file_ids=ids_sql, file_ids_str=ids_str))
    con.execute(SQL_STEP2_STANDARDIZE)
    con.execute(SQL_STEP3_RULES)


@transformer
def transform(load_summary, *args, **kwargs):
    con = duckdb.connect(os.getenv('DUCKDB_PATH', '/home/src/warehouse/taxi_t3.duckdb'))
    try:
        con.execute(f"set memory_limit = '{os.getenv('DUCKDB_MEMORY_LIMIT', '2GB')}'")
        con.execute(f"set threads = {os.getenv('DUCKDB_THREADS', '2')}")
        con.execute(f"set temp_directory = '{os.getenv('DUCKDB_TEMP_DIR', '/home/src/tmp')}'")
        file_ids = load_summary.get('file_ids', [])
        run_clean_sql(con, file_ids)
        n_clean = con.execute('select count(*) from stage.clean_trip').fetchall()[0][0]
        n_dup = con.execute('select count(*) from audit.duplicate_log').fetchall()[0][0]
    finally:
        con.close()
    return {'batch_id': load_summary['batch_id'], 'file_ids': file_ids, 'clean_rows': n_clean, 'duplicate_rows': n_dup}
