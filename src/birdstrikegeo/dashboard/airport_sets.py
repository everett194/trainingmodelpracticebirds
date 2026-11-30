"""
birdstrikegeo.dashboard.airport_sets
-------------------------------------
Generalizes BirdStrikeNet's airport roster from a single hardcoded
Eastern Shore MD list to any number of named "airport sets" under
configs/airport_sets/*.yaml, plus the ability to resolve a single
ad-hoc FAA location identifier that isn't in any curated set at all
(the GAC use case: a prospect's one non-towered field, not a whole
region). Every function here is pure/offline - no file I/O beyond the
yaml text already read by the caller - so it's unit-testable on
in-memory dicts without touching the real configs/ directory.

A set's YAML shape (see configs/airport_sets/eastern_shore_md.yaml):
    {"set_id": str, "label": str, "description": str (optional),
     "airports": [{"faa_lid": str, "name": str, "municipality": str,
                    "county": str (optional), "towered": bool}, ...]}
"""

from __future__ import annotations

from pathlib import Path

import yaml


def load_airport_set(path: str | Path) -> dict:
    """Parses one configs/airport_sets/*.yaml file into its dict shape."""
    data = yaml.safe_load(Path(path).read_text())
    if "set_id" not in data or "airports" not in data:
        raise ValueError(f"{path}: airport set YAML must have 'set_id' and 'airports'")
    return data


def list_airport_set_paths(airport_sets_dir: str | Path) -> list[Path]:
    """Every *.yaml file directly under the airport sets directory, sorted for a stable picker order."""
    return sorted(Path(airport_sets_dir).glob("*.yaml"))


def load_all_airport_sets(airport_sets_dir: str | Path) -> list[dict]:
    return [load_airport_set(p) for p in list_airport_set_paths(airport_sets_dir)]


def find_set_by_id(sets: list[dict], set_id: str) -> dict | None:
    return next((s for s in sets if s["set_id"] == set_id), None)


def find_airport_in_sets(faa_lid: str, sets: list[dict]) -> dict | None:
    """
    Looks up one FAA LID across every loaded set (case-insensitive,
    first match wins). Returns the airport's own dict (faa_lid, name,
    municipality, county, towered), or None if it's in no curated set -
    the caller falls back to resolve_airport's NASR/5010 lookup for
    that case.
    """
    target = faa_lid.strip().upper()
    for airport_set in sets:
        for airport in airport_set["airports"]:
            if airport["faa_lid"].strip().upper() == target:
                return airport
    return None


def resolve_airport(faa_lid: str, sets: list[dict], master_rows_by_lid: dict[str, dict] | None = None) -> dict | None:
    """
    Resolves ANY FAA location identifier, not just ones in a curated
    set -- the GAC requirement. Prefers a curated set's hand-verified
    entry (name/municipality/county/towered); when the LID isn't in
    any set, falls back to the FAA NASR/5010 airport master extract
    (birdstrikegeo.dashboard.airport_master) for name/towered, with
    municipality/county left None since NASR's town field isn't
    cross-checked against FAA Wildlife Strike Database airport_ids the
    way this project's curated sets are. Returns None if the LID is in
    neither source - never fabricates an airport record.
    """
    from_set = find_airport_in_sets(faa_lid, sets)
    if from_set is not None:
        return dict(from_set, source="airport_set")

    if master_rows_by_lid is not None:
        master_row = master_rows_by_lid.get(faa_lid.strip().upper())
        if master_row is not None:
            return {
                "faa_lid": master_row["faa_lid"], "name": master_row.get("facility_name"),
                "municipality": None, "county": None, "towered": master_row.get("control_tower"),
                "source": "nasr_5010",
            }
    return None
