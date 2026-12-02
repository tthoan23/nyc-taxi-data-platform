{# trip_key tất định (mục 4.4): cùng file và cùng số dòng thì luôn ra cùng khóa, chạy lại không đổi.
   source_file_id = YYYYMM (< 10^6) và mỗi file < 10^8 dòng nên khóa không trùng. #}
{% macro trip_key(file_id='source_file_id', row_number='source_row_number') -%}
    (cast({{ file_id }} as bigint) * 100000000 + {{ row_number }})
{%- endmacro %}

{# TV03 (rule_version 1): chỉ giữ chuyến có giờ đón từ 2024-01-01 đến hết 2025-12-31 #}
{% macro pickup_in_scope(col='tpep_pickup_datetime') -%}
    ({{ col }} >= timestamp '{{ var("period_start") }}' and {{ col }} < timestamp '{{ var("period_end") }}')
{%- endmacro %}
