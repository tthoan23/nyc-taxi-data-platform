"""Kiểm tra tải file tham chiếu bằng nguồn file:// (không cần mạng)."""
import importlib.util
import os
import tempfile
import unittest
import zipfile

import duckdb

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def load_module(base_url):
    os.environ['TLC_REFERENCE_BASE_URL'] = base_url
    spec = importlib.util.spec_from_file_location('fetch', os.path.join(ROOT, 'taxi_etl', 'custom', 'fetch_reference_files.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def write_lookup(path, rows=265):
    with open(path, 'w', encoding='utf-8') as f:
        f.write('"LocationID","Borough","Zone","service_zone"\n')
        for i in range(1, rows + 1):
            f.write(f'{i},"Queens","Zone {i}","Boro Zone"\n')


def write_zip(path, names=('a.shp', 'a.shx', 'a.dbf', 'a.prj')):
    with zipfile.ZipFile(path, 'w') as z:
        for n in names:
            z.writestr(n, 'x')


class Fetch(unittest.TestCase):
    def setUp(self):
        self.src, self.raw, self.wh = (tempfile.TemporaryDirectory() for _ in range(3))
        write_lookup(os.path.join(self.src.name, 'taxi_zone_lookup.csv'))
        write_zip(os.path.join(self.src.name, 'taxi_zones.zip'))
        self.m = load_module('file://' + self.src.name)
        self.m.DUCKDB_PATH = os.path.join(self.wh.name, 't.duckdb')
        self.m.SCHEMA_SQL = os.path.join(ROOT, 'sql', '00_schemas_audit.sql')

    def tearDown(self):
        for d in (self.src, self.raw, self.wh):
            d.cleanup()

    def manifest(self):
        con = duckdb.connect(self.m.DUCKDB_PATH, read_only=True)
        rows = con.execute('select source_name, action, sha256, size_bytes from audit.reference_file order by 1').fetchall()
        con.close()
        return rows

    def test_download_then_existing(self):
        r = self.m.fetch_reference_files(raw_dir=self.raw.name)
        self.assertEqual({x['action'] for x in r}, {'DOWNLOADED'})
        first = self.manifest()
        self.assertEqual(len(first), 2)
        self.assertTrue(all(len(sha) == 64 and size > 0 for _, _, sha, size in first))
        r = self.m.fetch_reference_files(raw_dir=self.raw.name)         # chạy lại: file đã có, chỉ kiểm tra
        self.assertEqual({x['action'] for x in r}, {'EXISTING'})
        self.assertEqual([x[2] for x in self.manifest()], [x[2] for x in first])
        self.assertFalse(os.path.exists(os.path.join(self.raw.name, 'taxi_zones.zip.part')))

    def test_bad_download_never_replaces_good_file(self):
        self.m.fetch_reference_files(raw_dir=self.raw.name)
        good = open(os.path.join(self.raw.name, 'taxi_zone_lookup.csv'), 'rb').read()
        write_lookup(os.path.join(self.src.name, 'taxi_zone_lookup.csv'), rows=100)   # nguồn trả về file thiếu dòng
        with self.assertRaises(ValueError):
            self.m.fetch_reference_files(raw_dir=self.raw.name, force_download='true')
        self.assertEqual(open(os.path.join(self.raw.name, 'taxi_zone_lookup.csv'), 'rb').read(), good)
        self.assertFalse(os.path.exists(os.path.join(self.raw.name, 'taxi_zone_lookup.csv.part')))

    def test_zip_missing_shapefile_parts_rejected(self):
        write_zip(os.path.join(self.src.name, 'taxi_zones.zip'), names=('a.shp',))
        with self.assertRaises(ValueError):
            self.m.fetch_reference_files(raw_dir=self.raw.name)

    def test_unreachable_source_gives_clear_message(self):
        self.m.BASE_URL = 'file:///khong/ton/tai'
        with self.assertRaises(RuntimeError) as cm:
            self.m.fetch_reference_files(raw_dir=self.raw.name)
        self.assertIn('README', str(cm.exception))


if __name__ == '__main__':
    unittest.main()
