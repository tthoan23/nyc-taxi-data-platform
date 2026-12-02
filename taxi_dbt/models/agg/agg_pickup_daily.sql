{{ config(materialized='table', schema='dwh', tags=['agg']) }}

-- A14, mục 7.1: ngày đón × zone đón × Vendor × Payment Type × Rate Code (BQ01-03, 07-11, 13).
-- Cột thành phần tiền chỉ cộng trên dòng Revenue Eligible nên cộng lại ≈ revenue_amount (lệch bằng tổng amount_residual, TV08).
select
    pickup_date_key,
    pickup_location_key,
    vendor_key,
    payment_type_key,
    rate_code_key,
    {{ agg_counts() }},
    {{ agg_numerators() }},
    sum(total_amount) filter (where total_amount < 0) as negative_amount,           -- TV05: báo cáo riêng
    sum(fare_amount * revenue_eligible_count) as revenue_fare_amount,               -- BQ10: thành phần tiền của doanh thu
    sum(extra_amount * revenue_eligible_count) as revenue_extra_amount,
    sum(mta_tax * revenue_eligible_count) as revenue_mta_tax,
    sum(tip_amount * revenue_eligible_count) as revenue_tip_amount,
    sum(tolls_amount * revenue_eligible_count) as revenue_tolls_amount,
    sum(improvement_surcharge * revenue_eligible_count) as revenue_improvement_surcharge,
    sum(congestion_surcharge * revenue_eligible_count) as revenue_congestion_surcharge,
    sum(airport_fee * revenue_eligible_count) as revenue_airport_fee,
    sum(cbd_congestion_fee * revenue_eligible_count) as revenue_cbd_congestion_fee
from {{ ref('fact_taxi_trip') }}
group by 1, 2, 3, 4, 5
