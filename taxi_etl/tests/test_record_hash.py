"""Kiểm tra record_hash và việc nạp lại file. Chạy trong container: python -m unittest discover -s taxi_etl/tests"""
import importlib.util
import os
import tempfile
import time
import unittest

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
spec = importlib.util.spec_from_file_location('ing', os.path.join(ROOT, 'taxi_etl', 'custom', 'ingest_parquet.py'))
ing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ing)

COLS = [n for n, _ in ing.TRIP_COLS]
BASE = {'VendorID': 1, 'tpep_pickup_datetime': '2024-01-05 10:00:00', 'tpep_dropoff_datetime': '2024-01-05 10:20:00',
        'passenger_count': 1, 'trip_distance': 2.5, 'RatecodeID': 1, 'store_and_fwd_flag': 'N', 'PULocationID': 10,
        'DOLocationID': 20, 'payment_type': 1, 'fare_amount': 12.5, 'extra': 0.5, 'mta_tax': 0.5, 'tip_amount': 2.0,
        'tolls_amount': 0.0, 'improvement_surcharge': 1.0, 'total_amount': 17.0, 'congestion_surcharge': 2.5,
        'Airport_fee': 0.0, 'cbd_congestion_fee': None}


def row(**kw):
    r = dict(BASE); r.update(kw); return r


def hashes(rows):
    con = duckdb.connect()
    con.execute('create table t (' + ', '.join(f'{n} {t}' for n, t in ing.TRIP_COLS) + ')')
    for r in rows:
        con.execute(f"insert into t values ({', '.join('?' for _ in COLS)})", [r[c] for c in COLS])
    return [h for (h,) in con.execute(f"select {ing.record_hash_sql('t')} from t").fetchall()]


class RecordHash(unittest.TestCase):
    def test_null_in_adjacent_columns_does_not_collide(self):
        # (NULL, 1) và (1, NULL) ở hai cột liền nhau phải khác hash
        a, b = hashes([row(passenger_count=None, RatecodeID=1), row(passenger_count=1, RatecodeID=None)])
        self.assertNotEqual(a, b)

    def test_null_differs_from_any_string(self):
        h = hashes([row(store_and_fwd_flag=v) for v in (None, '~', '-', '', 'N', 'N|1:0')])
        self.assertEqual(len(set(h)), len(h))

    def test_null_string_and_null_number_differ_from_zero(self):
        h = hashes([row(tolls_amount=None), row(tolls_amount=0.0), row(improvement_surcharge=None, tolls_amount=0.0)])
        self.assertEqual(len(set(h)), 3)

    def test_same_content_same_hash(self):
        a, b = hashes([row(trip_distance=0.1, tip_amount=1.0), row(trip_distance=0.1, tip_amount=1.00)])
        self.assertEqual(a, b)

    def test_timestamp_microseconds_matter_and_are_stable(self):
        a, b, c = hashes([row(), row(tpep_pickup_datetime='2024-01-05 10:00:00.5'), row()])
        self.assertEqual(a, c)
        self.assertNotEqual(a, b)

    def test_all_null_rows_equal(self):
        nulls = {c: None for c in COLS}
        a, b = hashes([nulls, dict(nulls)])
        self.assertEqual(a, b)


class ReloadChangedFile(unittest.TestCase):
    """Nạp lại một tháng có checksum mới phải thay toàn bộ dòng của source_file_id đó, không chèn chồng."""

    def write_parquet(self, path, rows):
        con = duckdb.connect()
        con.execute('create table t (' + ', '.join(f'{n} {t}' for n, t in ing.TRIP_COLS) + ')')
        for r in rows:
            con.execute(f"insert into t values ({', '.join('?' for _ in COLS)})", [r[c] for c in COLS])
        con.execute(f"copy t to '{path}' (format parquet)")

    def test_changed_file_replaces_rows(self):
        with tempfile.TemporaryDirectory() as raw, tempfile.TemporaryDirectory() as wh:
            ing.DUCKDB_PATH = os.path.join(wh, 'test.duckdb')
            ing.SCHEMA_SQL = os.path.join(ROOT, 'sql', '00_schemas_audit.sql')
            ing.TEMP_DIR = os.path.join(wh, 'spill')
            with open(os.path.join(raw, 'taxi_zone_lookup.csv'), 'w') as f:
                f.write('LocationID,Borough,Zone,service_zone\n10,Queens,A,Boro Zone\n20,Bronx,B,Boro Zone\n')
            jan = os.path.join(raw, 'yellow_tripdata_2024-01.parquet')
            feb = os.path.join(raw, 'yellow_tripdata_2024-02.parquet')
            feb_row = row(tpep_pickup_datetime='2024-02-05 10:00:00', tpep_dropoff_datetime='2024-02-05 10:20:00')
            self.write_parquet(feb, [feb_row])
            self.write_parquet(jan, [row(fare_amount=1.0), row(fare_amount=2.0), row(fare_amount=3.0)])
            ing.ingest_parquet(raw_dir=raw)
            time.sleep(1.1)   # batch_id tính theo giây

            self.write_parquet(jan, [row(fare_amount=7.0), row(fare_amount=8.0)])   # checksum mới, ít dòng hơn
            result = {r['file']: r for r in ing.ingest_parquet(raw_dir=raw)}
            self.assertEqual(result['yellow_tripdata_2024-01.parquet']['reason'], 'CHANGED')
            self.assertEqual(result['yellow_tripdata_2024-02.parquet']['reason'], 'UNCHANGED')

            con = duckdb.connect(ing.DUCKDB_PATH, read_only=True)
            jan_fares = sorted(r[0] for r in con.execute(
                'select fare_amount from staging.yellow_trips where source_file_id = 202401').fetchall())
            self.assertEqual(jan_fares, [7.0, 8.0])                                  # không còn dòng của bản cũ
            self.assertEqual(con.execute('select count(*) from staging.yellow_trips').fetchone()[0], 3)  # tháng 2 còn nguyên
            self.assertEqual(con.execute(
                'select min(source_row_number), max(source_row_number) from staging.yellow_trips '
                'where source_file_id = 202401').fetchone(), (0, 1))
            con.close()

            time.sleep(1.1)
            again = {r['file']: r['reason'] for r in ing.ingest_parquet(raw_dir=raw)}   # chạy lại: không đổi gì
            self.assertEqual(set(again.values()), {'UNCHANGED'})


if __name__ == '__main__':
    unittest.main()
