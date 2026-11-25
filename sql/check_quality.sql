SELECT count(*) AS n_staging FROM staging.yellow_trips;

SELECT source_file, count(*) AS n_rows FROM staging.yellow_trips GROUP BY 1 ORDER BY 1;

SELECT reject_reason, count(*) AS n_reject FROM audit.trip_reject GROUP BY 1 ORDER BY 1;

SELECT count(*) AS n_valid FROM dwh.fact_trip;

WITH flagged AS (
  SELECT
    tpep_pickup_datetime < TIMESTAMP '2024-01-01'
      OR tpep_pickup_datetime >= TIMESTAMP '2026-01-01'
      OR tpep_dropoff_datetime < tpep_pickup_datetime
      OR date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) > 86400 AS is_r1,
    trip_distance <= 0 OR fare_amount < 0 OR total_amount <= 0 AS is_r2
  FROM staging.yellow_trips
)
SELECT
  count(*) FILTER (WHERE is_r1) AS n_r1,
  count(*) FILTER (WHERE is_r2) AS n_r2,
  count(*) FILTER (WHERE is_r1 AND is_r2) AS n_overlap,
  count(*) FILTER (WHERE is_r1 OR is_r2) AS n_union
FROM flagged;

SELECT
  count(*) FILTER (WHERE payment_type = 0) AS n_flex,
  count(*) FILTER (WHERE payment_type = 1) AS n_card,
  count(*) FILTER (WHERE trip_distance > 100) AS n_distance_outlier,
  count(*) FILTER (WHERE abs(total_amount - component_sum_amount) > 0.01) AS n_inconsistent
FROM (
  SELECT *,
    coalesce(fare_amount, 0) + coalesce(extra, 0) + coalesce(mta_tax, 0)
      + coalesce(tip_amount, 0) + coalesce(tolls_amount, 0)
      + coalesce(improvement_surcharge, 0) + coalesce(congestion_surcharge, 0)
      + coalesce(airport_fee, 0) + coalesce(cbd_congestion_fee, 0) AS component_sum_amount
  FROM staging.yellow_trips
);
