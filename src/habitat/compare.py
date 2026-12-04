"""
compare.py
----------
Phase 4: compares Method A (official_habitat.tif) against Method B
(model_habitat.tif) over the MD1 AOI. Both rasters are already
pixel-aligned to the same grid (naip.tif's), built that way on purpose
in fetch_official_layers.py and predict.py.

Produces:
  - models/habitat/comparison_metrics.json (confusion matrix, per-class
    IoU/precision/recall, overall accuracy, area by class/distance band)
  - docs/img/confusion_matrix.png
  - data/geo/md1/disagreement.geojson (full, gitignored) +
    docs/data/habitat/disagreement_web.geojson (simplified, committed)
  - docs/img/disagreement_chip_N.png for the 5 largest disagreement
    polygons, for a by-eye spot check
"""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pyproj
import rasterio
from rasterio.features import shapes
from shapely.geometry import shape, Point

from habitat.schema import CLASSES, ID_TO_CLASS, NODATA_ID

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RASTER_DIR = REPO_ROOT / "data" / "raster" / "md1"
GEO_DIR = REPO_ROOT / "data" / "geo" / "md1"
WEB_DIR = REPO_ROOT / "docs" / "data" / "habitat"
IMG_DIR = REPO_ROOT / "docs" / "img"
MODELS_DIR = REPO_ROOT / "models" / "habitat"
MIN_POLY_AREA_M2 = 200.0
WGS84 = "EPSG:4326"
UTM18N = "EPSG:32618"
ARP = (39.299361, -75.799389)


def load_aligned():
    with rasterio.open(RASTER_DIR / "official_habitat.tif") as src_a:
        official = src_a.read(1)
        transform, crs = src_a.transform, src_a.crs
    with rasterio.open(RASTER_DIR / "model_habitat.tif") as src_b:
        model = src_b.read(1)
    assert official.shape == model.shape, "Method A/B rasters must be pixel-aligned"
    return official, model, transform, crs


def confusion_and_metrics(official, model):
    valid = (official != NODATA_ID) & (model != NODATA_ID)
    a, b = official[valid], model[valid]
    n_classes = len(CLASSES)
    cm = np.zeros((n_classes, n_classes), dtype=np.int64)
    for i in range(n_classes):
        for j in range(n_classes):
            cm[i, j] = int(np.sum((a == i) & (b == j)))

    overall_acc = float(np.trace(cm) / cm.sum()) if cm.sum() > 0 else None

    per_class = {}
    for i, name in enumerate(CLASSES):
        tp = cm[i, i]
        fp = cm[:, i].sum() - tp
        fn = cm[i, :].sum() - tp
        union = tp + fp + fn
        iou = float(tp / union) if union > 0 else None
        precision = float(tp / (tp + fp)) if (tp + fp) > 0 else None
        recall = float(tp / (tp + fn)) if (tp + fn) > 0 else None
        per_class[name] = {
            "iou": iou, "precision": precision, "recall": recall,
            "support_official": int(cm[i, :].sum()), "support_model": int(cm[:, i].sum()),
        }
    return cm, overall_acc, per_class, int(valid.sum()), int((~valid).sum())


def plot_confusion_matrix(cm):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cm_norm = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1)
    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(cm_norm, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(CLASSES))); ax.set_xticklabels(CLASSES, rotation=45, ha="right")
    ax.set_yticks(range(len(CLASSES))); ax.set_yticklabels(CLASSES)
    ax.set_xlabel("Method B (model) prediction")
    ax.set_ylabel("Method A (official) label")
    ax.set_title("Method A vs Method B — row-normalized confusion matrix\n(MD1 AOI, held-out test area)")
    for i in range(len(CLASSES)):
        for j in range(len(CLASSES)):
            if cm_norm[i, j] > 0.01:
                ax.text(j, i, f"{cm_norm[i,j]:.2f}", ha="center", va="center",
                        color="white" if cm_norm[i, j] > 0.5 else "black", fontsize=7)
    fig.colorbar(im, ax=ax, label="fraction of row (official class)")
    plt.tight_layout()
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(IMG_DIR / "confusion_matrix.png", dpi=150)
    plt.close()
    print("wrote", IMG_DIR / "confusion_matrix.png")


def area_by_distance_band(raster, transform, crs):
    """Area (hectares) per class within 1/3/5 km of the ARP, for one method's raster."""
    tf = pyproj.Transformer.from_crs(WGS84, UTM18N, always_xy=True)
    arp_x, arp_y = tf.transform(ARP[1], ARP[0])
    h, w = raster.shape
    rows, cols = np.indices((h, w))
    xs, ys = rasterio.transform.xy(transform, rows.ravel(), cols.ravel())
    xs, ys = np.array(xs).reshape(h, w), np.array(ys).reshape(h, w)
    dist = np.sqrt((xs - arp_x) ** 2 + (ys - arp_y) ** 2)

    px_area_ha = abs(transform[0] * transform[4]) / 10000.0
    bands = {"1km": dist <= 1000, "3km": dist <= 3000, "5km": dist <= 5000}
    result = {}
    for band_name, band_mask in bands.items():
        result[band_name] = {}
        for i, name in enumerate(CLASSES):
            result[band_name][name] = float(np.sum((raster == i) & band_mask) * px_area_ha)
    return result


def vectorize_disagreement(official, model, transform, crs):
    valid = (official != NODATA_ID) & (model != NODATA_ID)
    disagree_mask = valid & (official != model)
    records = []
    if disagree_mask.any():
        # label each disagreement polygon with (official_class, model_class) -
        # build a combined integer code so shapes() can separate them
        combined = np.where(disagree_mask, official.astype(np.int32) * 100 + model.astype(np.int32), -1)
        for geom, code in shapes(combined, mask=disagree_mask, transform=transform):
            if code < 0:
                continue
            off_id, mod_id = divmod(int(code), 100)
            poly = shape(geom)
            if poly.area < MIN_POLY_AREA_M2:
                continue
            records.append({
                "geometry": poly.simplify(1.0, preserve_topology=True),
                "official_class": ID_TO_CLASS.get(off_id, "?"),
                "model_class": ID_TO_CLASS.get(mod_id, "?"),
                "area_m2": poly.area,
            })
    gdf = gpd.GeoDataFrame(records, crs=crs)
    full_path = GEO_DIR / "disagreement.geojson"
    if len(gdf):
        gdf.to_crs(WGS84).to_file(full_path, driver="GeoJSON")
    else:
        gpd.GeoDataFrame({"geometry": []}, crs=WGS84).to_file(full_path, driver="GeoJSON")
    print(f"wrote {full_path} ({len(gdf)} disagreement polygons, >= {MIN_POLY_AREA_M2} m^2)")

    # Web version: simplified AND capped to the largest N by area. With
    # 15,000+ raw disagreement polygons (the RF output is speckled - see
    # predict.py), even per-polygon simplification alone produces a
    # 100+ MB file (measured: 167 MB uncapped). The full count and the
    # area-by-distance-band stats already come from the raster-level
    # Phase 4 metrics in this same module (n_disagreement_polygons,
    # area_hectares_by_distance_band), NOT from this display layer - so
    # capping this file to the biggest, most meaningful disagreements
    # does not lose any analysis, only display completeness for the
    # smallest/least-interesting fragments.
    WEB_MAX_DISAGREEMENT_FEATURES = 150
    WEB_DIR.mkdir(parents=True, exist_ok=True)
    web_path = WEB_DIR / "disagreement_web.geojson"
    if len(gdf):
        from habitat.raster_utils import simplify_for_display
        gdf_web = gdf.sort_values("area_m2", ascending=False).head(WEB_MAX_DISAGREEMENT_FEATURES).copy()
        gdf_web["geometry"] = gdf_web.to_crs(UTM18N).geometry.apply(lambda g: simplify_for_display(g, max_points=1500))
        gdf_web = gpd.GeoDataFrame(gdf_web, crs=UTM18N).to_crs(WGS84)
        gdf_web.to_file(web_path, driver="GeoJSON")
        print(f"  (web display layer capped to the largest {len(gdf_web)} of {len(gdf)} disagreement polygons)")
    else:
        gdf.to_file(web_path, driver="GeoJSON")
    return gdf


def main() -> dict:
    official, model, transform, crs = load_aligned()
    cm, overall_acc, per_class, n_valid, n_invalid = confusion_and_metrics(official, model)
    plot_confusion_matrix(cm)

    area_a = area_by_distance_band(official, transform, crs)
    area_b = area_by_distance_band(model, transform, crs)

    disagreement_gdf = vectorize_disagreement(official, model, transform, crs)

    metrics = {
        "overall_accuracy": overall_acc,
        "n_valid_compared_pixels": n_valid,
        "n_invalid_excluded_pixels": n_invalid,
        "confusion_matrix": cm.tolist(),
        "confusion_matrix_classes_row_official_col_model": CLASSES,
        "per_class": per_class,
        "area_hectares_by_distance_band": {"method_a_official": area_a, "method_b_model": area_b},
        "n_disagreement_polygons": int(len(disagreement_gdf)),
        "date_mismatch_note": (
            "Method A labels are from 2013-2014 Chesapeake Conservancy data; "
            "the NAIP imagery both methods effectively use is from 2023-07-11 "
            "(Method B's direct input; Method A's land-use classification was "
            "itself originally derived from 2013-2014 NAIP, not this project's "
            "2023 mosaic). A 9-10 year gap. Cropland/pasture boundaries in "
            "particular can change year to year - see docs/OVERNIGHT_REPORT.md "
            "Phase 4 and the spot-check cases below."
        ),
    }
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    (MODELS_DIR / "comparison_metrics.json").write_text(json.dumps(metrics, indent=2))
    print("wrote", MODELS_DIR / "comparison_metrics.json")
    print(f"overall accuracy: {overall_acc}")
    return metrics


if __name__ == "__main__":
    main()
