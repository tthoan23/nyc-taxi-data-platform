{{ config(materialized='table', schema='dwh', tags=['agg']) }}

-- A14, mục 7.1: tháng đón × Rate Code × Trip Profile (BQ05, BQ08).
select
    {{ month_key('pickup_date_key') }} as month_date_key,
    rate_code_key,
    trip_profile_key,
    {{ agg_counts() }},
    {{ agg_numerators() }}
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3
