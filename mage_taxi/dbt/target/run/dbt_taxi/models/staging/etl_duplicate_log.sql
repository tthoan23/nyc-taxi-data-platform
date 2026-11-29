
    

    create  table
      "warehouse"."etl"."duplicate_log__dbt_tmp"
  
    
    as (
      

WITH ranked_trips AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY
                vendor_id,
                pu_datetime,
                do_datetime,
                pu_location_id,
                do_location_id,
                fare_amount,
                total_amount
            ORDER BY
                source_file_id ASC,
                source_row_number ASC
        ) AS row_num
    FROM "warehouse"."stage"."stg_yellow_taxi_trip"
)
SELECT
    source_file_id,
    source_row_number,
    vendor_id,
    pu_datetime,
    do_datetime,
    pu_location_id,
    do_location_id,
    fare_amount,
    total_amount,
    row_num AS duplicate_rank,
    CURRENT_TIMESTAMP AS logged_at
FROM ranked_trips
WHERE row_num > 1
    );
    
  