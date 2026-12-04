"""
web_data.py
-----------
Loads the precomputed Phase 1-5 artifacts (GeoJSON + JSON metrics) for
the Flask /habitat route and the /api/v1/airports/<id>/habitat*
endpoints (Phase 6/7). Does no computation itself - everything here is
a read of files produced by fetch_naip.py, fetch_official_layers.py,
predict.py, train_model.py, compare.py, and zones.py.

Only MD1 has data. Every function returns None (not a fabricated
empty-but-plausible structure) when a given artifact doesn't exist, so
callers can render an honest "not available" state instead of silently
showing nothing.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GEO_DIR = REPO_ROOT / "data" / "geo" / "md1"
WEB_DIR = REPO_ROOT / "docs" / "data" / "habitat"
MODELS_DIR = REPO_ROOT / "models" / "habitat"
IMG_DIR = REPO_ROOT / "docs" / "img"

SUPPORTED_AIRPORTS = {"MD1"}

WEB_GEOJSON_PATHS = {
    "official": WEB_DIR / "official_habitat_web.geojson",
    "model": WEB_DIR / "model_habitat_web.geojson",
    "disagreement": WEB_DIR / "disagreement_web.geojson",
}
TOP10_GEOJSON_PATHS = {
    "official": WEB_DIR / "official_top10.geojson",
    "model": WEB_DIR / "model_top10.geojson",
}


def airport_supported(airport_id: str) -> bool:
    return airport_id.upper() in SUPPORTED_AIRPORTS


def load_geojson(source: str) -> dict | None:
    path = WEB_GEOJSON_PATHS.get(source)
    if not path or not path.exists():
        return None
    return json.loads(path.read_text())


def load_top10_geojson(method: str) -> dict | None:
    path = TOP10_GEOJSON_PATHS.get(method)
    if not path or not path.exists():
        return None
    return json.loads(path.read_text())


def load_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text())


def load_train_metrics() -> dict | None:
    return load_json(MODELS_DIR / "train_metrics.json")


def load_comparison_metrics() -> dict | None:
    return load_json(MODELS_DIR / "comparison_metrics.json")


def load_zone_rankings() -> dict | None:
    return load_json(MODELS_DIR / "zone_rankings.json")


def load_species_hazard() -> dict | None:
    """Task 5's species x zone x month hazard table - see
    src/habitat/species_hazard.py and docs/FINDINGS_REPORT.md for the
    scoring rule. None (not an empty-but-plausible structure) if the
    pipeline hasn't been run."""
    return load_json(WEB_DIR / "species_hazard.json")


def hazards_payload(airport_id: str, month: int | None) -> dict | None:
    """For GET /api/v1/airports/<id>/hazards?month=N (Task 6). Returns
    the full hazard table if month is None/invalid, else filters each
    zone's likely-species list to just that month and flattens
    top_hazards to that month too. Always carries the scoring_note and
    the standard disclaimer, per the task's own requirement."""
    if not airport_supported(airport_id):
        return None
    hazard = load_species_hazard()
    if hazard is None:
        return None
    if month is None or not (1 <= month <= 12):
        zones_for_month = hazard["zones"]
        top_hazards = hazard["top_hazards"]
    else:
        zones_for_month = {
            rank: {
                "habitat_class": z["habitat_class"],
                "area_m2": z.get("area_m2"),
                "likely_species": z["months"].get(str(month)) or z["months"].get(month) or [],
            }
            for rank, z in hazard["zones"].items()
        }
        top_hazards = [h for h in hazard["top_hazards"] if h["month"] == month]
    return {
        "airport": airport_id,
        "disclaimer": "Historical analysis and airport planning only - not a real-time or operational safety tool.",
        "month": month,
        "scoring_note": hazard["scoring_note"],
        "species_skipped_no_habitat_data": hazard.get("species_skipped_no_habitat_data", []),
        "species_skipped_no_presence_data": hazard.get("species_skipped_no_presence_data", []),
        "zones": zones_for_month,
        "top_hazards": top_hazards,
    }


def load_sources_used() -> list[dict]:
    """A short, structured list for the UI's data-sources panel - hand-
    curated to match what's actually logged in data/SOURCES.md, not a
    parse of that markdown file."""
    return [
        {"name": "NAIP imagery (4-band RGB+NIR)", "date": "2023-07-11",
         "via": "Microsoft Planetary Computer STAC"},
        {"name": "Chesapeake Conservancy Land Use (training labels)", "date": "2013-2014",
         "via": "Microsoft Planetary Computer STAC"},
        {"name": "USFWS National Wetlands Inventory", "date": "fetched 2026-11-30",
         "via": "USFWS Wetlands Mapper REST service"},
        {"name": "MD iMAP Protected Lands (incl. Millington WMA)", "date": "fetched 2026-11-29",
         "via": "MD iMAP ArcGIS REST"},
        {"name": "MD iMAP Lakes/Streams", "date": "fetched 2026-11-29",
         "via": "MD iMAP ArcGIS REST"},
        {"name": "This project's own regional FAA strike records", "date": "n/a",
         "via": "data/birdstrikegeo.db"},
    ]


def summary_payload(airport_id: str) -> dict | None:
    if not airport_supported(airport_id):
        return None
    train = load_train_metrics()
    compare = load_comparison_metrics()
    zones = load_zone_rankings()
    return {
        "airport": airport_id,
        "disclaimer": "Historical analysis and airport planning only - not a real-time or operational safety tool.",
        "model": {
            "method": (train or {}).get("method"),
            "fallback_reason": (train or {}).get("fallback_reason"),
            "val_accuracy_on_training_boxes": (train or {}).get("val_accuracy_on_training_boxes"),
            "holdout_note": (train or {}).get("holdout_note"),
        } if train else None,
        "comparison": {
            "overall_accuracy": (compare or {}).get("overall_accuracy"),
            "per_class": (compare or {}).get("per_class"),
            "n_disagreement_polygons": (compare or {}).get("n_disagreement_polygons"),
            "date_mismatch_note": (compare or {}).get("date_mismatch_note"),
            "area_hectares_by_distance_band": (compare or {}).get("area_hectares_by_distance_band"),
        } if compare else None,
        "top_zones": zones,
        "hazards": load_species_hazard(),
        "sources": load_sources_used(),
        "imagery_acquisition_date": "2023-07-11",
        "official_label_date": "2013-2014",
    }
