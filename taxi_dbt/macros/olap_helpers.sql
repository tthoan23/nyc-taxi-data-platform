{# Schema olap (Topic 3, báo cáo mục 7.1 và A21). Bảng agg_* cho Power BI không có dòng tổng; cube_* có dòng tổng 'ALL'.
   Mọi measure là TỔNG tử số hoặc mẫu số; tỷ lệ tính ở BI (mục 6.5). Kiểu: số đếm BIGINT, tiền DECIMAL(18,2),
   để Power BI đọc được parquet (không dùng HUGEINT). #}

{# Khóa tháng: date_key của ngày 1 trong tháng, nối thẳng với dwh.dim_date.date_key #}
{% macro month_key(date_key) -%}
    (({{ date_key }} // 100) * 100 + 1)::integer
{%- endmacro %}

{# Khóa giờ: time_key của phút đầu giờ (minute_of_day = giờ × 60, time_key = minute_of_day + 1), nối với dwh.dim_time.time_key #}
{% macro hour_key(ts) -%}
    (hour({{ ts }}) * 60 + 1)::integer
{%- endmacro %}

{# Danh sách measure của agg_pickup_daily: cube_* cộng lại đúng các cột này #}
{% macro pickup_daily_measures() -%}
    {{ return({
        'counts': ['recorded_trip_count', 'valid_trip_count', 'revenue_eligible_count', 'pickup_eligible_count',
                   'passenger_eligible_count', 'speed_eligible_count', 'tip_eligible_count', 'pickup_mappable_count'],
        'money': ['revenue_amount', 'recorded_amount', 'negative_amount', 'tip_amount_sum', 'fare_sum_tip',
                  'revenue_fare_amount', 'revenue_extra_amount', 'revenue_mta_tax', 'revenue_tip_amount', 'revenue_tolls_amount',
                  'revenue_improvement_surcharge', 'revenue_congestion_surcharge', 'revenue_airport_fee',
                  'revenue_cbd_congestion_fee', 'revenue_residual'],
        'ints': ['passenger_sum', 'duration_sum'],
        'doubles': ['distance_sum', 'speed_sum', 'tip_pct_sum']
    }) }}
{%- endmacro %}

{# Tổng các measure của agg_pickup_daily, giữ kiểu như bảng nguồn #}
{% macro sum_pickup_daily_measures(prefix='') -%}
    {%- set m = pickup_daily_measures() -%}
    {%- set out = [] -%}
    {%- for c in m['counts'] + m['ints'] -%}{%- do out.append('sum(' ~ prefix ~ c ~ ')::bigint as ' ~ c) -%}{%- endfor -%}
    {%- for c in m['money'] -%}{%- do out.append('sum(' ~ prefix ~ c ~ ')::decimal(18,2) as ' ~ c) -%}{%- endfor -%}
    {%- for c in m['doubles'] -%}{%- do out.append('sum(' ~ prefix ~ c ~ ') as ' ~ c) -%}{%- endfor -%}
    {{ out | join(',\n    ') }}
{%- endmacro %}
