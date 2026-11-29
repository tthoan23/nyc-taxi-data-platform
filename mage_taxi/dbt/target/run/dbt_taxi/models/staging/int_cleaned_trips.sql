
  
  create view "warehouse"."stage"."int_cleaned_trips__dbt_tmp" as (
    WITH flagged_trips AS (
    SELECT
        *,
        CASE
            WHEN trip_distance <= 0 OR fare_amount < 0 OR total_amount <= 0 THEN TRUE
            ELSE FALSE
        END AS is_invalid_amount_or_dist,
        CASE
            WHEN do_datetime < pu_datetime
              OR duration_seconds > 86400
              OR pu_datetime < TIMESTAMP '2024-01-01 00:00:00'
              OR pu_datetime >= TIMESTAMP '2026-01-01 00:00:00' THEN TRUE
            ELSE FALSE
        END AS is_invalid_time,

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
    FROM "warehouse"."stage"."int_deduplicated_trips"
)
SELECT * EXCLUDE (is_invalid_amount_or_dist, is_invalid_time)
FROM flagged_trips
WHERE NOT is_invalid_amount_or_dist
  AND NOT is_invalid_time
  );
