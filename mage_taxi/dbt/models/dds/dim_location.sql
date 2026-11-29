SELECT
    0 AS location_key,
    0 AS location_id,
    'Unknown' AS borough,
    'Unknown' AS zone,
    'Unknown' AS service_zone
UNION ALL
SELECT
    CAST(LocationID AS INTEGER) AS location_key,
    CAST(LocationID AS INTEGER) AS location_id,
    Borough AS borough,
    Zone AS zone,
    service_zone
FROM {{ source('stage', 'raw_taxi_zone_lookup') }}
