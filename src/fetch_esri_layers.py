"""
fetch_esri_layers.py
---------------------
Fetches real public ArcGIS REST FeatureServer/MapServer layers clipped to
a radius around an airport, saves each as GeoJSON under data/raw/, and
appends a provenance record (source URL, fetch date, feature count) to
data/SOURCES.md.

Every endpoint below was tested live with an f=geojson query before being
added here - see data/SOURCES.md for which endpoints returned data and
which were tried and failed/unavailable at fetch time. Only endpoints
confirmed to return real features belong in LAYERS.

Usage:
    python src/fetch_esri_layers.py

Not wired into any pipeline - this is a standalone, rerunnable fetch
script, matching birdstrikegeo/geo/arcgis_adapter.py's existing
"public layer, anonymous GeoJSON query, no credentials" approach.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = REPO_ROOT / "data" / "raw"
SOURCES_MD = REPO_ROOT / "data" / "SOURCES.md"

# Massey Aerodrome (MD1) airport reference point - verified against
# AirNav, AirportGuide and Wikipedia, all of which independently report
# the same figure (39-17-57.70N 075-47-57.80W). See docs/OVERNIGHT_REPORT.md
# for why this was not cross-checked against a live FAA ADDS ArcGIS layer
# (none could be reached at fetch time).
MD1_ARP = (-75.799389, 39.299361)  # (lon, lat)
RADIUS_KM = 13.0


def _envelope_around(lon: float, lat: float, radius_km: float) -> str:
    """A WGS84 bounding-box envelope string wide enough to contain a
    radius_km circle around (lon, lat); callers clip to the exact circle
    themselves after fetching (ArcGIS REST queries accept an envelope,
    not an arbitrary circle, without a lot of extra geometry plumbing)."""
    lat_deg = radius_km / 111.0
    lon_deg = radius_km / (111.320 * abs(__import__("math").cos(__import__("math").radians(lat))))
    return f"{lon - lon_deg},{lat - lat_deg},{lon + lon_deg},{lat + lat_deg}"


@dataclass
class EsriLayer:
    name: str  # output filename stem
    title: str  # human-readable title for SOURCES.md
    query_url: str  # .../FeatureServer/<id>/query or .../MapServer/<id>/query
    attribution: str


# Only endpoints confirmed live (HTTP 200 + real features within 13 km of
# MD1) as of the fetch date below. Endpoints that failed are NOT listed
# here - see data/SOURCES.md "Tried and failed" section instead.
LAYERS = [
    EsriLayer(
        name="md_protected_lands_near_md1",
        title="Maryland iMAP - Protected Lands (DNR Owned Lands and Conservation Easements), incl. Millington WMA",
        query_url="https://mdgeodata.md.gov/imap/rest/services/Environment/MD_ProtectedLands/FeatureServer/0/query",
        attribution="MD iMAP, DNR, MDP, MDA",
    ),
    EsriLayer(
        name="usfws_wetlands_near_md1",
        title="USFWS National Wetlands Inventory (Wetlands Mapper REST service)",
        query_url="https://fwspublicservices.wim.usgs.gov/wetlandsmapservice/rest/services/Wetlands/MapServer/0/query",
        attribution="U.S. Fish & Wildlife Service, National Wetlands Inventory",
    ),
    EsriLayer(
        name="md_rivers_streams_generalized_near_md1",
        title="Maryland iMAP - Rivers and Streams (Generalized)",
        query_url="https://mdgeodata.md.gov/imap/rest/services/Hydrology/MD_Waterbodies/FeatureServer/0/query",
        attribution="MD iMAP, DNR, SHA, USGS",
    ),
    EsriLayer(
        name="md_lakes_detailed_near_md1",
        title="Maryland iMAP - Lakes (Detailed)",
        query_url="https://mdgeodata.md.gov/imap/rest/services/Hydrology/MD_Waterbodies/FeatureServer/3/query",
        attribution="MD iMAP, DNR, SHA, USGS",
    ),
]

# Endpoints that were tested but did NOT return usable data at fetch
# time, kept here (not queried) purely so the next run doesn't have to
# rediscover that they failed. Re-test before re-adding to LAYERS.
KNOWN_UNAVAILABLE = [
    ("https://geodata.md.gov/imap/rest/services/Hydrology/MD_Wetlands/MapServer", "HTTP 503 'Site Maintenance' at fetch time"),
    ("https://geo.dot.gov/server/rest/services/hosted/Airports_/FeatureServer/0", "HTTP 200 but payload is a server-side error: 'The connection attempt failed.'"),
]


def fetch_layer(
    layer: EsriLayer,
    lon: float,
    lat: float,
    radius_km: float,
    page_size: int = 1000,
    max_total_features: int = 6000,
) -> dict:
    """
    Paginates on the server's own exceededTransferLimit flag, not on
    "got fewer than page_size back" - some public ArcGIS services cap
    resultRecordCount below what you request (e.g. the USFWS Wetlands
    Mapper service silently returns 500 even when 1000 is requested),
    which would otherwise look like "last page" and silently truncate
    the layer with no error.

    Stops after max_total_features even if more remain (some layers,
    e.g. NWI wetland fragments over farmland/tidal marsh, return many
    thousands of tiny polygons in a 13 km radius - this is a map-display
    extract, not a scientific one, and the caller is told via the
    returned "truncated" flag so it can say so in data/SOURCES.md).
    """
    envelope = _envelope_around(lon, lat, radius_km)
    all_features: list[dict] = []
    offset = 0
    truncated = False
    while True:
        params = {
            "where": "1=1",
            "outFields": "*",
            "geometry": envelope,
            "geometryType": "esriGeometryEnvelope",
            "inSR": 4326,
            "spatialRel": "esriSpatialRelIntersects",
            "f": "geojson",
            "resultOffset": offset,
            "resultRecordCount": page_size,
        }
        resp = requests.get(layer.query_url, params=params, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
        if "error" in payload:
            raise RuntimeError(f"{layer.name}: ArcGIS error {payload['error']}")
        features = payload.get("features", [])
        all_features.extend(features)
        returned = len(features)
        exceeded = payload.get("exceededTransferLimit", False)
        if not exceeded and returned < page_size:
            break
        if returned == 0:
            break
        offset += returned
        if len(all_features) >= max_total_features:
            truncated = True
            break

    return {"type": "FeatureCollection", "features": all_features, "truncated": truncated}


def append_sources_record(layer: EsriLayer, feature_count: int, out_path: Path, truncated: bool) -> None:
    SOURCES_MD.parent.mkdir(parents=True, exist_ok=True)
    header = "# Data Sources\n\nFetched by `src/fetch_esri_layers.py` unless noted otherwise.\n\n"
    if not SOURCES_MD.exists():
        SOURCES_MD.write_text(header)
    existing = SOURCES_MD.read_text()
    truncation_note = (
        f"- **Note:** capped at {feature_count} features for this map-display extract; "
        "more exist in the live service - this is not a complete scientific extract.\n"
        if truncated
        else ""
    )
    entry = (
        f"\n## {layer.title}\n\n"
        f"- **Source URL:** {layer.query_url}\n"
        f"- **Fetch date:** {dt.date.today().isoformat()}\n"
        f"- **Clip:** {RADIUS_KM} km envelope around Massey Aerodrome (MD1) ARP {MD1_ARP}\n"
        f"- **Features returned:** {feature_count}\n"
        f"{truncation_note}"
        f"- **Attribution:** {layer.attribution}\n"
        f"- **Saved to:** `{out_path.relative_to(REPO_ROOT)}` (gitignored - re-run this script to regenerate)\n"
    )
    if layer.title not in existing:
        SOURCES_MD.write_text(existing + entry)


def main() -> None:
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    lon, lat = MD1_ARP
    for layer in LAYERS:
        print(f"Fetching {layer.title} ...")
        try:
            collection = fetch_layer(layer, lon, lat, RADIUS_KM)
        except Exception as exc:  # noqa: BLE001 - log and continue to the next layer
            print(f"  FAILED: {exc}")
            continue
        truncated = collection.pop("truncated", False)
        out_path = DATA_RAW / f"{layer.name}.geojson"
        out_path.write_text(json.dumps(collection))
        n = len(collection["features"])
        print(f"  saved {n} feature(s) to {out_path}" + (" (truncated)" if truncated else ""))
        append_sources_record(layer, n, out_path, truncated)

    if KNOWN_UNAVAILABLE:
        print("\nSkipped (known unavailable at last check - edit this script to retest):")
        for url, reason in KNOWN_UNAVAILABLE:
            print(f"  - {url}: {reason}")


if __name__ == "__main__":
    main()
