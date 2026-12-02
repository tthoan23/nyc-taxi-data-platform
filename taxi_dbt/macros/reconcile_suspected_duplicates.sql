{# TV02 (rule_version 1): is_suspected_duplicate = sau khi loại TV01, dòng cùng khóa 7 cột với >= 1 dòng khác.
   Bản trùng có thể nằm ở file khác (tháng khác), nên sau mỗi lần nạp một file ta tính lại cờ cho mọi dòng
   của Fact có cùng khóa 7 cột với các dòng vừa nạp, và chỉ cập nhật dòng nào có cờ đổi.
   Dòng vừa nạp nhận dw_updated_at = run_started_at. Khóa 7 cột lấy từ staging qua (source_file_id, source_row_number). #}
{% macro reconcile_suspected_duplicates() %}
update {{ this }} as f
set is_suspected_duplicate = u.dup,
    quality_issue_count = f.quality_issue_count + (u.dup::integer - f.is_suspected_duplicate::integer)
from (
    with touched as (
        select distinct s.VendorID, s.tpep_pickup_datetime, s.tpep_dropoff_datetime,
               s.PULocationID, s.DOLocationID, s.fare_amount, s.total_amount
        from {{ source('staging', 'yellow_trips') }} s
        join {{ this }} t on t.source_file_id = s.source_file_id and t.source_row_number = s.source_row_number
        -- dòng vừa nạp, và các dòng đang có cờ (để cờ cũ được gỡ khi bản trùng của chúng bị xóa hoặc đổi do nạp lại file)
        where t.dw_updated_at = timestamp '{{ run_started_at.strftime("%Y-%m-%d %H:%M:%S.%f") }}'
           or t.is_suspected_duplicate
    ),
    kept as (
        select s.source_file_id, s.source_row_number, s.VendorID, s.tpep_pickup_datetime, s.tpep_dropoff_datetime,
               s.PULocationID, s.DOLocationID, s.fare_amount, s.total_amount
        from {{ source('staging', 'yellow_trips') }} s
        semi join touched k
            on s.VendorID is not distinct from k.VendorID
           and s.tpep_pickup_datetime is not distinct from k.tpep_pickup_datetime
           and s.tpep_dropoff_datetime is not distinct from k.tpep_dropoff_datetime
           and s.PULocationID is not distinct from k.PULocationID
           and s.DOLocationID is not distinct from k.DOLocationID
           and s.fare_amount is not distinct from k.fare_amount
           and s.total_amount is not distinct from k.total_amount
        anti join {{ ref('duplicate_log') }} d
            on d.source_file_id = s.source_file_id and d.source_row_number = s.source_row_number
        where {{ pickup_in_scope('s.tpep_pickup_datetime') }}
    )
    select source_file_id, source_row_number,
           count(*) over (partition by VendorID, tpep_pickup_datetime, tpep_dropoff_datetime,
                                       PULocationID, DOLocationID, fare_amount, total_amount) > 1 as dup
    from kept
) u
where f.source_file_id = u.source_file_id
  and f.source_row_number = u.source_row_number
  and f.is_suspected_duplicate <> u.dup
{% endmacro %}
