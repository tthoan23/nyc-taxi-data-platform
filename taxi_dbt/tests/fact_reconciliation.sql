-- Đối soát số dòng theo từng file: fact_taxi_trip phải bằng stage.yellow_trip trừ TV01 và trừ TV03.
-- Test đạt khi truy vấn trả về 0 dòng lệch.
with stg as (
    select
        source_file_id,
        count(*) as n_stage,
        count(*) filter (
            where tpep_pickup_datetime < timestamp '2024-01-01 00:00:00'
               or tpep_pickup_datetime >= timestamp '2026-01-01 00:00:00'
               or tpep_pickup_datetime is null
        ) as n_tv03
    from stage.yellow_trip
    group by source_file_id
),
dup as (
    select cast(source_file_id as integer) as source_file_id, count(*) as n_tv01
    from audit.duplicate_log
    where rule_code = 'TV01'
    group by 1
),
fct as (
    select source_file_id, count(*) as n_fact
    from {{ ref('fact_taxi_trip') }}
    group by source_file_id
)
select
    s.source_file_id,
    s.n_stage,
    coalesce(d.n_tv01, 0) as n_tv01,
    s.n_tv03,
    coalesce(f.n_fact, 0) as n_fact
from stg s
left join dup d using (source_file_id)
left join fct f using (source_file_id)
where coalesce(f.n_fact, 0) != s.n_stage - coalesce(d.n_tv01, 0) - s.n_tv03
