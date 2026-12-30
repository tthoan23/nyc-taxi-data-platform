-- Nhận: không có nguồn bảng (tự sinh dải ngày 2024-01-01..2026-01-01).
-- Làm:  tạo Dim Date gồm 731 ngày 2024-2025, ngày 01/01/2026 và khóa 0 Missing, kèm 11 ngày lễ liên bang Mỹ mỗi năm (báo cáo 5.2, Type 0).
-- Trả:  733 dòng trong dds.dim_date với khóa cố định YYYYMMDD.
{{ config(materialized='table', schema='dds') }}

with spine as (
    select unnest(generate_series(date '2024-01-01', date '2026-01-01', interval 1 day))::date as full_date
),
holidays(full_date, holiday_name) as (
    values
        (date '2024-01-01', 'New Year''s Day'), (date '2024-01-15', 'Martin Luther King Jr. Day'),
        (date '2024-02-19', 'Washington''s Birthday'), (date '2024-05-27', 'Memorial Day'),
        (date '2024-06-19', 'Juneteenth National Independence Day'), (date '2024-07-04', 'Independence Day'),
        (date '2024-09-02', 'Labor Day'), (date '2024-10-14', 'Columbus Day'),
        (date '2024-11-11', 'Veterans Day'), (date '2024-11-28', 'Thanksgiving Day'),
        (date '2024-12-25', 'Christmas Day'),
        (date '2025-01-01', 'New Year''s Day'), (date '2025-01-20', 'Martin Luther King Jr. Day'),
        (date '2025-02-17', 'Washington''s Birthday'), (date '2025-05-26', 'Memorial Day'),
        (date '2025-06-19', 'Juneteenth National Independence Day'), (date '2025-07-04', 'Independence Day'),
        (date '2025-09-01', 'Labor Day'), (date '2025-10-13', 'Columbus Day'),
        (date '2025-11-11', 'Veterans Day'), (date '2025-11-27', 'Thanksgiving Day'),
        (date '2025-12-25', 'Christmas Day'),
        (date '2026-01-01', 'New Year''s Day')
)
select
    0::integer as date_key,
    null::date as full_date,
    null::integer as day_of_month,
    null::integer as day_of_week_number,
    'Missing' as day_of_week_name,
    null::integer as month_number,
    'Missing' as month_name,
    null::integer as quarter_number,
    null::integer as calendar_year,
    'Missing' as year_month,
    'Missing' as year_quarter,
    false as is_weekend,
    false as is_holiday,
    null::varchar as holiday_name

union all

select
    cast(strftime(s.full_date, '%Y%m%d') as integer),
    s.full_date,
    extract(day from s.full_date)::integer,
    extract(isodow from s.full_date)::integer,
    strftime(s.full_date, '%A'),
    extract(month from s.full_date)::integer,
    strftime(s.full_date, '%B'),
    extract(quarter from s.full_date)::integer,
    extract(year from s.full_date)::integer,
    strftime(s.full_date, '%Y-%m'),
    extract(year from s.full_date)::varchar || '-Q' || extract(quarter from s.full_date)::varchar,
    extract(isodow from s.full_date) in (6, 7),
    h.full_date is not null,
    h.holiday_name
from spine s
left join holidays h using (full_date)
