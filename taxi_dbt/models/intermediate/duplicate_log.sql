{{ config(schema='audit') }}

-- TV01 (rule_version = {{ var('rule_version') }}): dòng trùng toàn bộ 20 cột nguồn (cùng record_hash).
-- Giữ dòng có (source_file_id, source_row_number) nhỏ nhất; các dòng còn lại không vào Fact và được ghi ở đây.
-- Chỉ xét dòng trong kỳ (TV03) để "Fact = Staging - TV03 - TV01" không trừ hai lần.
with in_scope as (  -- TV03
    select source_file_id, source_row_number, record_hash, source_batch_id
    from {{ source('staging', 'yellow_trips') }}
    where {{ pickup_in_scope('tpep_pickup_datetime') }}
),
dup_hashes as (
    select record_hash from in_scope group by record_hash having count(*) > 1
),
ranked as (
    select
        s.source_file_id, s.source_row_number, s.record_hash, s.source_batch_id,
        row_number() over (partition by s.record_hash order by s.source_file_id, s.source_row_number) as duplicate_rank,
        first_value(s.source_file_id) over (partition by s.record_hash order by s.source_file_id, s.source_row_number) as kept_source_file_id,
        first_value(s.source_row_number) over (partition by s.record_hash order by s.source_file_id, s.source_row_number) as kept_source_row_number
    from in_scope s
    join dup_hashes using (record_hash)
)
select
    {{ trip_key() }} as trip_key,
    source_file_id, source_row_number, record_hash, source_batch_id,
    kept_source_file_id, kept_source_row_number,
    'TV01' as rule_code,
    {{ var('rule_version') }} as rule_version,
    current_timestamp as logged_at
from ranked
where duplicate_rank > 1
