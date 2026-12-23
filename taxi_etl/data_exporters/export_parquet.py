# Nhận: tín hiệu hoàn tất từ block dbt cube_taxi_trip.
# Làm:  xuất olap.cube_taxi_trip, 8 bảng dimension và 6 bảng tổng hợp nhỏ (BQ01/02/04/05/06/12/13/14) ra Parquet nén ZSTD cho Power BI.
# Trả:  danh sách file Parquet đã xuất kèm số dòng.
import os
import duckdb

if 'data_exporter' not in globals():
    from mage_ai.data_preparation.decorators import data_exporter

TABLES = [
    ('olap', 'cube_taxi_trip'), ('dds', 'dim_date'), ('dds', 'dim_time'),
    ('dds', 'dim_location'), ('dds', 'dim_location_geometry'), ('dds', 'dim_vendor'),
    ('dds', 'dim_rate_code'), ('dds', 'dim_payment_type'), ('dds', 'dim_trip_profile'),
]

PBI_QUERIES = {
    # BQ01, BQ02: mỗi dòng là một ngày x giờ đón x borough đón x vendor
    'pbi_daily': """
        select d.full_date, t.hour_number, l.borough_name, v.vendor_label,
               sum(f.recorded_trip_count) as recorded_trip_count,
               sum(f.valid_trip_count) as valid_trip_count,
               sum(f.passenger_eligible_count) as passenger_eligible_count,
               sum(coalesce(f.passenger_count, 0) * f.passenger_eligible_count) as passenger_sum,
               sum(f.revenue_eligible_count) as revenue_eligible_count,
               round(sum(f.total_amount * f.revenue_eligible_count), 2) as revenue_amount
        from dds.fact_taxi_trip f
        join dds.dim_date d on d.date_key = f.pickup_date_key
        join dds.dim_time t on t.time_key = f.pickup_time_key
        join dds.dim_location l on l.location_key = f.pickup_location_key
        join dds.dim_vendor v on v.vendor_key = f.vendor_key
        group by 1,2,3,4
    """,
    'pbi_hourly': """
        select 'Pickup' as event_type, d.calendar_year, d.month_number, d.day_of_week_number, d.day_of_week_name,
               t.time_period, t.hour_number, l.borough_name,
               sum(f.pickup_eligible_count) as event_count,
               sum(f.revenue_eligible_count) as revenue_eligible_count,
               round(sum(f.total_amount * f.revenue_eligible_count), 2) as revenue_amount
        from dds.fact_taxi_trip f
        join dds.dim_date d on d.date_key = f.pickup_date_key
        join dds.dim_time t on t.time_key = f.pickup_time_key
        join dds.dim_location l on l.location_key = f.pickup_location_key
        group by 1,2,3,4,5,6,7,8
        union all
        select 'Drop-off', d.calendar_year, d.month_number, d.day_of_week_number, d.day_of_week_name,
               t.time_period, t.hour_number, l.borough_name,
               sum(f.dropoff_eligible_count), 0::bigint, 0.00::decimal(18,2)
        from dds.fact_taxi_trip f
        join dds.dim_date d on d.date_key = f.dropoff_date_key
        join dds.dim_time t on t.time_key = f.dropoff_time_key
        join dds.dim_location l on l.location_key = f.dropoff_location_key
        where f.dropoff_eligible_count = 1
        group by 1,2,3,4,5,6,7,8
    """,
    'pbi_trip_profile': """
        select d.calendar_year, f.trip_profile_key, f.rate_code_key,
               sum(f.valid_trip_count) as valid_trip_count,
               sum(coalesce(f.passenger_count, 0) * f.passenger_eligible_count) as passenger_sum,
               round(sum(coalesce(f.trip_distance, 0) * f.valid_trip_count), 2) as distance_sum
        from dds.fact_taxi_trip f
        join dds.dim_date d on d.date_key = f.pickup_date_key
        where f.valid_trip_count = 1
        group by 1,2,3
    """,
    'pbi_od_routes': """
        select d.calendar_year, f.pickup_location_key, f.dropoff_location_key,
               sum(f.valid_trip_count) as valid_trip_count,
               sum(f.revenue_eligible_count) as revenue_eligible_count,
               round(sum(f.total_amount * f.revenue_eligible_count), 2) as revenue_amount
        from dds.fact_taxi_trip f
        join dds.dim_date d on d.date_key = f.pickup_date_key
        where f.valid_trip_count = 1
        group by 1,2,3
    """,
    'pbi_zone_map': """
        with pu as (
            select d.calendar_year, f.pickup_location_key as location_key,
                   sum(f.pickup_eligible_count) as pickup_count,
                   sum(f.revenue_eligible_count) as revenue_eligible_count,
                   round(sum(f.total_amount * f.revenue_eligible_count), 2) as revenue_amount
            from dds.fact_taxi_trip f join dds.dim_date d on d.date_key = f.pickup_date_key
            group by 1,2
        ), do_ as (
            select d.calendar_year, f.dropoff_location_key as location_key,
                   sum(f.dropoff_eligible_count) as dropoff_count
            from dds.fact_taxi_trip f join dds.dim_date d on d.date_key = f.dropoff_date_key
            where f.dropoff_eligible_count = 1
            group by 1,2
        )
        select coalesce(pu.calendar_year, do_.calendar_year) as calendar_year,
               coalesce(pu.location_key, do_.location_key) as location_key,
               coalesce(pu.pickup_count, 0) as pickup_count,
               coalesce(do_.dropoff_count, 0) as dropoff_count,
               coalesce(pu.revenue_eligible_count, 0) as revenue_eligible_count,
               coalesce(pu.revenue_amount, 0.00) as revenue_amount
        from pu full outer join do_ using (calendar_year, location_key)
    """,
    # BQ14: lý do chuyến không hợp lệ. Một chuyến có thể dính nhiều lý do nên không cộng các lý do lại.
    'pbi_invalid_reason': """
        with dem as (
            select d.calendar_year, d.month_number, l.borough_name, v.vendor_label,
                   count(*) filter (f.fare_amount < 0 or f.total_amount <= 0) as invalid_amount,
                   count(*) filter (f.trip_distance <= 0) as no_distance,
                   count(*) filter (f.trip_duration_seconds <= 0 or f.trip_duration_seconds > 86400) as invalid_duration,
                   count(*) filter (f.trip_distance > 100) as too_far
            from dds.fact_taxi_trip f
            join dds.dim_date d on d.date_key = f.pickup_date_key
            join dds.dim_location l on l.location_key = f.pickup_location_key
            join dds.dim_vendor v on v.vendor_key = f.vendor_key
            where f.valid_trip_count = 0
            group by 1,2,3,4
        )
        select * from (unpivot dem on invalid_amount, no_distance, invalid_duration, too_far
                       into name invalid_reason value trip_count)
        where trip_count > 0
    """,
}


@data_exporter
def export_data(*args, **kwargs):
    out_dir = '/home/src/data/export_parquet'
    os.makedirs(out_dir, exist_ok=True)
    con = duckdb.connect(
        os.getenv('DUCKDB_PATH', '/home/src/warehouse/taxi_t3.duckdb'),
        config={'temp_directory': os.getenv('DUCKDB_TEMP_DIR', '/home/src/tmp')},
    )
    exported = {}
    try:
        for schema, table in TABLES:
            out_path = os.path.join(out_dir, f'{table}.parquet')
            con.execute(f"copy (select * from {schema}.{table}) to '{out_path}' (format parquet, compression zstd)")
            exported[table] = con.execute(f'select count(*) from {schema}.{table}').fetchall()[0][0]
        for name, sql in PBI_QUERIES.items():
            out_path = os.path.join(out_dir, f'{name}.parquet')
            con.execute(f"copy ({sql}) to '{out_path}' (format parquet, compression zstd)")
            exported[name] = con.execute(f"select count(*) from read_parquet('{out_path}')").fetchall()[0][0]
    finally:
        con.close()
    return exported
