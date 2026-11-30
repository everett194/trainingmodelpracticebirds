"""
schema.py
---------
The shared 8-class habitat schema used by both Method A (official
layers) and Method B (the ML model), plus the harmonization tables
documented in docs/HABITAT_SCHEMA.md.
"""

from __future__ import annotations

import numpy as np

CLASSES = [
    "open_water",
    "wetland",
    "forest",
    "forest_edge",
    "cropland",
    "grass_turf",
    "developed",
    "other",
]
CLASS_TO_ID = {c: i for i, c in enumerate(CLASSES)}
ID_TO_CLASS = {i: c for i, c in enumerate(CLASSES)}
NODATA_ID = 255

# Colorblind-safe palette (Okabe-Ito inspired), distinct by LIGHTNESS not
# just hue so grayscale/colorblind rendering still separates classes.
# water/wetland are both blue-family but water is darker/more saturated;
# forest is a distinct dark green; forest_edge a lighter yellow-green.
CLASS_COLORS = {
    "open_water": "#1B5E8A",   # dark blue
    "wetland": "#5BB8D4",      # lighter teal-blue
    "forest": "#1E5631",       # dark green
    "forest_edge": "#8FBC5A",  # light yellow-green
    "cropland": "#D9A441",     # tan/amber
    "grass_turf": "#E8D27A",   # pale yellow
    "developed": "#8B8B93",    # mid gray
    "other": "#C9C2B6",        # light neutral
}

# chesapeake-lu (17-class) -> schema id
CHESAPEAKE_LU_MAP = {
    1: "developed",   # Impervious Roads
    2: "developed",   # Impervious Non-Roads
    3: "developed",   # Tree Canopy over Impervious Surfaces
    4: "open_water",  # Water
    5: "wetland",     # Tidal Wetlands
    6: "wetland",     # Floodplain Wetlands
    7: "wetland",     # Other Wetlands
    8: "forest",       # Forest
    9: "grass_turf",  # Tree Canopy over Turf Grass
    10: "other",       # Mixed Open
    11: "grass_turf", # Fractional Turf (small)
    12: "grass_turf", # Fractional Turf (medium)
    13: "grass_turf", # Fractional Turf (large)
    14: "developed",  # Fractional Impervious
    15: "grass_turf", # Turf Grass
    16: "cropland",   # Cropland
    17: "cropland",   # Pasture/Hay
    0: None,          # nodata
}

# chesapeake-lc-13 (land cover) -> schema id, cross-check only
CHESAPEAKE_LC13_MAP = {
    1: "open_water",
    2: "wetland",
    3: "forest",
    4: "other",        # Shrubland
    5: "grass_turf",   # Low Vegetation
    6: "other",        # Barren
    7: "developed",
    8: "developed",
    9: "developed",
    10: "developed",
    11: "developed",
    12: "developed",
    13: "other",        # Aberdeen Proving Ground
    0: None,
}


def remap_raster(arr: np.ndarray, mapping: dict[int, str | None]) -> np.ndarray:
    """Remap a source class-id raster to schema class ids (uint8),
    NODATA_ID for unmapped/nodata pixels."""
    out = np.full(arr.shape, NODATA_ID, dtype=np.uint8)
    for src_val, schema_name in mapping.items():
        if schema_name is None:
            continue
        out[arr == src_val] = CLASS_TO_ID[schema_name]
    return out
