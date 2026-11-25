from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ZIP = ROOT / "taxi_zones.zip"
OUTPUT_FILE = ROOT / "data" / "geo" / "taxi_zones.geojson"
EXPECTED_ZONE_COUNT = 263
UNMAPPED_ZONE_IDS = {264, 265}


def convert_shapefile_to_geojson():
    with TemporaryDirectory() as tmp_dir:
        with ZipFile(SOURCE_ZIP) as archive:
            if not any(name.lower().endswith(".shp") for name in archive.namelist()):
                raise FileNotFoundError(f"No .shp inside {SOURCE_ZIP}")
            archive.extractall(tmp_dir)
        shapefile = next(Path(tmp_dir).rglob("*.shp"))
        zones = gpd.read_file(shapefile)

    if zones.crs is None:
        raise ValueError("Shapefile has no CRS; expected EPSG:2263")
    zones = zones.to_crs("EPSG:4326")

    if len(zones) != EXPECTED_ZONE_COUNT:
        raise ValueError(f"Expected {EXPECTED_ZONE_COUNT} zones, got {len(zones)}")
    if zones["LocationID"].duplicated().any():
        raise ValueError("LocationID is not unique in the shapefile")
    if UNMAPPED_ZONE_IDS.intersection(zones["LocationID"]):
        raise ValueError(f"Unexpected zone ids in shapefile: {sorted(UNMAPPED_ZONE_IDS.intersection(zones['LocationID']))}")
    if not zones.geometry.is_valid.all() or zones.geometry.is_empty.any():
        raise ValueError("Invalid or empty geometry found")

    zones = zones.sort_values("LocationID").reset_index(drop=True)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    zones.to_file(OUTPUT_FILE, driver="GeoJSON")
    print(f"Wrote {OUTPUT_FILE.relative_to(ROOT)}: {len(zones)} zones, CRS {zones.crs}")
    print(f"Bounds: {zones.total_bounds}")
    return zones


if __name__ == "__main__":
    convert_shapefile_to_geojson()
