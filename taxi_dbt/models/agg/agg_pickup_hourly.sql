{{ config(materialized='table', schema='dwh', tags=['agg']) }}

-- A14, mục 7.1: ngày đón × giờ đón × zone đón × Vendor (BQ02 theo giờ, BQ04, BQ13).
select
    pickup_date_key,
    hour(pickup_ts)::tinyint as pickup_hour,
    pickup_location_key,
    vendor_key,
    {{ agg_counts() }},
    {{ agg_numerators() }}
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3, 4
