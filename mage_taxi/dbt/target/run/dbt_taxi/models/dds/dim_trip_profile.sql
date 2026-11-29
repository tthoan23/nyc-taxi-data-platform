
    

    create  table
      "warehouse"."dds"."dim_trip_profile__dbt_tmp"
  
    
    as (
      WITH pax_groups AS (
    SELECT * FROM (VALUES
        (1, 'Unknown / 0 Pax'),
        (2, 'Solo (1 Pax)'),
        (3, 'Couple (2 Pax)'),
        (4, 'Group (3+ Pax)')
    ) AS t(pax_id, passenger_group)
),
dist_groups AS (
    SELECT * FROM (VALUES
        (1, 'Short (< 2 mi)'),
        (2, 'Medium (2 - 5 mi)'),
        (3, 'Long (5 - 15 mi)'),
        (4, 'Extra Long (> 15 mi)'),
        (5, 'Airport Flat/Long'),
        (6, 'Invalid / Zero')
    ) AS t(dist_id, distance_bucket)
),
flag_groups AS (
    SELECT * FROM (VALUES
        (1, 'N', 'Real-time Meter'),
        (2, 'Y', 'Store and Forward'),
        (3, 'U', 'Unknown Flag')
    ) AS t(flag_id, store_and_fwd_code, store_and_fwd_desc)
)
SELECT
    0 AS trip_profile_key,
    'Unknown' AS passenger_group,
    'Unknown' AS distance_bucket,
    'U' AS store_and_fwd_code,
    'Unknown Flag' AS store_and_fwd_desc
UNION ALL
SELECT
    ((p.pax_id - 1) * 18 + (d.dist_id - 1) * 3 + f.flag_id) AS trip_profile_key,
    p.passenger_group,
    d.distance_bucket,
    f.store_and_fwd_code,
    f.store_and_fwd_desc
FROM pax_groups p
CROSS JOIN dist_groups d
CROSS JOIN flag_groups f
    );
    
  