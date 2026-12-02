{{ config(severity='warn', tags=['acceptance']) }}

-- Mỗi dòng trả về là một số liệu profiling mà Fact không khớp. Chi tiết và lời giải thích ở audit.acceptance_check.
select code, description, expected, actual_staging, actual_fact, explanation
from {{ ref('acceptance_check') }}
where status <> 'OK'
