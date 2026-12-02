-- Làm sạch, chuẩn hóa kiểu, khử trùng, gắn cờ chất lượng và tạo cột dẫn xuất (chuyển từ block clean_stage của main)
            WITH base AS (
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
                    strftime(tpep_pickup_datetime, '%A') AS day_of_week,
                    source_file AS source_file_id,
                    source_row_number,
                    ingested_at,
                    ROW_NUMBER() OVER (
                        PARTITION BY VendorID, tpep_pickup_datetime, tpep_dropoff_datetime,
                                     PULocationID, DOLocationID, fare_amount, total_amount
                        ORDER BY source_file ASC, source_row_number ASC
                    ) AS rn
                FROM {{ source('staging', 'yellow_trips') }}
            ),
            derived AS (
                SELECT
                    * EXCLUDE (rn),
                    CASE
                        WHEN duration_seconds > 0 THEN ROUND(trip_distance / (duration_seconds / 3600.0), 2)
                        ELSE NULL
                    END AS avg_speed_mph,
                    ROUND(
                        COALESCE(fare_amount, 0) + COALESCE(extra, 0) + COALESCE(mta_tax, 0)
                        + COALESCE(tip_amount, 0) + COALESCE(tolls_amount, 0)
                        + COALESCE(improvement_surcharge, 0) + COALESCE(congestion_surcharge, 0)
                        + COALESCE(airport_fee, 0) + COALESCE(cbd_congestion_fee, 0), 2
                    ) AS expected_total_amount
                FROM base
                WHERE rn = 1
                  AND trip_distance > 0
                  AND fare_amount >= 0
                  AND total_amount > 0
                  AND do_datetime >= pu_datetime
                  AND duration_seconds <= 86400
                  AND pu_datetime >= TIMESTAMP '2024-01-01 00:00:00'
                  AND pu_datetime < TIMESTAMP '2026-01-01 00:00:00'
            )
            SELECT
                *,
                CASE WHEN passenger_count IS NULL OR passenger_count = 0 THEN TRUE ELSE FALSE END AS is_missing_or_zero_pax,
                CASE WHEN payment_type = 0 THEN TRUE ELSE FALSE END AS is_flex_fare_missing_meta,
                CASE WHEN avg_speed_mph IS NULL OR avg_speed_mph > 80 THEN TRUE ELSE FALSE END AS is_speed_outlier,
                CASE WHEN duration_minutes > 180 THEN TRUE ELSE FALSE END AS is_duration_outlier,
                CASE WHEN ABS(total_amount - expected_total_amount) > 0.01 THEN TRUE ELSE FALSE END AS is_amount_mismatch,
                CASE
                    WHEN passenger_count IS NULL OR passenger_count <= 0 THEN 'Unknown / 0 Pax'
                    WHEN passenger_count = 1 THEN 'Solo (1 Pax)'
                    WHEN passenger_count = 2 THEN 'Couple (2 Pax)'
                    ELSE 'Group (3+ Pax)'
                END AS passenger_group,
                CASE
                    WHEN trip_distance <= 0 THEN 'Invalid / Zero'
                    WHEN rate_code_id IN (2, 3) THEN 'Airport Flat/Long'
                    WHEN trip_distance < 2 THEN 'Short (< 2 mi)'
                    WHEN trip_distance <= 5 THEN 'Medium (2 - 5 mi)'
                    WHEN trip_distance <= 15 THEN 'Long (5 - 15 mi)'
                    ELSE 'Extra Long (> 15 mi)'
                END AS distance_bucket,
                CASE
                    WHEN store_and_fwd_flag IN ('N', 'Y') THEN store_and_fwd_flag
                    ELSE 'U'
                END AS store_and_fwd_code
            FROM derived
