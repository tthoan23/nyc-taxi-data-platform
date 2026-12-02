"""Kiểm tra block export_parquet: số dòng khớp, không để lại file .part, chạy lại ghi đè. Chạy: python -m unittest discover -s taxi_etl/tests"""
import importlib.util
import os
import tempfile
import unittest

import duckdb

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
spec = importlib.util.spec_from_file_location('ep', os.path.join(ROOT, 'taxi_etl', 'custom', 'export_parquet.py'))
ep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ep)


class ExportParquet(unittest.TestCase):
    def setUp(self):
        self.con = duckdb.connect(':memory:')
        self.con.execute('create schema dwh')
        self.con.execute('create table dwh.agg_a as select i as k, i * 2 as v from range(5) t(i)')
        self.con.execute("create table dwh.dim_b as select 'x' as name")

    def test_writes_parquet_with_matching_rows(self):
        with tempfile.TemporaryDirectory() as d:
            counts = ep.export_tables(self.con, d, tables=['agg_a', 'dim_b'])
            self.assertEqual(counts, {'agg_a': 5, 'dim_b': 1})
            self.assertEqual(sorted(os.listdir(d)), ['agg_a.parquet', 'dim_b.parquet'])
            total = self.con.execute(f"select sum(v) from read_parquet('{d}/agg_a.parquet')").fetchone()[0]
            self.assertEqual(total, 20)

    def test_overwrites_on_rerun(self):
        with tempfile.TemporaryDirectory() as d:
            ep.export_tables(self.con, d, tables=['agg_a'])
            self.con.execute('insert into dwh.agg_a values (9, 9)')
            self.assertEqual(ep.export_tables(self.con, d, tables=['agg_a']), {'agg_a': 6})

    def test_table_lists_follow_report_7_1(self):
        self.assertEqual(len(ep.AGG_TABLES), 6)
        self.assertNotIn('fact_taxi_trip', ep.EXPORT_TABLES)


if __name__ == '__main__':
    unittest.main()
