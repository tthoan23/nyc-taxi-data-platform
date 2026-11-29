
    

    create  table
      "warehouse"."dds"."dim_date__dbt_tmp"
  
    
    as (
      WITH date_spine AS (
    SELECT unnest(generate_series(DATE '2024-01-01', DATE '2025-12-31', INTERVAL 1 DAY))::DATE AS full_date
)
SELECT
    0 AS date_key,
    NULL::DATE AS full_date,
    0 AS year,
    0 AS quarter,
    0 AS month,
    0 AS day,
    0 AS day_of_week,
    'Unknown' AS day_name,
    FALSE AS is_weekend,
    FALSE AS is_holiday
UNION ALL
SELECT
    CAST(strftime(full_date, '%Y%m%d') AS INTEGER) AS date_key,
    full_date,
    EXTRACT(YEAR FROM full_date)::INTEGER AS year,
    EXTRACT(QUARTER FROM full_date)::INTEGER AS quarter,
    EXTRACT(MONTH FROM full_date)::INTEGER AS month,
    EXTRACT(DAY FROM full_date)::INTEGER AS day,
    EXTRACT(ISODOW FROM full_date)::INTEGER AS day_of_week,
    strftime(full_date, '%A') AS day_name,
    CASE WHEN EXTRACT(ISODOW FROM full_date) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend,
    CASE
        WHEN full_date IN (
            DATE '2024-01-01', DATE '2024-01-15', DATE '2024-02-19', DATE '2024-05-27',
            DATE '2024-06-19', DATE '2024-07-04', DATE '2024-09-02', DATE '2024-10-14',
            DATE '2024-11-11', DATE '2024-11-28', DATE '2024-12-25',
            DATE '2025-01-01', DATE '2025-01-20', DATE '2025-02-17', DATE '2025-05-26',
            DATE '2025-06-19', DATE '2025-07-04', DATE '2025-09-01', DATE '2025-10-13',
            DATE '2025-11-11', DATE '2025-11-27', DATE '2025-12-25'
        ) THEN TRUE
        ELSE FALSE
    END AS is_holiday
FROM date_spine
    );
    
  