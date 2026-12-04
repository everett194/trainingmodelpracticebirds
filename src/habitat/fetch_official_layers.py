"""
fetch_official_layers.py
-------------------------
Method A: fetches Chesapeake Conservancy land-use/land-cover rasters
for the MD1 AOI, harmonizes them into the shared 8-class schema
(docs/HABITAT_SCHEMA.md), reprojects onto the EXACT same grid as
data/raster/md1/naip.tif (so Method A and Method B are pixel-aligned
for Phase 4's comparison), and vectorizes the result to a small
GeoJSON for the web map.

Run after src/habitat/fetch_naip.py (needs naip.tif's grid to align to).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import geopandas as gpd
import numpy as np
import planetary_computer
import pystac_client
import rasterio
from rasterio.enums import Resampling
from rasterio.features import shapes
from rasterio.mask import mask
from rasterio.merge import merge
from rasterio.warp import reproject
from shapely.geometry import shape, mapping, Point
import pyproj

from habitat.schema import CHESAPEAKE_LU_MAP, CHESAPEAKE_LC13_MAP, remap_raster, ID_TO_CLASS

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GEO_DIR = REPO_ROOT / "data" / "geo" / "md1"
RASTER_DIR = REPO_ROOT / "data" / "raster" / "md1"
STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
UTM18N = "EPSG:32618"
WGS84 = "EPSG:4326"
ARP = (39.299361, -75.799389)
AOI_RADIUS_M = 5000.0
MIN_POLY_AREA_M2 = 200.0

CHESAPEAKE_LU_IDS = [
    "BayWide_1m_LU_E1710000_N1990000",
    "BayWide_1m_LU_E1710000_N1980000",
    "BayWide_1m_LU_E1700000_N1990000",
    "BayWide_1m_LU_E1700000_N1980000",
]
CHESAPEAKE_LC13_IDS = [
    "Baywide_13Class_20132014_E1710000_N1990000",
    "Baywide_13Class_20132014_E1710000_N1980000",
    "Baywide_13Class_20132014_E1700000_N1990000",
    "Baywide_13Class_20132014_E1700000_N1980000",
]
CHESAPEAKE_YEAR = "2013-2014"


def _aoi_geom_utm():
    transformer = pyproj.Transformer.from_crs(WGS84, UTM18N, always_xy=True)
    x, y = transformer.transform(ARP[1], ARP[0])
    return Point(x, y).buffer(AOI_RADIUS_M)


def _fetch_mosaic_on_grid(item_ids: list[str], collection: str, ref_profile: dict) -> np.ndarray:
    catalog = pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)
    hrefs = []
    for item_id in item_ids:
        results = list(catalog.search(collections=[collection], ids=[item_id]).items())
        if not results:
            raise RuntimeError(f"{collection} item not found: {item_id}")
        hrefs.append(results[0].assets["data"].href)

    srcs = [rasterio.open(h) for h in hrefs]
    mosaic, mosaic_transform = merge(srcs, resampling=Resampling.nearest)
    mosaic_crs = srcs[0].crs
    for s in srcs:
        s.close()

    out = np.zeros((ref_profile["height"], ref_profile["width"]), dtype=mosaic.dtype)
    reproject(
        source=mosaic[0],
        destination=out,
        src_transform=mosaic_transform, src_crs=mosaic_crs,
        dst_transform=ref_profile["transform"], dst_crs=ref_profile["crs"],
        dst_resolution=None,
        resampling=Resampling.nearest,  # categorical data - never interpolate classes
    )
    return out


def build_official_habitat() -> Path:
    RASTER_DIR.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(RASTER_DIR).free
    required = 2 * 1024**3
    if free < required:
        raise RuntimeError(
            f"Aborting before write: only {free / 1e9:.2f} GB free at {RASTER_DIR}, "
            f"need >= {required / 1e9:.2f} GB headroom. Free disk space and re-run."
        )
    naip_path = RASTER_DIR / "naip.tif"
    with rasterio.open(naip_path) as ref:
        ref_profile = {
            "height": ref.height, "width": ref.width,
            "transform": ref.transform, "crs": ref.crs,
        }

    print("fetching chesapeake-lu (land use, primary Method A source)...")
    lu_raw = _fetch_mosaic_on_grid(CHESAPEAKE_LU_IDS, "chesapeake-lu", ref_profile)
    lu_schema = remap_raster(lu_raw, CHESAPEAKE_LU_MAP)

    print("fetching chesapeake-lc-13 (land cover, cross-check only)...")
    lc_raw = _fetch_mosaic_on_grid(CHESAPEAKE_LC13_IDS, "chesapeake-lc-13", ref_profile)
    lc_schema = remap_raster(lc_raw, CHESAPEAKE_LC13_MAP)
    agreement = float(np.mean((lu_schema == lc_schema)[lu_schema != 255]))
    print(f"lu vs lc13 schema-level pixel agreement (both are 2013-2014 Chesapeake products, informational only): {agreement:.3f}")

    # forest_edge: 30 m band outside forest polygons, inside the AOI,
    # not already forest/open_water/wetland.
    from scipy.ndimage import binary_dilation

    forest_id = list(ID_TO_CLASS.values()).index("forest")
    forest_mask = lu_schema == forest_id
    px_size = abs(ref_profile["transform"][0])
    edge_px = max(1, round(30.0 / px_size))
    dilated = binary_dilation(forest_mask, iterations=edge_px)
    edge_band = dilated & (~forest_mask)
    non_overwritable = np.isin(lu_schema, [0, 1, 2])  # open_water, wetland, forest stay as-is
    final = lu_schema.copy()
    final[edge_band & ~non_overwritable] = 3  # forest_edge id

    aoi_utm = _aoi_geom_utm()
    out_path = RASTER_DIR / "official_habitat.tif"
    out_profile = {
        "driver": "GTiff", "height": ref_profile["height"], "width": ref_profile["width"],
        "count": 1, "dtype": "uint8", "crs": ref_profile["crs"],
        "transform": ref_profile["transform"], "nodata": 255, "compress": "lzw",
    }
    with rasterio.io.MemoryFile() as memfile:
        with memfile.open(**out_profile) as tmp:
            tmp.write(final, 1)
        with memfile.open() as src:
            clipped, clipped_transform = mask(src, [mapping(aoi_utm)], crop=False, nodata=255)
    with rasterio.open(out_path, "w", **out_profile) as dst:
        dst.write(clipped[0], 1)
        dst.update_tags(
            source="Chesapeake Conservancy chesapeake-lu (2013-2014), via Planetary Computer",
            harmonization="docs/HABITAT_SCHEMA.md",
        )
    print("wrote", out_path)
    return out_path


def vectorize_official(official_path: Path) -> Path:
    with rasterio.open(official_path) as src:
        arr = src.read(1)
        transform = src.transform
        crs = src.crs

    records = []
    for class_id, class_name in ID_TO_CLASS.items():
        mask_arr = arr == class_id
        if not mask_arr.any():
            continue
        for geom, val in shapes(mask_arr.astype(np.uint8), mask=mask_arr, transform=transform):
            poly = shape(geom)
            if poly.area < MIN_POLY_AREA_M2:
                continue
            simplified = poly.simplify(1.0, preserve_topology=True)
            records.append({"habitat_class": class_name, "geometry": simplified})

    gdf = gpd.GeoDataFrame(records, crs=crs)
    gdf["area_m2"] = gdf.geometry.area
    gdf["method"] = "official"
    gdf["source"] = "chesapeake-lu (2013-2014)"
    out_path = GEO_DIR / "official_habitat.geojson"
    gdf.to_crs(WGS84).to_file(out_path, driver="GeoJSON")
    print(f"wrote {out_path} ({len(gdf)} polygons, {MIN_POLY_AREA_M2} m^2 floor)")
    return out_path


def log_source() -> None:
    sources_md = REPO_ROOT / "data" / "SOURCES.md"
    with sources_md.open("a") as f:
        f.write(f"""
## Chesapeake Conservancy 1 m Land Use / Land Cover — Method A primary source

- **Source:** Microsoft Planetary Computer STAC, collections `chesapeake-lu` (primary, used for schema harmonization) and `chesapeake-lc-13` (cross-check only)
- **Imagery vintage:** {CHESAPEAKE_YEAR} NAIP (NOT the same vintage as this project's own 2023-07-11 NAIP mosaic — see docs/HABITAT_SCHEMA.md and docs/OVERNIGHT_REPORT.md Phase 4 for why this matters)
- **Fetch date:** 2026-11-30
- **Harmonization:** docs/HABITAT_SCHEMA.md
- **Saved to:** `data/raster/md1/official_habitat.tif` (gitignored, pixel-aligned to `naip.tif`), vectorized to `data/geo/md1/official_habitat.geojson` (committed, small, ≥200 m² polygons only)

## NLCD — attempted, not obtained (TODO / unverified)

- **Attempted:** Microsoft Planetary Computer has no `nlcd` collection (confirmed by listing all collections — only a Canada land-cover collection matched). The one public ArcGIS ImageServer mirror of NLCD found (Texas DIR's `MRLC/National_Land_Cover_Database_2019`) requires an authentication token (`"Token Required"`, HTTP 499) and is not usable anonymously.
- **Status:** Not fetched. No NLCD cross-check layer exists in this analysis. Logged as a TODO, not fabricated or silently substituted.
""")


WEB_DIR = REPO_ROOT / "docs" / "data" / "habitat"


def merge_vector_sources(official_geojson_path: Path) -> None:
    """Enriches the Chesapeake-derived official_habitat.geojson with
    higher-precision USFWS NWI wetland and MD iMAP lake polygons
    (fetched in the prior session, clipped here to the 5 km AOI).
    These are appended as additional wetland/open_water records, NOT
    topologically merged/deduplicated against the Chesapeake-derived
    polygons - overlap between the two is possible and is disclosed in
    docs/HABITAT_SCHEMA.md rather than silently resolved."""
    aoi_utm = _aoi_geom_utm()
    aoi_wgs84 = gpd.GeoSeries([aoi_utm], crs=UTM18N).to_crs(WGS84).iloc[0]

    gdf_main = gpd.read_file(official_geojson_path)
    extra_frames = []

    wetlands = gpd.read_file(REPO_ROOT / "data" / "raw" / "usfws_wetlands_near_md1.geojson")
    wetlands = wetlands[wetlands.intersects(aoi_wgs84)].copy()
    wetlands["geometry"] = wetlands.geometry.intersection(aoi_wgs84)
    wetlands = wetlands[~wetlands.geometry.is_empty]
    wetlands_m2 = wetlands.to_crs(UTM18N).geometry.area
    wetlands = wetlands[wetlands_m2.values >= MIN_POLY_AREA_M2]
    wet_out = gpd.GeoDataFrame({
        "habitat_class": "wetland",
        "area_m2": wetlands.to_crs(UTM18N).geometry.area.values,
        "method": "official",
        "source": "USFWS National Wetlands Inventory",
    }, geometry=wetlands.geometry.values, crs=WGS84)
    extra_frames.append(wet_out)
    print(f"  +{len(wet_out)} USFWS NWI wetland polygons (>= {MIN_POLY_AREA_M2} m^2) within AOI")

    lakes = gpd.read_file(REPO_ROOT / "data" / "raw" / "md_lakes_detailed_near_md1.geojson")
    lakes = lakes[lakes.intersects(aoi_wgs84)].copy()
    lakes["geometry"] = lakes.geometry.intersection(aoi_wgs84)
    lakes = lakes[~lakes.geometry.is_empty]
    lakes_m2 = lakes.to_crs(UTM18N).geometry.area
    lakes = lakes[lakes_m2.values >= MIN_POLY_AREA_M2]
    lakes_out = gpd.GeoDataFrame({
        "habitat_class": "open_water",
        "area_m2": lakes.to_crs(UTM18N).geometry.area.values,
        "method": "official",
        "source": "MD iMAP Lakes (Detailed)",
    }, geometry=lakes.geometry.values, crs=WGS84)
    extra_frames.append(lakes_out)
    print(f"  +{len(lakes_out)} MD iMAP lake polygons within AOI")

    combined = gpd.pd.concat([gdf_main] + extra_frames, ignore_index=True)
    combined.to_file(official_geojson_path, driver="GeoJSON")
    print(f"official_habitat.geojson now has {len(combined)} total polygons (Chesapeake + USFWS + MD iMAP)")


def make_web_simplified(full_geojson_path: Path, web_out_path: Path, simplify_tol_m: float = 12.0) -> None:
    """Dissolves same-class polygons and simplifies aggressively for web
    display (Phase 6's Leaflet map). The full-precision version stays
    on disk (gitignored - large) for Phase 4/5's area/IoU analysis,
    which needs the real polygon detail, not this display copy."""
    gdf = gpd.read_file(full_geojson_path)
    gdf_utm = gdf.to_crs(UTM18N)
    dissolved = gdf_utm.dissolve(by="habitat_class", aggfunc={"area_m2": "sum"})
    dissolved = dissolved.reset_index()
    dissolved["geometry"] = dissolved.geometry.simplify(simplify_tol_m, preserve_topology=True)
    dissolved["method"] = "official"
    dissolved.to_crs(WGS84).to_file(web_out_path, driver="GeoJSON")
    print(f"wrote web-display version {web_out_path} ({len(dissolved)} dissolved polygons)")


def main() -> None:
    official_path = build_official_habitat()
    vector_path = vectorize_official(official_path)
    merge_vector_sources(vector_path)
    WEB_DIR.mkdir(parents=True, exist_ok=True)
    make_web_simplified(vector_path, WEB_DIR / "official_habitat_web.geojson")
    log_source()


if __name__ == "__main__":
    main()
