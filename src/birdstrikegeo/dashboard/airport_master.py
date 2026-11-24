"""
birdstrikegeo.dashboard.airport_master
---------------------------------------
Joins FAA NASR / Airport Master Record (Form 5010) data onto a GAC
airport: tower status, runway count, and based aircraft. See
data/raw/airports/README.md for where this data actually comes from
and the FAA field dictionary citations behind the aliases below.

FAA export column names are not guaranteed stable across vintages (the
project's own FAA-strike loader hits the same problem - see
birdstrikegeo/data/column_aliases.py). This module resolves columns by
alias and FAILS LOUDLY (raises, listing the columns it actually found)
rather than silently reading the wrong one or guessing a value -
"don't fabricate it" applies to a misread column just as much as to a
missing file.

Verified against the FAA's own Airport Master Records Data Dictionary
(adip.faa.gov/agis/public/data/onlineHelp/pdf/amr/
AirportMasterRecordsDataDictionary.pdf) as of this writing:
  - Location identifier: field labeled "LOC ID".
  - Facility name: field 2, "Facility Name".
  - Control tower: field 85, "Control Tower" - Y/N, existence of an
    Airport Traffic Control Tower (NOT runway/airspace class).
  - Based aircraft: fields 90-96, broken out as Single Engine (SE),
    Multi Engine (ME), Jet (J), Helicopters (H), Gliders, Military,
    Ultra-Light - "for airports not in the National Based Aircraft
    Inventory Program only" per the dictionary, which is the case for
    essentially every small non-towered GA field this project targets.
  - There is NO single "number of runways" field on the airport master
    record - it's the count of that airport's own runway sub-records
    (a separate NASR APT_RWY-style extract), so runway_count is derived
    by load_runway_counts(), not read off a column here, and is None
    when no runway extract is supplied.
These are FAA's field *labels*, not a guaranteed literal CSV header
spelling - hence the alias lists below. If a real export's header
doesn't match any alias, add it here rather than renaming the export.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

LOC_ID_ALIASES = ["LOC_ID", "ARPT_ID", "AIRPORT_ID", "faa_lid", "loc_id", "arpt_id"]
FACILITY_NAME_ALIASES = ["FACILITY_NAME", "ARPT_NAME", "facility_name", "airport_name"]
CONTROL_TOWER_ALIASES = ["CONTROL_TOWER", "TWR_ON_SITE", "ATCT", "control_tower", "twr_on_site"]

BASED_AIRCRAFT_FIELDS = {
    "single_engine": ["SE", "SINGLE_ENGINE", "se", "single_engine"],
    "multi_engine": ["ME", "MULTI_ENGINE", "me", "multi_engine"],
    "jet": ["J", "JET", "jet"],
    "helicopters": ["H", "HELICOPTERS", "h", "helicopters"],
    "gliders": ["GLIDERS", "gliders"],
    "military": ["MILITARY", "military"],
    "ultra_light": ["ULTRA_LIGHT", "ULTRALIGHT", "ultra_light"],
}


def _resolve_column(columns: list[str], aliases: list[str]) -> str | None:
    lower_map = {c.lower(): c for c in columns}
    for alias in aliases:
        if alias.lower() in lower_map:
            return lower_map[alias.lower()]
    return None


def _require_column(columns: list[str], aliases: list[str], field_label: str) -> str:
    resolved = _resolve_column(columns, aliases)
    if resolved is None:
        raise ValueError(
            f"airport_master: couldn't find a column for '{field_label}' (tried aliases {aliases}) "
            f"among the export's actual columns: {sorted(columns)}. Add the real header to the "
            f"alias list in birdstrikegeo/dashboard/airport_master.py rather than guessing a value."
        )
    return resolved


def _parse_tower_flag(value) -> bool | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip().upper()
    if text in ("Y", "YES", "TRUE", "1"):
        return True
    if text in ("N", "NO", "FALSE", "0"):
        return False
    return None


def _parse_count(value) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return None


def load_airport_master(csv_path: str | Path) -> list[dict]:
    """
    Returns one row per airport: {"faa_lid": str, "facility_name": str,
    "control_tower": bool | None, "based_aircraft": {category: int |
    None, ..., "total": int | None}}. An absent or header-only file
    yields []. Raises ValueError (not a silent misread) if the file
    has rows but a required column can't be resolved by alias.
    """
    path = Path(csv_path)
    if not path.exists():
        return []
    df = pd.read_csv(path, dtype=str)
    if df.empty:
        return []

    columns = list(df.columns)
    loc_id_col = _require_column(columns, LOC_ID_ALIASES, "location identifier")
    name_col = _require_column(columns, FACILITY_NAME_ALIASES, "facility name")
    tower_col = _resolve_column(columns, CONTROL_TOWER_ALIASES)

    based_aircraft_cols = {
        category: _resolve_column(columns, aliases) for category, aliases in BASED_AIRCRAFT_FIELDS.items()
    }

    rows = []
    for _, row in df.iterrows():
        based_aircraft = {
            category: (_parse_count(row[col]) if col is not None else None)
            for category, col in based_aircraft_cols.items()
        }
        counted = [v for v in based_aircraft.values() if v is not None]
        based_aircraft["total"] = sum(counted) if counted else None
        rows.append({
            "faa_lid": str(row[loc_id_col]).strip().upper(),
            "facility_name": row[name_col],
            "control_tower": _parse_tower_flag(row[tower_col]) if tower_col is not None else None,
            "based_aircraft": based_aircraft,
        })
    return rows


def index_by_lid(rows: list[dict]) -> dict[str, dict]:
    return {r["faa_lid"]: r for r in rows}


def load_runway_counts(csv_path: str | Path) -> dict[str, int]:
    """
    Runway count per airport, derived by counting that airport's own
    runway sub-records (one row per physical runway) in a separate
    NASR-runway-style extract - there is no single count field on the
    airport master record itself. An absent or header-only file yields
    {} (unknown, never a fabricated 0).
    """
    path = Path(csv_path)
    if not path.exists():
        return {}
    df = pd.read_csv(path, dtype=str)
    if df.empty:
        return {}
    loc_id_col = _require_column(list(df.columns), LOC_ID_ALIASES, "location identifier")
    counts = df[loc_id_col].astype(str).str.strip().str.upper().value_counts()
    return counts.to_dict()
