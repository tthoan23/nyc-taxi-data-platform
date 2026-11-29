
    

    create  table
      "warehouse"."dds"."fact_taxi_trip__dbt_tmp"
  
    
    as (
      WITH trips AS (
    SELECT * FROM "warehouse"."stage"."clean_yellow_taxi_trip"
)
SELECT
    md5(t.source_file_id || '-' || CAST(t.source_row_number AS VARCHAR)) AS trip_key,

    COALESCE(v.vendor_key, 0) AS vendor_key,
    COALESCE(rc.rate_code_key, 0) AS rate_code_key,
    COALESCE(pt.payment_type_key, 0) AS payment_type_key,
    COALESCE(pul.location_key, 0) AS pu_location_key,
    COALESCE(dol.location_key, 0) AS do_location_key,
    COALESCE(pud.date_key, 0) AS pu_date_key,
    COALESCE(dod.date_key, 0) AS do_date_key,
    COALESCE(put.time_key, 0) AS pu_time_key,
    COALESCE(dot.time_key, 0) AS do_time_key,
    COALESCE(tp.trip_profile_key, 0) AS trip_profile_key,

    t.pu_datetime,
    t.do_datetime,
    t.day_of_week,

    t.passenger_count,
    t.trip_distance,
    t.duration_minutes,
    t.avg_speed_mph,
    t.fare_amount,
    t.extra,
    t.mta_tax,
    t.tip_amount,
    t.tolls_amount,
    t.improvement_surcharge,
    t.congestion_surcharge,
    t.airport_fee,
    t.cbd_congestion_fee,
    t.total_amount,
    t.expected_total_amount,

    t.is_missing_or_zero_pax,
    t.is_flex_fare_missing_meta,
    t.is_speed_outlier,
    t.is_duration_outlier,
    t.is_amount_mismatch,

    t.source_file_id,
    t.source_row_number
FROM trips t
LEFT JOIN "warehouse"."dds"."dim_vendor" v
    ON COALESCE(t.vendor_id, -1) = v.vendor_id
LEFT JOIN "warehouse"."dds"."dim_rate_code" rc
    ON COALESCE(t.rate_code_id, -1) = rc.rate_code_id
LEFT JOIN "warehouse"."dds"."dim_payment_type" pt
    ON COALESCE(t.payment_type, -1) = pt.payment_type_id
LEFT JOIN "warehouse"."dds"."dim_location" pul
    ON COALESCE(t.pu_location_id, 0) = pul.location_id
LEFT JOIN "warehouse"."dds"."dim_location" dol
    ON COALESCE(t.do_location_id, 0) = dol.location_id
LEFT JOIN "warehouse"."dds"."dim_date" pud
    ON CAST(strftime(t.pu_datetime, '%Y%m%d') AS INTEGER) = pud.date_key
LEFT JOIN "warehouse"."dds"."dim_date" dod
    ON CAST(strftime(t.do_datetime, '%Y%m%d') AS INTEGER) = dod.date_key
LEFT JOIN "warehouse"."dds"."dim_time" put
    ON (EXTRACT(HOUR FROM t.pu_datetime)::INTEGER * 60 + EXTRACT(MINUTE FROM t.pu_datetime)::INTEGER) = put.time_key
LEFT JOIN "warehouse"."dds"."dim_time" dot
    ON (EXTRACT(HOUR FROM t.do_datetime)::INTEGER * 60 + EXTRACT(MINUTE FROM t.do_datetime)::INTEGER) = dot.time_key
LEFT JOIN "warehouse"."dds"."dim_trip_profile" tp
    ON t.passenger_group = tp.passenger_group
   AND t.distance_bucket = tp.distance_bucket
   AND t.store_and_fwd_code = tp.store_and_fwd_code
    );
    
  