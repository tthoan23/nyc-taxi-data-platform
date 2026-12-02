"""Kiểm tra run_dbt_dds đóng đúng danh sách batch được chụp, không đóng batch khác."""
import importlib.util
import os
import tempfile
import unittest

import duckdb

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
spec = importlib.util.spec_from_file_location('rd', os.path.join(ROOT, 'taxi_etl', 'custom', 'run_dbt_dds.py'))
rd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rd)


class CloseBatches(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        rd.DUCKDB_PATH = os.path.join(self.tmp.name, 't.duckdb')
        con = duckdb.connect(rd.DUCKDB_PATH)
        con.execute(open(os.path.join(ROOT, 'sql', '00_schemas_audit.sql'), encoding='utf-8').read())
        con.execute('create schema if not exists staging')
        con.execute('create table staging.yellow_trips (source_file_id integer, source_batch_id varchar)')
        for b in ('B1', 'B2', 'B3'):
            con.execute("insert into audit.etl_batch (batch_id, batch_type, status, started_at) values (?, 'INCREMENTAL', 'INGESTED', now())", [b])
            con.execute("insert into audit.etl_run (batch_id, attempt, status, started_at) values (?, 1, 'INGESTED', now())", [b])
        con.execute("insert into staging.yellow_trips values (202401, 'B1'), (202402, 'B2'), (202403, 'B3')")
        con.close()

    def tearDown(self):
        self.tmp.cleanup()

    def states(self):
        con = duckdb.connect(rd.DUCKDB_PATH, read_only=True)
        out = (dict(con.execute('select batch_id, status from audit.etl_batch').fetchall()),
               dict(con.execute('select batch_id, status from audit.etl_run').fetchall()))
        con.close()
        return out

    def test_snapshot_lists_ingested_batches_and_their_files(self):
        batches, files, all_files = rd.snapshot()
        self.assertEqual(batches, ['B1', 'B2', 'B3'])
        self.assertEqual(files, [202401, 202402, 202403])

    def test_success_closes_only_the_given_batches(self):
        rd.finish(['B1', 'B2'], 'SUCCESS')          # B3 được nạp sau thời điểm chụp
        batches, runs = self.states()
        self.assertEqual(batches, {'B1': 'SUCCESS', 'B2': 'SUCCESS', 'B3': 'INGESTED'})
        self.assertEqual(runs, {'B1': 'SUCCESS', 'B2': 'SUCCESS', 'B3': 'INGESTED'})

    def test_failure_keeps_batches_ingested_for_retry(self):
        rd.finish(['B1'], 'FAILED', 'dbt lỗi')
        batches, runs = self.states()
        self.assertEqual(batches['B1'], 'INGESTED')       # còn trong danh sách chờ lần sau
        self.assertEqual(runs['B1'], 'FAILED')
        self.assertEqual(rd.snapshot()[0], ['B1', 'B2', 'B3'])


if __name__ == '__main__':
    unittest.main()
