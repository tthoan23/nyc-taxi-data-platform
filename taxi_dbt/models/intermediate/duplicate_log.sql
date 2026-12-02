{{ config(schema='audit') }}

-- Bản ghi trùng khóa nghiệp vụ 7 cột (duplicate_rank > 1), không đưa vào bảng sạch
            WITH ranked AS (
                SELECT
                    source_file AS source_file_id, source_row_number, VendorID AS vendor_id,
                    tpep_pickup_datetime AS pu_datetime, tpep_dropoff_datetime AS do_datetime,
                    PULocationID AS pu_location_id, DOLocationID AS do_location_id,
                    fare_amount, total_amount,
                    ROW_NUMBER() OVER (
                        PARTITION BY VendorID, tpep_pickup_datetime, tpep_dropoff_datetime,
                                     PULocationID, DOLocationID, fare_amount, total_amount
                        ORDER BY source_file ASC, source_row_number ASC
                    ) AS duplicate_rank
                FROM {{ source('staging', 'yellow_trips') }}
            )
            SELECT *, CURRENT_TIMESTAMP AS logged_at
            FROM ranked
            WHERE duplicate_rank > 1
