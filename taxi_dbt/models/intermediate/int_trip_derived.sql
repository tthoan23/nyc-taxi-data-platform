{{ config(materialized='view') }}

-- Lớp định danh của Fact (báo cáo mục 4.2, 4.4). GĐ1 mới có TV03, TV01, TV02 và trip_key;
-- các cờ chất lượng, cột đếm KPI và measure dẫn xuất được thêm ở GĐ3.
-- rule_version = {{ var('rule_version') }}
with in_scope as (  -- TV03: chuyến có giờ đón ngoài 2024-2025 không vào Fact (vẫn nằm ở staging)
    select *
    from {{ source('staging', 'yellow_trips') }}
    where {{ pickup_in_scope('tpep_pickup_datetime') }}
),
deduped as (  -- TV01: bỏ bản trùng toàn bộ, đã ghi ở audit.duplicate_log
    select s.*
    from in_scope s
    anti join {{ ref('duplicate_log') }} d
        on s.source_file_id = d.source_file_id and s.source_row_number = d.source_row_number
)
select
    {{ trip_key() }} as trip_key,
    *,
    -- TV02: sau khi loại TV01, cùng khóa 7 cột với >= 1 dòng khác thì gắn cờ (giữ tất cả)
    count(*) over (
        partition by VendorID, tpep_pickup_datetime, tpep_dropoff_datetime,
                     PULocationID, DOLocationID, fare_amount, total_amount
    ) > 1 as is_suspected_duplicate,
    {{ var('rule_version') }} as rule_version
from deduped
