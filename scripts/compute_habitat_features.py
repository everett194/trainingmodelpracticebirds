#!/usr/bin/env python3
"""
scripts/compute_habitat_features.py
------------------------------------
One-time precompute step for data/raw/habitat/habitat_features.csv --
see that file's README for why this is a script run by hand, not
something the Flask app fetches live on every request (same "read a
documented local extract, never scrape or fetch live inside the app"
convention as data/raw/operations/README.md).

For each airport in an airport set (configs/airport_sets/*.yaml),
looks up its coordinates in data/birdstrikegeo.db's `airports` table,
then reads NLCD (National Land Cover Database) pixels around that
point from Microsoft Planetary Computer's cloud-optimized GeoTIFF
mirror (https://planetarycomputer.microsoft.com/dataset/storage/nlcd --
a verified, official USGS/MRLC NLCD mirror, not a scrape of a
restricted or unofficial source) to compute:
  - water_distance_km: distance to the nearest NLCD "Open Water"
    (class 11) pixel, searched outward from the airport point.
  - wetland_ag_share_5km: share of pixels within a 5 km radius
    classified as wetland (classes 90, 95) or agriculture/pasture
    (classes 81, 82).

Requires geopandas (already in this project's environment), plus
rasterio, pystac-client, and planetary-computer -- NOT core app
dependencies, only needed to run this script:
    pip install rasterio pystac-client planetary-computer

Usage:
    python scripts/compute_habitat_features.py --airport-set eastern_shore_md
    python scripts/compute_habitat_features.py --airport-set eastern_shore_md --nlcd-year 2023
"""

from __future__ import annotations

import argparse
import math
import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

import pandas as pd  # noqa: E402

from birdstrikegeo.dashboard.airport_sets import load_airport_set  # noqa: E402

WATER_CLASS = 11
WETLAND_CLASSES = {90, 95}
AG_CLASSES = {81, 82}
RADIUS_KM = 5.0
WATER_SEARCH_RADIUS_KM = 25.0  # how far out to look before giving up on "nearest water"

DB_PATH = REPO_ROOT / "data" / "birdstrikegeo.db"
OUTPUT_PATH = REPO_ROOT / "data" / "raw" / "habitat" / "habitat_features.csv"


def _load_airport_coords(faa_lids: list[str]) -> dict[str, tuple[float, float]]:
    """{faa_lid: (lon, lat)} from the airports table, for whichever LIDs resolve."""
    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql("SELECT ident, longitude_deg, latitude_deg FROM airports", conn)
    finally:
        conn.close()
    df["ident"] = df["ident"].astype(str).str.strip().str.upper()
    by_ident = {row.ident: (row.longitude_deg, row.latitude_deg) for row in df.itertuples()}

    coords = {}
    for lid in faa_lids:
        key = lid.strip().upper()
        if key in by_ident:
            coords[lid] = by_ident[key]
        elif f"K{key}" in by_ident:
            coords[lid] = by_ident[f"K{key}"]
    return coords


def _open_nlcd_raster(nlcd_year: int):
    """
    Opens the NLCD land-cover COG for `nlcd_year` from Microsoft
    Planetary Computer's STAC catalog. Imports the optional heavy deps
    here (not at module load) so the rest of this project never needs
    them installed just to import this module.
    """
    import planetary_computer
    import pystac_client
    import rasterio

    catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1", modifier=planetary_computer.sign_inplace,
    )
    search = catalog.search(collections=["nlcd"], query={"nlcd:year": {"eq": nlcd_year}})
    items = list(search.items())
    if not items:
        raise RuntimeError(f"No NLCD STAC item found for year {nlcd_year} on Planetary Computer.")
    asset = items[0].assets["data"]
    return rasterio.open(asset.href)


def _km_to_degrees_lat(km: float) -> float:
    return km / 111.32


def _km_to_degrees_lon(km: float, at_lat_deg: float) -> float:
    return km / (111.32 * math.cos(math.radians(at_lat_deg)))


def _compute_for_point(raster, lon: float, lat: float) -> dict:
    import numpy as np
    from rasterio.windows import from_bounds

    dlat = _km_to_degrees_lat(WATER_SEARCH_RADIUS_KM)
    dlon = _km_to_degrees_lon(WATER_SEARCH_RADIUS_KM, lat)
    window = from_bounds(lon - dlon, lat - dlat, lon + dlon, lat + dlat, transform=raster.transform)
    block = raster.read(1, window=window)
    block_transform = raster.window_transform(window)

    rows, cols = np.where(block == WATER_CLASS)
    water_distance_km = None
    if len(rows) > 0:
        xs, ys = rasterio.transform.xy(block_transform, rows, cols)
        km_per_deg_lon = 1.0 / _km_to_degrees_lon(1.0, lat)
        km_per_deg_lat = 1.0 / _km_to_degrees_lat(1.0)
        dists_km = [
            math.hypot((x - lon) * km_per_deg_lon, (y - lat) * km_per_deg_lat)
            for x, y in zip(xs, ys)
        ]
        water_distance_km = min(dists_km)

    dlat5 = _km_to_degrees_lat(RADIUS_KM)
    dlon5 = _km_to_degrees_lon(RADIUS_KM, lat)
    window5 = from_bounds(lon - dlon5, lat - dlat5, lon + dlon5, lat + dlat5, transform=raster.transform)
    block5 = raster.read(1, window=window5)
    total = block5.size
    wetland_ag_count = int(np.isin(block5, list(WETLAND_CLASSES | AG_CLASSES)).sum())
    wetland_ag_share_5km = (wetland_ag_count / total) if total > 0 else None

    return {"water_distance_km": water_distance_km, "wetland_ag_share_5km": wetland_ag_share_5km}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--airport-set", default="eastern_shore_md")
    parser.add_argument("--nlcd-year", type=int, default=2023)
    parser.add_argument("--output", default=str(OUTPUT_PATH))
    args = parser.parse_args()

    airport_set = load_airport_set(REPO_ROOT / "configs" / "airport_sets" / f"{args.airport_set}.yaml")
    faa_lids = [a["faa_lid"] for a in airport_set["airports"]]
    coords = _load_airport_coords(faa_lids)
    missing = [lid for lid in faa_lids if lid not in coords]
    if missing:
        print(f"Warning: no coordinates found for {len(missing)} airports (skipped): {missing}", file=sys.stderr)

    raster = _open_nlcd_raster(args.nlcd_year)
    rows = []
    for lid, (lon, lat) in coords.items():
        try:
            features = _compute_for_point(raster, lon, lat)
        except Exception as exc:  # noqa: BLE001 - one bad airport shouldn't kill the whole run
            print(f"Warning: failed to compute habitat features for {lid}: {exc}", file=sys.stderr)
            continue
        rows.append({"airport_id": lid, **features})

    pd.DataFrame(rows, columns=["airport_id", "water_distance_km", "wetland_ag_share_5km"]).to_csv(
        args.output, index=False,
    )
    print(f"Wrote {len(rows)} airports' habitat features to {args.output}")


if __name__ == "__main__":
    main()
