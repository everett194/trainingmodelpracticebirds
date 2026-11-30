# Habitat features (distance to water, wetland/ag land-cover share)

BirdStrikeNet's GAC page and peer-group fallback only use these
features when `habitat_features.csv` has a matching row for an
airport. No file, or no matching row -> peer-group matching and
habitat context are both reported as unavailable, never guessed.

This file is not here yet (a header-only template) - this project has
no real NLCD-derived habitat data as of this writing.

## `habitat_features.csv`

**Columns:** `airport_id,water_distance_km,wetland_ag_share_5km`

- `water_distance_km` - straight-line distance from the airport
  reference point to the nearest open-water NLCD pixel (class 11), in
  kilometers.
- `wetland_ag_share_5km` - share (0.0-1.0) of NLCD pixels within a 5 km
  radius of the airport reference point classified as wetland (classes
  90, 95) or agriculture/pasture (classes 81, 82) - the land-cover
  types most associated with the waterfowl/wading-bird and raptor
  activity that drives GA strike risk on the Eastern Shore.

**Where this comes from (verified sources, not fabricated):**

- **NLCD** (National Land Cover Database) - USGS/MRLC's official
  product. Bulk CONUS downloads: the MRLC Direct Download site
  (https://www.mrlc.gov/data) distributes pre-bundled annual CONUS
  zips. Cloud-optimized GeoTIFFs of the same data are also published on
  **Microsoft Planetary Computer**
  (https://planetarycomputer.microsoft.com/dataset/storage/nlcd) and on
  **source.coop** (https://source.coop/cboettig/land-cover/nlcd) -
  either lets you read only the pixels near a given airport over HTTP
  instead of downloading the full CONUS raster.
- **Airport reference points:** this project's own
  `configs/airport_sets/*.yaml` doesn't carry lat/lon - use
  `data/birdstrikegeo.db`'s `airports` table (OurAirports-sourced, see
  DATA_CARD.md) for each `faa_lid`'s coordinates.

## Computing it

Run `scripts/compute_habitat_features.py` (requires `geopandas` +
`rasterio`, already-available in this project's environment) once,
pointed at a roster of airports with coordinates and an NLCD raster
source. It's a precompute step, not something the running Flask app
does on every request - this project's established pattern (see
`data/raw/operations/README.md`) is "read a local, documented extract,
never scrape or fetch live inside the app."

## Adding data

1. Run the precompute script (or compute the two columns some other
   way from the sources above) for the airport(s) you need.
2. Append/replace rows in `habitat_features.csv`, keeping the header.
3. Re-run the app - `dashboard.habitat` and `dashboard.peer_group` pick
   up new rows automatically, no code change needed.
