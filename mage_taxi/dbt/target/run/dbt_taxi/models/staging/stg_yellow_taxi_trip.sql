
  
  create view "warehouse"."stage"."stg_yellow_taxi_trip__dbt_tmp" as (
    WITH source_data AS (
    SELECT * FROM "warehouse"."stage"."raw_yellow_taxi_trip"
)
SELECT
    CAST(VendorID AS INTEGER) AS vendor_id,
    CAST(tpep_pickup_datetime AS TIMESTAMP) AS pu_datetime,
    CAST(tpep_dropoff_datetime AS TIMESTAMP) AS do_datetime,
    CAST(passenger_count AS INTEGER) AS passenger_count,
    CAST(trip_distance AS DOUBLE) AS trip_distance,
    CAST(RatecodeID AS INTEGER) AS rate_code_id,
    UPPER(TRIM(store_and_fwd_flag)) AS store_and_fwd_flag,
    CAST(PULocationID AS INTEGER) AS pu_location_id,
    CAST(DOLocationID AS INTEGER) AS do_location_id,
    CAST(payment_type AS INTEGER) AS payment_type,
    CAST(fare_amount AS DOUBLE) AS fare_amount,
    CAST(extra AS DOUBLE) AS extra,
    CAST(mta_tax AS DOUBLE) AS mta_tax,
    CAST(tip_amount AS DOUBLE) AS tip_amount,
    CAST(tolls_amount AS DOUBLE) AS tolls_amount,
    CAST(improvement_surcharge AS DOUBLE) AS improvement_surcharge,
    CAST(congestion_surcharge AS DOUBLE) AS congestion_surcharge,
    CAST(airport_fee AS DOUBLE) AS airport_fee,
    COALESCE(CAST(cbd_congestion_fee AS DOUBLE), 0.0) AS cbd_congestion_fee,
    CAST(total_amount AS DOUBLE) AS total_amount,

    (epoch(tpep_dropoff_datetime) - epoch(tpep_pickup_datetime)) AS duration_seconds,
    ROUND((epoch(tpep_dropoff_datetime) - epoch(tpep_pickup_datetime)) / 60.0, 2) AS duration_minutes,
    CASE
        WHEN (epoch(tpep_dropoff_datetime) - epoch(tpep_pickup_datetime)) > 0
            THEN ROUND(trip_distance / ((epoch(tpep_dropoff_datetime) - epoch(tpep_pickup_datetime)) / 3600.0), 2)
        ELSE NULL
    END AS avg_speed_mph,
    ROUND(
        COALESCE(fare_amount, 0)
        + COALESCE(extra, 0)
        + COALESCE(mta_tax, 0)
        + COALESCE(tip_amount, 0)
        + COALESCE(tolls_amount, 0)
        + COALESCE(improvement_surcharge, 0)
        + COALESCE(congestion_surcharge, 0)
        + COALESCE(airport_fee, 0)
        + COALESCE(cbd_congestion_fee, 0),
        2
    ) AS expected_total_amount,

    source_file_id,
    source_row_number,
    ingested_at
FROM source_data
  );
