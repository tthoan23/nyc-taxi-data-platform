"""Kiểm tra block export_parquet: số dòng khớp, không để lại file .part, chạy lại ghi đè. Chạy: python -m unittest discover -s taxi_etl/tests"""
import importlib.util
import os
import tempfile
import unittest

import duckdb

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
spec = importlib.util.spec_from_file_location('ep', os.path.join(ROOT, 'taxi_etl', 'data_exporters', 'export_parquet.py'))
ep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ep)


class ExportParquet(unittest.TestCase):
    def setUp(self):
        self.con = duckdb.connect(':memory:')
        self.con.execute('create schema dwh')
        self.con.execute('create table dwh.agg_a as select i as k, i * 2 as v from range(5) t(i)')
        self.con.execute("create table dwh.dim_b as select 'x' as name, 'WKT' as geometry, 1 as k")

    def test_writes_parquet_with_matching_rows(self):
        with tempfile.TemporaryDirectory() as d:
            counts = ep.export_tables(self.con, d, exports={'agg_a': ('dwh.agg_a', '*'), 'dim_b': ('dwh.dim_b', 'name, k')})
            self.assertEqual(counts, {'agg_a': 5, 'dim_b': 1})
            self.assertEqual(sorted(os.listdir(d)), ['agg_a.parquet', 'dim_b.parquet'])
            total = self.con.execute(f"select sum(v) from read_parquet('{d}/agg_a.parquet')").fetchone()[0]
            self.assertEqual(total, 20)

    def test_overwrites_on_rerun(self):
        with tempfile.TemporaryDirectory() as d:
            exports = {'agg_a': ('dwh.agg_a', '*')}
            ep.export_tables(self.con, d, exports=exports)
            self.con.execute('insert into dwh.agg_a values (9, 9)')
            self.assertEqual(ep.export_tables(self.con, d, exports=exports), {'agg_a': 6})

    def test_geometry_wkt_column_is_not_exported(self):
        with tempfile.TemporaryDirectory() as d:
            ep.export_tables(self.con, d, exports={'dim_b': ('dwh.dim_b', 'name, k')})
            cols = [r[0] for r in self.con.execute(f"describe select * from read_parquet('{d}/dim_b.parquet')").fetchall()]
            self.assertEqual(cols, ['name', 'k'])

    def test_export_list_matches_spec(self):
        self.assertEqual(len(ep.DIM_TABLES), 7)
        self.assertEqual(len(ep.AGG_TABLES), 6)
        self.assertEqual(ep.CUBE_TABLES, ['cube_revenue', 'cube_zone'])
        self.assertNotIn('fact_taxi_trip', ep.EXPORTS)
        self.assertNotIn('geometry', ep.GEOMETRY_COLUMNS.replace('geometry_type', ''))


if __name__ == '__main__':
    unittest.main()
