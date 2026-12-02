{# Bảng tổng hợp (GĐ5, báo cáo mục 7.1, A21). Chỉ lưu tổng của cột đếm 0/1 và tổng tử số, mẫu số của KPI (mục 6.5);
   không lưu tỷ lệ hay trung bình. Mọi tổng nhân với cột đếm của tập tương ứng (mục 4.6). #}

{# Số dòng của từng tập (mục 4.6) #}
{% macro agg_counts() -%}
    sum(recorded_trip_count)::bigint as recorded_trip_count,
    sum(valid_trip_count)::bigint as valid_trip_count,
    sum(revenue_eligible_count)::bigint as revenue_eligible_count,
    sum(passenger_eligible_count)::bigint as passenger_eligible_count,
    sum(speed_eligible_count)::bigint as speed_eligible_count,
    sum(tip_eligible_count)::bigint as tip_eligible_count,
    sum(pickup_eligible_count)::bigint as pickup_eligible_count,
    sum(dropoff_eligible_count)::bigint as dropoff_eligible_count
{%- endmacro %}

{# Tử số của KPI mục 6.5; chia cho cột đếm tương ứng ở BI #}
{% macro agg_numerators() -%}
    sum(total_amount) as recorded_amount,                                           -- Tổng tiền ghi nhận (gồm số âm)
    sum(total_amount * revenue_eligible_count) as revenue_amount,                   -- Doanh thu (TV05, TV06, TV07)
    sum(passenger_count * passenger_eligible_count)::bigint as passenger_sum,       -- Số hành khách (TV12)
    sum(trip_distance * valid_trip_count) as distance_valid_sum,                    -- Quãng đường trung bình (TV09)
    sum(trip_duration_seconds * valid_trip_count)::bigint as duration_valid_seconds_sum,   -- Thời lượng trung bình (TV10)
    sum(trip_speed_mph * speed_eligible_count) as speed_sum,                        -- Tốc độ trung bình (TV10)
    sum(tip_percentage * tip_eligible_count) as tip_percentage_sum,                 -- Tip trung bình % (TV11, A15)
    sum(tip_amount * tip_eligible_count) as tip_amount_tip_sum,                     -- Chỉ số phụ tip: tử số; mẫu số là fare_amount_tip_sum
    sum(fare_amount * tip_eligible_count) as fare_amount_tip_sum
{%- endmacro %}

{# Khóa tháng: ngày đầu tháng, nối được với dwh.dim_date.date_key #}
{% macro month_key(date_key) -%}
    (({{ date_key }} // 100) * 100 + 1)::integer
{%- endmacro %}
