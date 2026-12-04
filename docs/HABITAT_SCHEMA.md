# Habitat classification schema — MD1 satellite habitat analysis

Every habitat source used in this analysis (Method A official layers,
and the labels used to train Method B) is mapped into ONE shared
8-class schema so the two methods can be compared directly:

- `open_water`
- `wetland`
- `forest`
- `forest_edge` (derived — see below, not a direct source class)
- `cropland`
- `grass_turf`
- `developed`
- `other`

## Primary Method-A land-cover/land-use source

**Chesapeake Conservancy 1 m Land Use (`chesapeake-lu`)**, via Microsoft
Planetary Computer, built from 2013-2014 NAIP imagery (USGS/Chesapeake
Bay Program, "Chesapeake Bay LULC Database"). Chosen over the
Conservancy's land-*cover*-only product (`chesapeake-lc-13`, same
imagery vintage) because land-*use* is the one that actually separates
cropland from turf/pasture from forest, which land-cover alone does
not — land-cover groups all three under generic vegetation/tree
classes. `chesapeake-lc-13` was still fetched and is used only as a
coarser land-cover cross-check for the water/wetland/forest classes
(see `data/SOURCES.md`).

**IMPORTANT — imagery date mismatch:** this classification is derived
from **2013-2014** NAIP, while this project's own NAIP mosaic
(`data/raster/md1/naip.tif`) is from **2023-07-11**. Nine to ten years
apart. Cropland/pasture boundaries, in particular, can and do change
year to year with crop rotation — any Method-A/Method-B disagreement
in agricultural areas may simply reflect which field was in crop in
which year, not an error in either method. This is called out again
explicitly in Phase 4 of `docs/OVERNIGHT_REPORT.md`.

### `chesapeake-lu` (17-class) → shared schema

| Source class | Value | → Schema class |
|---|---|---|
| Water | 4 | `open_water` |
| Tidal Wetlands | 5 | `wetland` |
| Floodplain Wetlands | 6 | `wetland` |
| Other Wetlands | 7 | `wetland` |
| Forest | 8 | `forest` |
| Cropland | 16 | `cropland` |
| Pasture/Hay | 17 | `cropland` (grazed/hayed open agricultural land — grouped with cropland rather than turf, since it's working farmland, not maintained turf) |
| Turf Grass | 15 | `grass_turf` |
| Tree Canopy over Turf Grass | 9 | `grass_turf` (canopy overlay on a turf base; dominant ground use is turf) |
| Mixed Open | 10 | `other` (ambiguous open mix — not safely assignable to turf vs. cropland vs. barren) |
| Fractional Turf (small/medium/large) | 11, 12, 13 | `grass_turf` |
| Fractional Impervious | 14 | `developed` |
| Impervious Roads | 1 | `developed` |
| Impervious Non-Roads | 2 | `developed` |
| Tree Canopy over Impervious Surfaces | 3 | `developed` |

### `chesapeake-lc-13` (land cover, cross-check only) → shared schema

| Source class | Value | → Schema class |
|---|---|---|
| Water | 1 | `open_water` |
| Emergent Wetlands | 2 | `wetland` |
| Tree Canopy | 3 | `forest` |
| Shrubland | 4 | `other` |
| Low Vegetation | 5 | `grass_turf` (land cover alone cannot separate crop from turf — see above) |
| Barren | 6 | `other` |
| Structures | 7 | `developed` |
| Impervious Surfaces | 8 | `developed` |
| Impervious Roads | 9 | `developed` |
| Tree Canopy over Structures | 10 | `developed` |
| Tree Canopy over Impervious Surfaces | 11 | `developed` |
| Tree Canopy over impervious Roads | 12 | `developed` |
| Aberdeen Proving Ground | 13 | `other` (special masked military area; does not occur in the MD1 AOI) |

### Why `chesapeake-lu` and `chesapeake-lc-13` only agree ~36% pixel-for-pixel on the MD1 AOI (checked, not a bug)

Both products are built from the *same* 2013-2014 NAIP imagery, but
they classify by different logic, and the mismatch is concentrated in
two explainable places (verified by cross-tabulating the two rasters
pixel-by-pixel over this AOI):

1. **`chesapeake-lc-13` has no cropland class at all.** All open
   agricultural land — cropland, hayed pasture, mowed turf — collapses
   into one "Low Vegetation" class, mapped here to `grass_turf`. Near
   MD1 this is the single largest source of disagreement: ~40M
   `cropland` pixels in `chesapeake-lu` correspond almost exactly to
   ~40M *extra* `grass_turf` pixels in `chesapeake-lc-13` beyond what
   `chesapeake-lu` itself calls `grass_turf`. This is a genuine schema
   limitation of the land-*cover* product, not a mapping error.
2. **Forested wetlands.** `chesapeake-lu`'s wetland classes (Tidal,
   Floodplain, Other) are hydrology-based and include forested
   wetland; `chesapeake-lc-13` classifies by vegetation structure, so
   the same forested-wetland pixels land in its "Tree Canopy" class.
   Over this AOI, the majority of `chesapeake-lu`'s ~20.5M `wetland`
   pixels correspond to `forest` in `chesapeake-lc-13`.

Net effect: this project's harmonized schema (above) follows
`chesapeake-lu` for exactly this reason — it is the only one of the
two that gives a real cropland/pasture/turf split, which matters for
bird-attractant interpretation (geese forage in cropland and pasture
very differently than on mowed turf). `chesapeake-lc-13` is kept only
as a coarse open-water/wetland/forest/developed cross-check, and its
low agreement with `chesapeake-lu` is a known, explained schema
difference, not an unresolved discrepancy.

## Other official sources, already vector polygons (no reclassification table needed)

- **USFWS National Wetlands Inventory** (`data/raw/usfws_wetlands_near_md1.geojson`, fetched prior session) → every feature is `wetland`.
- **Maryland iMAP protected lands** (`data/raw/md_protected_lands_near_md1.geojson`, incl. Millington WMA) → not a land-cover class on its own; carried through as a separate "protected land" overlay/attribute, not merged into the 8-class schema (a WMA can contain a mix of forest/wetland/cropland).
- **Maryland iMAP rivers/streams, lakes** (`data/raw/md_rivers_streams_generalized_near_md1.geojson`, `data/raw/md_lakes_detailed_near_md1.geojson`) → every feature is `open_water`.
- **NLCD (30 m, coarse cross-check):** attempted, not obtained — no public/anonymous NLCD endpoint could be reached (Planetary Computer has no `nlcd` collection; the one third-party ArcGIS ImageServer mirror found, Texas DIR's MRLC mirror, requires an auth token). Logged as **TODO / unverified** in `data/SOURCES.md` and `docs/OVERNIGHT_REPORT.md` — not fabricated, not silently skipped.

## `forest_edge` (derived class, not a source class)

Computed, not fetched: a 30 m band on the outside of every `forest`
polygon's boundary (`forest.boundary().buffer(30m)` intersected with
*not*-forest, in UTM18N). This exists because forest-edge habitat (the
interface where raptors/vultures perch and hunt, per FAA/USDA wildlife
hazard guidance — see `docs/OVERNIGHT_REPORT.md` Phase 5) is a distinct
bird-attractant zone from closed forest interior, but no source
dataset ships it directly.

## Training labels for Method B (the ML model)

The harmonized `chesapeake-lu` raster (mapped per the table above) is
the ONLY label source used to train/evaluate the segmentation model in
Phase 3 — chosen specifically because it is independent of the Method
A *evaluation* comparison only in the sense that Method A output here
*is* literally these same labels re-harmonized. This is disclosed
plainly in `docs/OVERNIGHT_REPORT.md` Phase 4: Method B is not being
tested against a truly independent ground truth, it is being tested
against how well it reproduces Chesapeake Conservancy's own 2013-2014
classification on held-out NAIP tiles it never saw during training.
The genuinely informative part of Phase 3/4 is the **holdout
design** (train outside the 5 km AOI, test only inside it, on **2023**
NAIP despite **2013-2014** labels) and the **spot-checked
disagreements**, not a claim that Method B's output is more "correct"
than Method A.
