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


def fetch_and_mosaic() -> Path:
    RASTER_DIR.mkdir(parents=True, exist_ok=True)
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

    srcs = [rasterio.open(h) for h in hrefs]
    mosaic, mosaic_transform = merge(srcs, res=(NAIP_WORKING_RES_M, NAIP_WORKING_RES_M))
    mosaic_crs = srcs[0].crs
    for s in srcs:
        s.close()
    print("raw mosaic shape:", mosaic.shape, "crs:", mosaic_crs)

    # Reproject mosaic to UTM18N at the working resolution if the source
    # CRS differs (NAIP COGs are typically already UTM for their zone,
    # but the DE/MD tiles share zone 18N here so this is mostly a no-op
    # safety net).
    with rasterio.io.MemoryFile() as memfile:
        profile = {
            "driver": "GTiff",
            "height": mosaic.shape[1],
            "width": mosaic.shape[2],
            "count": mosaic.shape[0],
            "dtype": mosaic.dtype,
            "crs": mosaic_crs,
            "transform": mosaic_transform,
        }
        with memfile.open(**profile) as tmp:
            tmp.write(mosaic)

        with memfile.open() as src:
            if src.crs.to_epsg() != 32618:
                dst_transform, width, height = calculate_default_transform(
                    src.crs, UTM18N, src.width, src.height, *src.bounds,
                    resolution=(NAIP_WORKING_RES_M, NAIP_WORKING_RES_M),
                )
                dst_arr = np.zeros((src.count, height, width), dtype=src.dtypes[0])
                for b in range(1, src.count + 1):
                    reproject(
                        source=rasterio.band(src, b),
                        destination=dst_arr[b - 1],
                        src_transform=src.transform, src_crs=src.crs,
                        dst_transform=dst_transform, dst_crs=UTM18N,
                        resampling=Resampling.bilinear,
                    )
                full_arr, full_transform = dst_arr, dst_transform
            else:
                full_arr, full_transform = src.read(), src.transform

    # Clip to the circular AOI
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

    out_path = RASTER_DIR / "naip.tif"
    out_profile = {
        "driver": "GTiff", "height": clipped.shape[1], "width": clipped.shape[2],
        "count": clipped.shape[0], "dtype": clipped.dtype, "crs": UTM18N,
        "transform": clipped_transform, "nodata": 0, "compress": "lzw",
    }
    with rasterio.open(out_path, "w", **out_profile) as dst:
        dst.write(clipped)
        dst.update_tags(
            acquisition_date=NAIP_ACQUISITION_DATE,
            source="Microsoft Planetary Computer STAC, collection=naip",
            resolution_m=str(NAIP_WORKING_RES_M),
            note="Resampled from native 0.3m NAIP to 1m working resolution for this AOI mosaic.",
        )
    print("wrote", out_path, clipped.shape)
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
