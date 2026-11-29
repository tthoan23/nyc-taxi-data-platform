import os
import duckdb

if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@custom
def init(*args, **kwargs):
    db_path = os.getenv('DUCKDB_DATABASE_PATH', '/home/src/data/duckdb/warehouse.duckdb')
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = duckdb.connect(db_path)
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS stage;")
        con.execute("CREATE SCHEMA IF NOT EXISTS dds;")
        con.execute("CREATE SCHEMA IF NOT EXISTS etl;")
        con.execute("CREATE SCHEMA IF NOT EXISTS control;")

        con.execute("""
            CREATE TABLE IF NOT EXISTS etl.metadata (
                source_name VARCHAR PRIMARY KEY,
                lset TIMESTAMP,
                cet TIMESTAMP
            );
        """)
        con.execute("""
            INSERT INTO etl.metadata VALUES
                ('taxi_zone_csv', '1990-01-01 00:00:00', '1990-01-01 00:00:00'),
                ('taxi_parquet', '2023-12-31 23:59:59', '1990-01-01 00:00:00')
            ON CONFLICT (source_name) DO NOTHING;
        """)
        return con.execute("SELECT * FROM etl.metadata;").fetchdf()
    finally:
        con.close()


@test
def test_output(output, *args) -> None:
    assert output is not None, 'The output is undefined'
    assert len(output) == 2, 'Thiếu bản ghi khởi tạo trong etl.metadata'