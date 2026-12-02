-- Tạo các schema và 6 bảng audit trong DuckDB. Chạy lại nhiều lần vẫn an toàn (if not exists).
-- Block ingest_parquet của Mage tự chạy file này trước mỗi lần nạp.

create schema if not exists staging;       -- bảng thô của Taxi
create schema if not exists intermediate;  -- model trung gian của dbt
create schema if not exists dwh;           -- kho dữ liệu: dimension và fact
create schema if not exists audit;         -- nhật ký các lần nạp

create sequence if not exists audit.seq_batch start 1;
create sequence if not exists audit.seq_run start 1;
create sequence if not exists audit.seq_log start 1;
create sequence if not exists audit.seq_test start 1;

-- Mỗi lần chạy pipeline là một batch (mã tự sinh, dạng LOAD_yyyymmdd_hhmmss).
create table if not exists audit.etl_batch (
    batch_id     varchar primary key,
    batch_seq    integer not null default nextval('audit.seq_batch'),
    batch_type   varchar not null,                 -- INCREMENTAL hoặc FULL (full_refresh)
    is_simulated boolean not null default false,
    status       varchar not null,                 -- RUNNING, INGESTED, SUCCESS, FAILED
    started_at   timestamp,
    ended_at     timestamp
);

create table if not exists audit.etl_run (
    run_id        integer primary key default nextval('audit.seq_run'),
    batch_id      varchar not null,
    attempt       integer not null,
    status        varchar not null,
    started_at    timestamp not null,
    ended_at      timestamp,
    error_message varchar
);

-- Mỗi file một dòng: SUCCESS, SKIPPED (không có gì mới) hoặc FAILED.
create table if not exists audit.etl_step_log (
    log_id        integer primary key default nextval('audit.seq_log'),
    run_id        integer not null,
    step          varchar not null,                -- ingest hoặc dbt
    table_name    varchar,                         -- dạng bảng/tên file
    rows_read     bigint,
    rows_loaded   bigint,
    rows_rejected bigint,
    status        varchar not null,
    error_message varchar,
    logged_at     timestamp not null default current_timestamp
);

-- Thông tin file nguồn của mỗi lần nạp, để đối chiếu và phát hiện file bị đăng lại (checksum đổi).
create table if not exists audit.source_manifest (
    batch_id        varchar not null,
    source_file     varchar not null,
    source_checksum varchar not null,              -- SHA-256 của file
    row_count       bigint not null,
    column_list     varchar,
    primary key (batch_id, source_file)
);

-- Mốc nạp tăng dần của từng nguồn.
--   lset (Last Successful Extraction Time): mốc dữ liệu đã nạp tới. Với yellow_trips là cuối tháng của file mới nhất đã nạp.
--   cet  (Current Extraction Time): thời điểm bắt đầu trích xuất của lần nạp thành công gần nhất.
-- Giá trị khởi tạo 1990-01-01 nghĩa là chưa nạp lần nào.
create table if not exists audit.etl_metadata (
    source_name      varchar primary key,
    watermark_column varchar,
    lset             timestamp,
    cet              timestamp,
    last_batch_id    varchar
);

insert into audit.etl_metadata (source_name, watermark_column, lset, cet) values
    ('yellow_trips',     'tpep_pickup_datetime (theo tháng của file)', '1990-01-01 00:00:00', '1990-01-01 00:00:00'),
    ('taxi_zone_lookup', null,                                         '1990-01-01 00:00:00', '1990-01-01 00:00:00')
on conflict (source_name) do nothing;

-- Khảo sát nhanh mỗi file Parquet khi nạp (chỉ ghi nhận, không xoá dòng nào).
create table if not exists audit.data_profile (
    batch_id                varchar not null,
    source_file             varchar not null,
    period_start            timestamp,
    n_rows                  bigint,
    min_pickup              timestamp,
    max_pickup              timestamp,
    n_null_pickup           bigint,
    n_null_dropoff          bigint,
    n_pickup_out_of_month   bigint,
    n_dropoff_before_pickup bigint,
    n_null_location         bigint,
    n_null_passenger        bigint,
    n_nonpositive_distance  bigint,
    n_negative_fare         bigint,
    n_negative_total        bigint,
    profiled_at             timestamp default current_timestamp,
    primary key (batch_id, source_file)
);

-- File tham chiếu tải từ TLC (Taxi Zones Lookup, Taxi Zones Boundary): nguồn, checksum, lần kiểm tra gần nhất.
create table if not exists audit.reference_file (
    source_name        varchar primary key,        -- tên file trong data/raw
    url                varchar not null,
    local_path         varchar not null,
    sha256             varchar not null,
    size_bytes         bigint not null,
    http_etag          varchar,
    http_last_modified varchar,
    action             varchar not null,           -- DOWNLOADED (tải trong lần chạy này) hoặc EXISTING (đã có sẵn, đã kiểm)
    first_seen_at      timestamp not null,
    checked_at         timestamp not null
);

-- Kết quả dbt test (đọc từ run_results.json), mỗi lần chạy gắn với một batch, mỗi test một dòng.
create table if not exists audit.test_log (
    test_log_id       integer primary key default nextval('audit.seq_test'),
    batch_id          varchar not null,
    suite             varchar not null,            -- STRUCTURE (dbt test sau mỗi lần nạp) hoặc ACCEPTANCE (đối soát profiling)
    dbt_invocation_id varchar,
    test_name         varchar not null,
    model_name        varchar,
    column_name       varchar,
    status            varchar not null,            -- pass, fail, warn, error
    failures          bigint,                      -- số dòng vi phạm
    execution_seconds double,
    message           varchar,
    logged_at         timestamp not null default current_timestamp
);
