
    

    create  table
      "warehouse"."dds"."dim_time__dbt_tmp"
  
    
    as (
      WITH minute_spine AS (
    SELECT unnest(generate_series(0, 1439)) AS minute_of_day
)
SELECT
    minute_of_day AS time_key,
    (minute_of_day // 60)::INTEGER AS hour,
    (minute_of_day % 60)::INTEGER AS minute,
    printf('%02d:%02d', minute_of_day // 60, minute_of_day % 60) AS time_label,
    CASE
        WHEN (minute_of_day // 60) BETWEEN 6 AND 9 THEN 'Morning Rush'
        WHEN (minute_of_day // 60) BETWEEN 10 AND 15 THEN 'Midday'
        WHEN (minute_of_day // 60) BETWEEN 16 AND 19 THEN 'Evening Rush'
        WHEN (minute_of_day // 60) BETWEEN 20 AND 23 THEN 'Night'
        ELSE 'Late Night / Early Morning'
    END AS time_period
FROM minute_spine
    );
    
  