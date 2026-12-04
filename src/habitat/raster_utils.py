"""
raster_utils.py
----------------
Shared helpers for fetching a NAIP + Chesapeake-land-use pair of
rasters, pixel-aligned to the same grid, for an arbitrary square box
(used both for the MD1 AOI itself and for Phase 3's training boxes,
which must sit outside the AOI).
"""

from __future__ import annotations

import numpy as np
import planetary_computer
import pystac_client
import pyproj
import rasterio
from rasterio.enums import Resampling
from rasterio.merge import merge
from rasterio.warp import reproject, transform_bounds

from habitat.schema import CHESAPEAKE_LU_MAP, remap_raster

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
UTM18N = "EPSG:32618"
WGS84 = "EPSG:4326"


def box_wgs84_bbox(center_lat: float, center_lon: float, half_size_m: float) -> list[float]:
    tf = pyproj.Transformer.from_crs(WGS84, UTM18N, always_xy=True)
    tfi = pyproj.Transformer.from_crs(UTM18N, WGS84, always_xy=True)
    x, y = tf.transform(center_lon, center_lat)
    minx, miny = tfi.transform(x - half_size_m, y - half_size_m)
    maxx, maxy = tfi.transform(x + half_size_m, y + half_size_m)
    return [min(minx, maxx), min(miny, maxy), max(minx, maxx), max(miny, maxy)]


def _target_grid(center_lat: float, center_lon: float, half_size_m: float, res_m: float):
    tf = pyproj.Transformer.from_crs(WGS84, UTM18N, always_xy=True)
    x, y = tf.transform(center_lon, center_lat)
    minx, maxy = x - half_size_m, y + half_size_m
    size = int(round(2 * half_size_m / res_m))
    transform = rasterio.transform.from_origin(minx, maxy, res_m, res_m)
    return transform, size, size


def fetch_naip_box(center_lat: float, center_lon: float, half_size_m: float, res_m: float = 1.0,
                    datetime_range: str = "2023-01-01/2023-12-31") -> tuple[np.ndarray, rasterio.Affine, int, int]:
    bbox = box_wgs84_bbox(center_lat, center_lon, half_size_m)
    catalog = pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)
    items = list(catalog.search(collections=["naip"], bbox=bbox, datetime=datetime_range, limit=20).items())
    if not items:
        raise RuntimeError(f"No NAIP items found for box at ({center_lat},{center_lon})")
    # keep the most recent date present, drop duplicate-footprint mirrors
    latest_date = max(it.datetime for it in items)
    items = [it for it in items if it.datetime == latest_date]
    hrefs = [it.assets["image"].href for it in items]

    srcs = [rasterio.open(h) for h in hrefs]
    mosaic, mosaic_transform = merge(srcs, res=(res_m, res_m))
    mosaic_crs = srcs[0].crs
    for s in srcs:
        s.close()

    dst_transform, width, height = _target_grid(center_lat, center_lon, half_size_m, res_m)
    out = np.zeros((4, height, width), dtype=mosaic.dtype)
    for b in range(4):
        reproject(
            source=mosaic[b], destination=out[b],
            src_transform=mosaic_transform, src_crs=mosaic_crs,
            dst_transform=dst_transform, dst_crs=UTM18N,
            resampling=Resampling.bilinear,
        )
    return out, dst_transform, height, width


def fetch_chesapeake_lu_box(center_lat: float, center_lon: float, half_size_m: float,
                             ref_transform, ref_height: int, ref_width: int) -> np.ndarray:
    bbox = box_wgs84_bbox(center_lat, center_lon, half_size_m)
    catalog = pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)
    items = list(catalog.search(collections=["chesapeake-lu"], bbox=bbox, limit=20).items())
    if not items:
        raise RuntimeError(f"No chesapeake-lu items found for box at ({center_lat},{center_lon})")
    hrefs = [it.assets["data"].href for it in items]

    srcs = [rasterio.open(h) for h in hrefs]
    mosaic, mosaic_transform = merge(srcs, resampling=Resampling.nearest)
    mosaic_crs = srcs[0].crs
    for s in srcs:
        s.close()

    out = np.zeros((ref_height, ref_width), dtype=mosaic.dtype)
    reproject(
        source=mosaic[0], destination=out,
        src_transform=mosaic_transform, src_crs=mosaic_crs,
        dst_transform=ref_transform, dst_crs=UTM18N,
        resampling=Resampling.nearest,
    )
    return remap_raster(out, CHESAPEAKE_LU_MAP)


def compute_features(naip: np.ndarray) -> np.ndarray:
    """naip: (4, H, W) uint8/uint16 array -> (9, H, W) float32 feature stack:
    R, G, B, NIR, NDVI, NDWI, and local std-dev texture for R/NIR/gray."""
    from scipy.ndimage import uniform_filter

    naip = naip.astype(np.float32)
    r, g, b, nir = naip[0], naip[1], naip[2], naip[3]
    eps = 1e-6
    ndvi = (nir - r) / (nir + r + eps)
    ndwi = (g - nir) / (g + nir + eps)

    def local_std(band, win=5):
        mean = uniform_filter(band, size=win)
        mean_sq = uniform_filter(band * band, size=win)
        var = np.clip(mean_sq - mean * mean, 0, None)
        return np.sqrt(var)

    gray = (r + g + b) / 3.0
    tex_nir = local_std(nir)
    tex_gray = local_std(gray)

    return np.stack([r, g, b, nir, ndvi, ndwi, tex_nir, tex_gray], axis=0)


FEATURE_NAMES = ["R", "G", "B", "NIR", "NDVI", "NDWI", "texture_NIR", "texture_gray"]


def simplify_for_display(geom, max_points=8000, tolerances=(20.0, 60.0, 150.0, 400.0, 1000.0)):
    """Escalates simplify tolerance until a geometry's vertex count is
    under max_points, falling back to a convex hull as a last resort.
    Needed because some of this project's model-derived polygons are
    single, genuinely huge connected blobs - one measured at 155k
    points even after a 20m simplify, not a bug, just how fragmented
    the per-pixel classifier's true boundary is. Used for DISPLAY
    geometry only; full-precision boundaries always live in the
    gitignored data/geo/md1/*_ranked.geojson / *_habitat.geojson files."""
    for tol in tolerances:
        g = geom.simplify(tol, preserve_topology=True)
        npts = sum(
            len(p.exterior.coords) + sum(len(r.coords) for r in p.interiors)
            for p in (g.geoms if g.geom_type == "MultiPolygon" else [g])
        )
        if npts <= max_points:
            return g
    return geom.convex_hull
