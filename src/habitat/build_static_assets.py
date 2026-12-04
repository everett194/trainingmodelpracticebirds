"""
build_static_assets.py
-----------------------
Small, committed helper files for templates/habitat.html: the runway/
corridor geometry (from Phase 0), the real Millington WMA boundary
(from the prior session's MD iMAP fetch), and the NAIP mosaic's WGS84
bounds (for the false-color image overlay). All tiny - no raw raster
or full-precision analysis data goes through this script.
"""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import rasterio
from rasterio.warp import transform_bounds

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GEO_DIR = REPO_ROOT / "data" / "geo" / "md1"
STATIC_DIR = REPO_ROOT / "static"
RASTER_DIR = REPO_ROOT / "data" / "raster" / "md1"


def main() -> None:
    STATIC_DIR.mkdir(parents=True, exist_ok=True)

    centerline = gpd.read_file(GEO_DIR / "runway_centerline.geojson")
    centerline.to_file(STATIC_DIR / "habitat_runway.geojson", driver="GeoJSON")

    corridors = gpd.read_file(GEO_DIR / "corridors.geojson")
    corridors.to_file(STATIC_DIR / "habitat_corridors.geojson", driver="GeoJSON")

    protected = gpd.read_file(REPO_ROOT / "data" / "raw" / "md_protected_lands_near_md1.geojson")
    name_col = next((c for c in protected.columns if "name" in c.lower()), None)
    wma = protected[protected[name_col].str.contains("Millington", case=False, na=False)] if name_col else protected.iloc[0:0]
    if len(wma):
        wma.to_file(STATIC_DIR / "habitat_wma.geojson", driver="GeoJSON")
        print(f"wrote habitat_wma.geojson ({len(wma)} feature(s))")
    else:
        print("WARNING: Millington WMA not found by name in md_protected_lands_near_md1.geojson - habitat_wma.geojson not written")

    with rasterio.open(RASTER_DIR / "naip.tif") as src:
        west, south, east, north = transform_bounds(src.crs, "EPSG:4326", *src.bounds)
    (STATIC_DIR / "habitat_naip_bounds.json").write_text(
        json.dumps({"west": west, "south": south, "east": east, "north": north}, indent=2)
    )
    print("wrote habitat_naip_bounds.json", {"west": west, "south": south, "east": east, "north": north})


if __name__ == "__main__":
    main()
