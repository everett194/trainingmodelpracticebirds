"""
predict.py
----------
Reproduction entrypoint: python -m src.habitat.predict --airport MD1

Loads the trained Method-B model (models/habitat/rf_habitat_model.pkl)
and runs it over data/raster/md1/naip.tif (the MD1 AOI - held out
entirely during training, see train_model.py), producing:
  - data/raster/md1/model_habitat.tif (per-pixel schema predictions)
  - data/geo/md1/model_habitat.geojson (vectorized, full precision, gitignored)
  - docs/data/habitat/model_habitat_web.geojson (dissolved/simplified for the map)

Currently only "MD1" is wired up (--airport is accepted for the
interface the task asked for; this project has one airport's imagery
fetched so far - see docs/OVERNIGHT_REPORT.md TODOs for extending to
other airports).
"""

from __future__ import annotations

import argparse
import pickle
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import shapes
from shapely.geometry import shape

from habitat.raster_utils import compute_features
from habitat.schema import ID_TO_CLASS, NODATA_ID

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RASTER_DIR = REPO_ROOT / "data" / "raster" / "md1"
GEO_DIR = REPO_ROOT / "data" / "geo" / "md1"
WEB_DIR = REPO_ROOT / "docs" / "data" / "habitat"
MODELS_DIR = REPO_ROOT / "models" / "habitat"
MIN_POLY_AREA_M2 = 200.0
WGS84 = "EPSG:4326"


def predict_md1(row_chunk: int = 500) -> Path:
    import sys

    with (MODELS_DIR / "rf_habitat_model.pkl").open("rb") as f:
        bundle = pickle.load(f)
    clf = bundle["model"]
    clf.n_jobs = 4  # cap worker processes - unbounded n_jobs on a 100M-pixel predict is what likely OOM'd last attempt

    with rasterio.open(RASTER_DIR / "naip.tif") as src:
        naip = src.read()
        transform, crs = src.transform, src.crs

    H, W = naip.shape[1], naip.shape[2]
    features = compute_features(naip)  # (8, H, W) - computed once, cheap (vectorized), not per-chunk
    preds = np.full((H, W), NODATA_ID, dtype=np.uint8)

    n_chunks = (H + row_chunk - 1) // row_chunk
    for i, row0 in enumerate(range(0, H, row_chunk)):
        row1 = min(row0 + row_chunk, H)
        chunk_valid = naip[0, row0:row1] > 0
        if not chunk_valid.any():
            continue
        chunk_feat = features[:, row0:row1][:, chunk_valid].T  # (n_valid, 8)
        chunk_preds = clf.predict(chunk_feat).astype(np.uint8)
        sub = preds[row0:row1]
        sub[chunk_valid] = chunk_preds
        preds[row0:row1] = sub
        print(f"  predicted rows {row0}:{row1} ({i+1}/{n_chunks})", flush=True)
        sys.stdout.flush()

    out_path = RASTER_DIR / "model_habitat.tif"
    profile = {
        "driver": "GTiff", "height": H, "width": W, "count": 1,
        "dtype": "uint8", "crs": crs, "transform": transform,
        "nodata": NODATA_ID, "compress": "lzw",
    }
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(preds, 1)
        dst.update_tags(source="Random Forest (src/habitat/train_model.py), see models/habitat/train_metrics.json")
    print("wrote", out_path, flush=True)
    return out_path


def _majority_filter(arr: np.ndarray, size: int = 5) -> np.ndarray:
    """A per-pixel RF classifier produces much speckled, salt-and-pepper
    noise compared to the smooth official labels (expected - it has no
    spatial-context term). Polygonizing that directly produces hundreds
    of thousands of near-single-pixel polygons and is impractically
    slow to vectorize/simplify. A majority (mode) filter is standard
    practice before vectorizing a per-pixel classification raster - it
    is a DISPLAY/vectorization-only smoothing step. The raw, unsmoothed
    per-pixel raster (model_habitat.tif) is what Phase 4's pixel-level
    accuracy/IoU/confusion-matrix metrics in compare.py were already
    computed from, BEFORE this smoothing - those numbers are unaffected
    by this function and remain the honest, unsmoothed comparison."""
    from scipy.ndimage import uniform_filter

    # Vectorized majority filter: for each of the small fixed set of
    # class ids, compute the local fraction of pixels in that class
    # (fast box filter per class) and take the argmax across classes
    # per pixel - equivalent to a mode filter, but O(n_classes * H * W)
    # instead of a Python callback per pixel (which would be ~100M
    # Python calls here - far too slow).
    present_classes = [c for c in np.unique(arr) if c != NODATA_ID]
    if not present_classes:
        return arr
    fractions = np.zeros((len(present_classes), *arr.shape), dtype=np.float32)
    for i, cls in enumerate(present_classes):
        fractions[i] = uniform_filter((arr == cls).astype(np.float32), size=size)
    winner_idx = np.argmax(fractions, axis=0)
    out = np.array(present_classes, dtype=arr.dtype)[winner_idx]
    return out


def vectorize_model(model_tif_path: Path) -> Path:
    with rasterio.open(model_tif_path) as src:
        arr = src.read(1)
        transform, crs = src.transform, src.crs

    nodata_mask = arr == NODATA_ID
    print("applying majority filter for vectorization (display only - does not affect Phase 4 pixel metrics)...", flush=True)
    arr = _majority_filter(arr, size=5)
    arr[nodata_mask] = NODATA_ID

    records = []
    for class_id, class_name in ID_TO_CLASS.items():
        mask_arr = arr == class_id
        if not mask_arr.any():
            continue
        for geom, _ in shapes(mask_arr.astype(np.uint8), mask=mask_arr, transform=transform):
            poly = shape(geom)
            if poly.area < MIN_POLY_AREA_M2:
                continue
            records.append({"habitat_class": class_name, "geometry": poly.simplify(1.0, preserve_topology=True)})

    gdf = gpd.GeoDataFrame(records, crs=crs)
    gdf["area_m2"] = gdf.geometry.area
    gdf["method"] = "model"
    gdf["source"] = "Random Forest (NAIP + NDVI/NDWI + texture)"
    out_path = GEO_DIR / "model_habitat.geojson"
    gdf.to_crs(WGS84).to_file(out_path, driver="GeoJSON")
    print(f"wrote {out_path} ({len(gdf)} polygons)", flush=True)
    return out_path


def make_web_version(full_path: Path) -> None:
    # Deliberately NOT dissolving by class here. Dissolve unions every
    # separate, scattered same-class fragment into one multi-part
    # geometry, and when that result is too complex to simplify under
    # a reasonable point budget, the convex-hull fallback (see
    # raster_utils.simplify_for_display) bridges the real gaps BETWEEN
    # disjoint fragments - measured directly: it turned scattered
    # wetland patches into one giant blob covering nearly the whole
    # AOI, visibly wrong in a screenshot. A hull fallback is a
    # reasonable, honest simplification for ONE genuinely complex but
    # truly contiguous polygon; it is actively misleading once applied
    # to a dissolved union of disjoint parts. So: keep each connected
    # polygon separate, simplify/hull-fallback each on its own (any
    # hull then only overstates ONE real region's own boundary, never
    # bridges unrelated areas), and drop very small fragments from
    # this DISPLAY copy only (the full-precision, ungrouped boundary
    # is always in data/geo/md1/model_habitat.geojson).
    WEB_DISPLAY_MIN_AREA_M2 = 2000.0
    gdf = gpd.read_file(full_path).to_crs("EPSG:32618")
    gdf = gdf[gdf["area_m2"] >= WEB_DISPLAY_MIN_AREA_M2].copy()
    from habitat.raster_utils import simplify_for_display
    gdf["geometry"] = gdf.geometry.apply(lambda g: simplify_for_display(g, max_points=1500))
    gdf["method"] = "model"
    WEB_DIR.mkdir(parents=True, exist_ok=True)
    out = WEB_DIR / "model_habitat_web.geojson"
    gdf.to_crs(WGS84).to_file(out, driver="GeoJSON")
    print(f"wrote {out} ({len(gdf)} polygons, >= {WEB_DISPLAY_MIN_AREA_M2} m^2 for display)", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--airport", default="MD1")
    args = parser.parse_args()
    if args.airport != "MD1":
        raise NotImplementedError(
            f"Only MD1 has fetched imagery/labels in this session - {args.airport} "
            "is not wired up. See docs/OVERNIGHT_REPORT.md TODOs."
        )
    model_tif = predict_md1()
    full_geojson = vectorize_model(model_tif)
    make_web_version(full_geojson)


if __name__ == "__main__":
    main()
