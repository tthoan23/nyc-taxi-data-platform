import os
import duckdb

if 'transformer' not in globals():
    from mage_ai.data_preparation.decorators import transformer
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test


@transformer
def transform(data, *args, **kwargs):
    db_path = os.getenv('DUCKDB_DATABASE_PATH', '/home/src/data/duckdb/warehouse.duckdb')
    conn = duckdb.connect(db_path, read_only=True)
    try:
        sample_df = conn.execute("""
            SELECT
                VendorID,
                tpep_pickup_datetime,
                PULocationID,
                DOLocationID,
                trip_distance,
                total_amount,
                airport_fee,
                cbd_congestion_fee,
                source_file_id,
                source_row_number,
                ingested_at
            FROM stage.raw_yellow_taxi_trip
            LIMIT 10;
        """).df()
        return sample_df
    finally:
        conn.close()


@test
def test_output(output, *args) -> None:
    assert output is not None, 'The output is undefined'
    assert len(output) == 10, 'Không đọc được đủ 10 dòng mẫu'