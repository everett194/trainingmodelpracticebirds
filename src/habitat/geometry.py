"""
geometry.py
-----------
Airport-reference geometry for the MD1 satellite-habitat-analysis task:
area of interest (AOI), runway polygon/centerline, and illustrative
approach/departure corridors.

Coordinates verified two independent ways (see docs/OVERNIGHT_REPORT.md
Phase 0): (1) against this repo's existing MD1 values in
src/fetch_esri_layers.py / docs/index.html, themselves cross-checked
last session against AirNav, AirportGuide and Wikipedia; (2) by
converting the DMS figures the user supplied in this task's own prompt
to decimal degrees and confirming they match to within 0.05 m. A fresh
attempt to reach a live FAA ADDS ArcGIS airport/runway endpoint for a
third, independent source again failed (see fetch_faa_airport.py) -
same outcome as last session.

All projected geometry uses EPSG:32618 (UTM zone 18N), the correct UTM
zone for Kent County, MD (-75.8 longitude).
"""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import transform
import pyproj

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GEO_DIR = REPO_ROOT / "data" / "geo" / "md1"

WGS84 = "EPSG:4326"
UTM18N = "EPSG:32618"

# (lat, lon) - matches docs/index.html and src/fetch_esri_layers.py
ARP = (39.299361, -75.799389)
RWY02_END = (39.295364, -75.800706)
RWY20_END = (39.303342, -75.798056)

RUNWAY_LENGTH_FT = 3000
RUNWAY_WIDTH_FT = 100
FT_TO_M = 0.3048

AOI_RADIUS_M = 5000.0
CORRIDOR_LENGTH_M = 3000.0
# Runway 02/20 is a narrow turf strip; FAA AC 150/5300-13B typical GA
# runway-protection-zone widths run a few hundred feet at the inner end
# widening further out. We did not find an MD1-specific RPZ diagram, so
# the corridor width below is explicitly illustrative, not a sourced
# RPZ/approach-surface boundary - labeled as such everywhere it's shown.
CORRIDOR_HALF_WIDTH_M = 250.0


def _to_utm(lon: float, lat: float) -> tuple[float, float]:
    transformer = pyproj.Transformer.from_crs(WGS84, UTM18N, always_xy=True)
    return transformer.transform(lon, lat)


def _to_wgs84_geom(geom):
    transformer = pyproj.Transformer.from_crs(UTM18N, WGS84, always_xy=True)
    return transform(lambda x, y: transformer.transform(x, y), geom)


def build_aoi() -> gpd.GeoDataFrame:
    """5 km buffer around the ARP, computed in UTM18N, returned in WGS84
    (for web display) with the UTM version also written to disk for any
    downstream raster/vector work that wants a projected CRS directly."""
    arp_x, arp_y = _to_utm(ARP[1], ARP[0])
    aoi_utm = Point(arp_x, arp_y).buffer(AOI_RADIUS_M)
    gdf_utm = gpd.GeoDataFrame(
        {"name": ["md1_aoi_5km"], "radius_m": [AOI_RADIUS_M]},
        geometry=[aoi_utm],
        crs=UTM18N,
    )
    gdf_wgs84 = gdf_utm.to_crs(WGS84)
    return gdf_wgs84, gdf_utm


def build_runway() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Runway centerline + rectangular polygon (3000 x 100 ft), built in
    UTM18N so the width/length are real metric distances, then
    reprojected to WGS84 for display."""
    x1, y1 = _to_utm(RWY02_END[1], RWY02_END[0])
    x2, y2 = _to_utm(RWY20_END[1], RWY20_END[0])
    centerline = LineString([(x1, y1), (x2, y2)])

    import math

    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length  # unit vector along runway
    px, py = -uy, ux  # perpendicular unit vector

    half_w = (RUNWAY_WIDTH_FT * FT_TO_M) / 2.0
    corners = [
        (x1 + px * half_w, y1 + py * half_w),
        (x2 + px * half_w, y2 + py * half_w),
        (x2 - px * half_w, y2 - py * half_w),
        (x1 - px * half_w, y1 - py * half_w),
    ]
    runway_poly = Polygon(corners)

    centerline_gdf = gpd.GeoDataFrame(
        {"name": ["rwy_02_20_centerline"], "length_ft_nominal": [RUNWAY_LENGTH_FT]},
        geometry=[centerline],
        crs=UTM18N,
    ).to_crs(WGS84)
    poly_gdf = gpd.GeoDataFrame(
        {
            "name": ["rwy_02_20_polygon"],
            "length_ft": [RUNWAY_LENGTH_FT],
            "width_ft": [RUNWAY_WIDTH_FT],
        },
        geometry=[runway_poly],
        crs=UTM18N,
    ).to_crs(WGS84)
    return centerline_gdf, poly_gdf, (x1, y1), (x2, y2), (ux, uy), (px, py)


def build_corridors(end1, end2, unit_vec, perp_vec) -> gpd.GeoDataFrame:
    """Illustrative approach/departure corridors: a rectangle extending
    CORRIDOR_LENGTH_M beyond each runway end, in the direction away from
    the runway. Explicitly labeled illustrative - not a sourced RPZ or
    obstacle/approach-surface boundary (see module docstring)."""
    ux, uy = unit_vec
    px, py = perp_vec
    half_w = CORRIDOR_HALF_WIDTH_M

    rows = []
    for end_name, end_pt, direction in [
        ("rwy02_approach_departure", end1, (-ux, -uy)),  # beyond RWY02 end
        ("rwy20_approach_departure", end2, (ux, uy)),  # beyond RWY20 end
    ]:
        ex, ey = end_pt
        dx, dy = direction
        far_x, far_y = ex + dx * CORRIDOR_LENGTH_M, ey + dy * CORRIDOR_LENGTH_M
        corners = [
            (ex + px * half_w, ey + py * half_w),
            (far_x + px * half_w, far_y + py * half_w),
            (far_x - px * half_w, far_y - py * half_w),
            (ex - px * half_w, ey - py * half_w),
        ]
        rows.append({"name": end_name, "geometry": Polygon(corners)})

    gdf_utm = gpd.GeoDataFrame(rows, crs=UTM18N)
    gdf_utm["illustrative"] = True
    gdf_utm["label"] = "Illustrative corridor (not a sourced RPZ/approach-surface boundary)"
    return gdf_utm.to_crs(WGS84)


def main() -> None:
    GEO_DIR.mkdir(parents=True, exist_ok=True)

    aoi_wgs84, aoi_utm = build_aoi()
    aoi_wgs84.to_file(GEO_DIR / "aoi.geojson", driver="GeoJSON")

    centerline, runway_poly, end1, end2, unit_vec, perp_vec = build_runway()
    centerline.to_file(GEO_DIR / "runway_centerline.geojson", driver="GeoJSON")
    runway_poly.to_file(GEO_DIR / "runway_polygon.geojson", driver="GeoJSON")

    corridors = build_corridors(end1, end2, unit_vec, perp_vec)
    corridors.to_file(GEO_DIR / "corridors.geojson", driver="GeoJSON")

    # Convenience: AOI bounding box in WGS84, for STAC/bbox queries
    minx, miny, maxx, maxy = aoi_wgs84.total_bounds
    (GEO_DIR / "aoi_bbox.json").write_text(
        json.dumps({"bbox": [minx, miny, maxx, maxy], "crs": "EPSG:4326"}, indent=2)
    )

    print("AOI area (km^2):", aoi_utm.geometry.area.iloc[0] / 1e6)
    print("Runway length check (m):", centerline.to_crs(UTM18N).geometry.length.iloc[0])
    print("AOI bbox (WGS84):", [minx, miny, maxx, maxy])


if __name__ == "__main__":
    main()
