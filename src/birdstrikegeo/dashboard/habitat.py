"""
birdstrikegeo.dashboard.habitat
--------------------------------
Pure loader/lookup for the two NLCD-derived habitat features (distance
to nearest open water, wetland/ag land-cover share within 5 km) that
birdstrikegeo.dashboard.peer_group matches airports on. See
data/raw/habitat/README.md for where these numbers actually come from.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_habitat_features(csv_path: str | Path) -> list[dict]:
    """
    Returns one row per airport: {"airport_id": str, "water_distance_km":
    float | None, "wetland_ag_share_5km": float | None}. An absent or
    header-only file yields [] - habitat context is then simply
    unavailable, never a guessed value.
    """
    path = Path(csv_path)
    if not path.exists():
        return []
    df = pd.read_csv(path)
    if df.empty:
        return []
    df["airport_id"] = df["airport_id"].astype(str).str.strip().str.upper()
    return df.to_dict("records")


def index_by_airport(rows: list[dict]) -> dict[str, dict]:
    return {r["airport_id"]: r for r in rows}
