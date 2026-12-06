-- Nhận: kết nối DuckDB đích (chạy bởi block init_duckdb).
-- Làm: tạo 5 schema (stage, dds, etl, audit, olap), bảng etl.metadata và 5 bảng audit.
-- Trả: cấu trúc schema và bảng rỗng sẵn sàng cho pipeline (chạy lại an toàn với if not exists).

create schema if not exists stage;
create schema if not exists dds;
create schema if not exists etl;
create schema if not exists audit;
create schema if not exists olap;

-- Mốc nạp tăng dần (LSET, CET) theo nguồn. 1990-01-01 nghĩa là chưa nạp lần nào.
create table if not exists etl.metadata (
    source_name varchar primary key,
    lset        timestamp not null,
    cet         timestamp not null
);

insert into etl.metadata (source_name, lset, cet) values
    ('taxi_parquet', '1990-01-01 00:00:00', '1990-01-01 00:00:00')
on conflict (source_name) do nothing;

create sequence if not exists audit.seq_batch start 1;
create sequence if not exists audit.seq_log start 1;
create sequence if not exists audit.seq_test start 1;

-- Mỗi lần chạy pipeline là một batch.
create table if not exists audit.etl_batch (
    batch_id     varchar primary key,
    batch_seq    integer not null default nextval('audit.seq_batch'),
    batch_type   varchar not null,                 -- INCREMENTAL hoặc FULL
    is_simulated boolean not null default false,
    status       varchar not null,                 -- RUNNING, SUCCESS, FAILED
    started_at   timestamp,
    ended_at     timestamp
);

-- Nhật ký từng bước (hoặc từng file) trong batch.
create table if not exists audit.etl_step_log (
    log_id        integer primary key default nextval('audit.seq_log'),
    batch_id      varchar not null,
    step          varchar not null,
    table_name    varchar,
    rows_read     bigint,
    rows_loaded   bigint,
    rows_rejected bigint,
    status        varchar not null,
    error_message varchar,
    logged_at     timestamp not null default current_timestamp
);

-- Thông tin file nguồn của mỗi lần nạp (checksum SHA-256, source_file_id và số dòng; append-only).
create table if not exists audit.source_manifest (
    batch_id        varchar not null,
    source_file_id  integer,
    source_file     varchar not null,
    source_checksum varchar not null,
    row_count       bigint not null,
    column_list     varchar,
    primary key (batch_id, source_file)
);
alter table audit.source_manifest add column if not exists source_file_id integer;

-- Kết quả dbt test theo từng batch.
create table if not exists audit.test_log (
    test_log_id       integer primary key default nextval('audit.seq_test'),
    batch_id          varchar not null,
    suite             varchar not null,
    dbt_invocation_id varchar,
    test_name         varchar not null,
    model_name        varchar,
    column_name       varchar,
    status            varchar not null,
    failures          bigint,
    execution_seconds double,
    message           varchar,
    logged_at         timestamp not null default current_timestamp
);

-- TV01: các dòng trùng toàn bộ cột nguồn bị loại khỏi Fact.
create table if not exists audit.duplicate_log (
    trip_key               varchar,
    source_file_id         varchar not null,
    source_row_number      bigint not null,
    record_hash            varchar not null,
    source_batch_id        varchar,
    kept_source_file_id    varchar not null,
    kept_source_row_number bigint not null,
    rule_code              varchar not null,
    rule_version           integer not null,
    logged_at              timestamp not null default current_timestamp,
    primary key (source_file_id, source_row_number)
);
