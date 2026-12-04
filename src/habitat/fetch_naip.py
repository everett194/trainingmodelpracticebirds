"""
fetch_naip.py
-------------
Fetches the most recent leaf-on NAIP imagery (4-band RGB+NIR) covering
the MD1 5 km AOI from Microsoft's Planetary Computer STAC API, mosaics
it, clips to the AOI, and writes a single working raster plus PNG
quicklooks.

Resolution note (documented, not hidden): native NAIP for this 2023
acquisition is 0.3 m/pixel. Mosaicking + holding the full ~10 km x
10 km AOI bounding box at native resolution is >1 GB of uint8 pixels
and impractical for this machine/session to process end-to-end
multiple times (clip, NDVI/NDWI, model inference, vectorization). This
script resamples the AOI mosaic to NAIP_WORKING_RES_M (1.0 m/pixel) for
all of Phases 2-5's raster analysis - still fine detail for a 5 km
airport-habitat study and well under the >200 m^2 polygon-simplification
floor the task sets for Phase 3's vectorized output. Where small
training/test *tiles* are sampled directly from the source COGs (Phase
3), those are read at a resolution chosen there, independent of this
working mosaic - see src/habitat/train_model.py.

Esri World Imagery is NOT used here or anywhere in this module - it is
display-basemap-only per the task's own ground rules. NAIP is public
domain (USDA FSA) and is the only imagery used for any ML/analysis.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import planetary_computer
import pystac_client
import rasterio
from rasterio.enums import Resampling
from rasterio.merge import merge
from rasterio.mask import mask
from rasterio.warp import calculate_default_transform, reproject
from shapely.geometry import Point, mapping
import pyproj
from shapely.ops import transform as shp_transform

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GEO_DIR = REPO_ROOT / "data" / "geo" / "md1"
RASTER_DIR = REPO_ROOT / "data" / "raster" / "md1"
IMG_DIR = REPO_ROOT / "docs" / "img"

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
NAIP_WORKING_RES_M = 1.0
UTM18N = "EPSG:32618"
WGS84 = "EPSG:4326"

ARP = (39.299361, -75.799389)  # (lat, lon) - see src/habitat/geometry.py
AOI_RADIUS_M = 5000.0

# Chosen after inspecting the STAC search results for this AOI on
# 2026-11-30: all of these carry the SAME acquisition date (2023-07-11),
# the most recent NAIP cycle available for this area at fetch time, and
# together fully cover the AOI bbox. The duplicate-footprint DE tiles
# for the md_m_3907542_se/ne quad (which NAIP's state-by-state delivery
# also ships under the `de` prefix for this MD/DE border quad) are
# intentionally excluded - redundant with the md_* versions of the same
# footprint, same date.
NAIP_ITEM_IDS = [
    "md_m_3907542_sw_18_030_20230711_20231018",
    "md_m_3907542_se_18_030_20230711_20231018",
    "md_m_3907542_nw_18_030_20230711_20231018",
    "md_m_3907542_ne_18_030_20230711_20231018",
    "de_m_3907543_sw_18_030_20230711_20230919",
    "de_m_3907543_nw_18_030_20230711_20230919",
]
NAIP_ACQUISITION_DATE = "2023-07-11"


def _aoi_geom_utm():
    transformer = pyproj.Transformer.from_crs(WGS84, UTM18N, always_xy=True)
    x, y = transformer.transform(ARP[1], ARP[0])
    return Point(x, y).buffer(AOI_RADIUS_M)


def _check_disk_space(path: Path, required_bytes: int) -> None:
    """Abort with a clear message rather than running the volume to zero.

    Added after an earlier run filled the disk mosaicking all 6 NAIP
    tiles at full tile extent (~14km x 16km) before ever clipping to
    the 5km AOI - see the bounds= fix in fetch_and_mosaic below, which
    is the actual fix; this is a backstop for any other oversized step.
    """
    path.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(path).free
    if free < required_bytes:
        raise RuntimeError(
            f"Aborting before write: only {free / 1e9:.2f} GB free at {path}, "
            f"need >= {required_bytes / 1e9:.2f} GB headroom. "
            "Free disk space and re-run src/habitat/fetch_naip.py."
        )


def fetch_and_mosaic() -> Path:
    RASTER_DIR.mkdir(parents=True, exist_ok=True)
    _check_disk_space(RASTER_DIR, required_bytes=2 * 1024**3)
    catalog = pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)

    hrefs = []
    for item_id in NAIP_ITEM_IDS:
        results = list(catalog.search(collections=["naip"], ids=[item_id]).items())
        if not results:
            raise RuntimeError(f"NAIP item not found: {item_id}")
        item = results[0]
        hrefs.append(item.assets["image"].href)
        print(f"  resolved {item_id} -> signed COG URL")

    aoi_utm = _aoi_geom_utm()
    minx, miny, maxx, maxy = aoi_utm.bounds

    # Mosaic restricted to the AOI bounding box via merge(bounds=...) -
    # the earlier version merged all 6 tiles at their FULL extent
    # (~14km x 16km, covering area far beyond the 5km AOI) before any
    # clipping happened, which is what filled the disk. Passing bounds
    # here means rasterio never materializes more than the AOI needs.
    srcs = [rasterio.open(h) for h in hrefs]
    mosaic, mosaic_transform = merge(
        srcs, res=(NAIP_WORKING_RES_M, NAIP_WORKING_RES_M),
        bounds=(minx, miny, maxx, maxy),
    )
    mosaic_crs = srcs[0].crs
    for s in srcs:
        s.close()
    print("AOI-bounded mosaic shape:", mosaic.shape, "crs:", mosaic_crs)

    # Reproject to UTM18N at the working resolution if the source CRS
    # differs (NAIP COGs here are already UTM zone 18N, so this branch
    # is a no-op safety net in practice - confirmed by the crs print
    # above matching EPSG:32618).
    if mosaic_crs.to_epsg() != 32618:
        dst_transform, width, height = calculate_default_transform(
            mosaic_crs, UTM18N, mosaic.shape[2], mosaic.shape[1],
            *rasterio.transform.array_bounds(mosaic.shape[1], mosaic.shape[2], mosaic_transform),
            resolution=(NAIP_WORKING_RES_M, NAIP_WORKING_RES_M),
        )
        dst_arr = np.zeros((mosaic.shape[0], height, width), dtype=mosaic.dtype)
        for b in range(mosaic.shape[0]):
            reproject(
                source=mosaic[b], destination=dst_arr[b],
                src_transform=mosaic_transform, src_crs=mosaic_crs,
                dst_transform=dst_transform, dst_crs=UTM18N,
                resampling=Resampling.bilinear,
            )
        full_arr, full_transform = dst_arr, dst_transform
        del mosaic
    else:
        full_arr, full_transform = mosaic, mosaic_transform

    # Clip to the circular AOI (now operating on an array that was
    # already bounded to the AOI bbox, so this just applies the exact
    # circular mask rather than the rectangular bbox approximation).
    with rasterio.io.MemoryFile() as memfile2:
        profile2 = {
            "driver": "GTiff", "height": full_arr.shape[1], "width": full_arr.shape[2],
            "count": full_arr.shape[0], "dtype": full_arr.dtype, "crs": UTM18N,
            "transform": full_transform, "nodata": 0,
        }
        with memfile2.open(**profile2) as tmp2:
            tmp2.write(full_arr)
        with memfile2.open() as src2:
            clipped, clipped_transform = mask(src2, [mapping(aoi_utm)], crop=True, nodata=0)
    del full_arr

    out_path = RASTER_DIR / "naip.tif"
    out_profile = {
        "driver": "GTiff", "height": clipped.shape[1], "width": clipped.shape[2],
        "count": clipped.shape[0], "dtype": clipped.dtype, "crs": UTM18N,
        "transform": clipped_transform, "nodata": 0,
        "compress": "lzw", "predictor": 2, "tiled": True,
    }
    with rasterio.open(out_path, "w", **out_profile) as dst:
        dst.write(clipped)
        dst.update_tags(
            acquisition_date=NAIP_ACQUISITION_DATE,
            source="Microsoft Planetary Computer STAC, collection=naip",
            resolution_m=str(NAIP_WORKING_RES_M),
            note="Resampled from native 0.3m NAIP to 1m working resolution for this AOI mosaic.",
        )
    print("wrote", out_path, clipped.shape, "compressed LZW/predictor=2")
    return out_path


def make_quicklooks(naip_path: Path) -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    with rasterio.open(naip_path) as src:
        arr = src.read()  # (4, H, W): R,G,B,NIR per NAIP convention

    def stretch(band, lo=2, hi=98):
        valid = band[band > 0]
        if valid.size == 0:
            return band.astype(np.uint8)
        plo, phi = np.percentile(valid, [lo, hi])
        out = np.clip((band.astype(np.float32) - plo) / max(phi - plo, 1e-6), 0, 1)
        return (out * 255).astype(np.uint8)

    rgb = np.stack([stretch(arr[0]), stretch(arr[1]), stretch(arr[2])], axis=-1)
    plt.figure(figsize=(8, 8))
    plt.imshow(rgb)
    plt.axis("off")
    plt.title("NAIP true color — MD1 5 km AOI (2023-07-11)")
    plt.tight_layout()
    plt.savefig(IMG_DIR / "md1_naip.png", dpi=150)
    plt.close()

    # False-color NIR: NIR-Red-Green highlights vegetation (red) and water (dark/black)
    nir_false = np.stack([stretch(arr[3]), stretch(arr[0]), stretch(arr[1])], axis=-1)
    plt.figure(figsize=(8, 8))
    plt.imshow(nir_false)
    plt.axis("off")
    plt.title("NAIP false-color NIR — MD1 5 km AOI (vegetation=red, water=dark)")
    plt.tight_layout()
    plt.savefig(IMG_DIR / "md1_naip_nir.png", dpi=150)
    plt.close()
    print("wrote quicklooks to", IMG_DIR)


def log_source() -> None:
    sources_md = REPO_ROOT / "data" / "SOURCES.md"
    with sources_md.open("a") as f:
        f.write(f"""
## NAIP imagery (4-band RGB+NIR) — Massey Aerodrome (MD1) 5 km AOI

- **Source:** Microsoft Planetary Computer STAC API, collection `naip`, items: {", ".join(NAIP_ITEM_IDS)}
- **Acquisition date:** {NAIP_ACQUISITION_DATE} (most recent NAIP cycle for this area as of fetch)
- **Fetch date:** 2026-11-30
- **Working resolution:** resampled to {NAIP_WORKING_RES_M} m/pixel for the AOI mosaic (native source resolution: 0.3 m/pixel) — documented tradeoff for tractable processing on this machine, see `src/habitat/fetch_naip.py` module docstring.
- **License:** NAIP imagery is public domain (USDA Farm Service Agency).
- **Saved to:** `data/raster/md1/naip.tif` (gitignored — large raster; re-run `python -m src.habitat.fetch_naip` to regenerate), quicklooks at `docs/img/md1_naip.png` and `docs/img/md1_naip_nir.png` (committed, small PNGs).
- **Esri World Imagery is NOT used for any analysis in this project — display-basemap only, per this task's ground rules and licensing terms.**
""")
    print("logged NAIP source to data/SOURCES.md")


def main() -> None:
    naip_path = fetch_and_mosaic()
    make_quicklooks(naip_path)
    log_source()


if __name__ == "__main__":
    main()
