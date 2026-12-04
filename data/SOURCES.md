# Data Sources

Fetched by `src/fetch_esri_layers.py` unless noted otherwise.


## Maryland iMAP - Protected Lands (DNR Owned Lands and Conservation Easements), incl. Millington WMA

- **Source URL:** https://mdgeodata.md.gov/imap/rest/services/Environment/MD_ProtectedLands/FeatureServer/0/query
- **Fetch date:** 2026-11-30
- **Clip:** 13.0 km envelope around Massey Aerodrome (MD1) ARP (-75.799389, 39.299361)
- **Features returned:** 9
- **Attribution:** MD iMAP, DNR, MDP, MDA
- **Saved to:** `data/raw/md_protected_lands_near_md1.geojson` (gitignored - re-run this script to regenerate)

## USFWS National Wetlands Inventory (Wetlands Mapper REST service)

- **Source URL:** https://fwspublicservices.wim.usgs.gov/wetlandsmapservice/rest/services/Wetlands/MapServer/0/query
- **Fetch date:** 2026-11-30
- **Clip:** 13.0 km envelope around Massey Aerodrome (MD1) ARP (-75.799389, 39.299361)
- **Features returned:** 6000
- **Note:** capped at 6000 features for this map-display extract; more exist in the live service - this is not a complete scientific extract.
- **Attribution:** U.S. Fish & Wildlife Service, National Wetlands Inventory
- **Saved to:** `data/raw/usfws_wetlands_near_md1.geojson` (gitignored - re-run this script to regenerate)

## Maryland iMAP - Rivers and Streams (Generalized)

- **Source URL:** https://mdgeodata.md.gov/imap/rest/services/Hydrology/MD_Waterbodies/FeatureServer/0/query
- **Fetch date:** 2026-11-30
- **Clip:** 13.0 km envelope around Massey Aerodrome (MD1) ARP (-75.799389, 39.299361)
- **Features returned:** 9
- **Attribution:** MD iMAP, DNR, SHA, USGS
- **Saved to:** `data/raw/md_rivers_streams_generalized_near_md1.geojson` (gitignored - re-run this script to regenerate)

## Maryland iMAP - Lakes (Detailed)

- **Source URL:** https://mdgeodata.md.gov/imap/rest/services/Hydrology/MD_Waterbodies/FeatureServer/3/query
- **Fetch date:** 2026-11-30
- **Clip:** 13.0 km envelope around Massey Aerodrome (MD1) ARP (-75.799389, 39.299361)
- **Features returned:** 6
- **Attribution:** MD iMAP, DNR, SHA, USGS
- **Saved to:** `data/raw/md_lakes_detailed_near_md1.geojson` (gitignored - re-run this script to regenerate)

## FAA airport record (via US DOT NTAD hosted mirror) — Massey Aerodrome (MD1)

- **Source URL:** https://geo.dot.gov/server/rest/services/hosted/Airports_/FeatureServer/0/query
- **Fetch date:** 2026-11-30
- **Query:** `LOC_ID='MD1'`
- **Features returned:** 1 (MASSEY AERODROME, Kent Co., MD; ARP lon/lat -75.79938888931623, 39.29936111115066 — matches this project's existing ARP to within ~0.1 m)
- **Note:** The FAA's own legacy ADDS/UDDS web-app URLs were permanently retired 2026-10-01 per FAA notice AIS 26-01; this US DOT NTAD-hosted mirror of the same NASR-derived airport data is what's actually reachable as of this fetch. No ArcGIS-hosted runway-geometry layer was found in this same service (only the `Airports` point layer) — runway end coordinates still rest on the AirNav/AirportGuide/Wikipedia cross-check from the prior session, not this source.
- **Attribution:** FAA National Airspace System Resource aeronautical data, via US DOT National Transportation Atlas Database (NTAD)
- **Saved to:** `data/raw/airports/dot_faa_airport_md1.geojson` (small; not gitignored — includes based-aircraft counts and other airport-level fields not yet used elsewhere in this repo; could feed the existing `data/raw/airports/nasr_airport_master.csv` template in a future session — out of scope for tonight's habitat-analysis task)

## NAIP imagery (4-band RGB+NIR) — Massey Aerodrome (MD1) 5 km AOI

- **Source:** Microsoft Planetary Computer STAC API, collection `naip`, items: md_m_3907542_sw_18_030_20230711_20231018, md_m_3907542_se_18_030_20230711_20231018, md_m_3907542_nw_18_030_20230711_20231018, md_m_3907542_ne_18_030_20230711_20231018, de_m_3907543_sw_18_030_20230711_20230919, de_m_3907543_nw_18_030_20230711_20230919
- **Acquisition date:** 2023-07-11 (most recent NAIP cycle for this area as of fetch)
- **Fetch date:** 2026-11-30
- **Working resolution:** resampled to 1.0 m/pixel for the AOI mosaic (native source resolution: 0.3 m/pixel) — documented tradeoff for tractable processing on this machine, see `src/habitat/fetch_naip.py` module docstring.
- **License:** NAIP imagery is public domain (USDA Farm Service Agency).
- **Saved to:** `data/raster/md1/naip.tif` (gitignored — large raster; re-run `python -m src.habitat.fetch_naip` to regenerate), quicklooks at `docs/img/md1_naip.png` and `docs/img/md1_naip_nir.png` (committed, small PNGs).
- **Esri World Imagery is NOT used for any analysis in this project — display-basemap only, per this task's ground rules and licensing terms.**

## Chesapeake Conservancy 1 m Land Use / Land Cover — Method A primary source

- **Source:** Microsoft Planetary Computer STAC, collections `chesapeake-lu` (primary, used for schema harmonization) and `chesapeake-lc-13` (cross-check only)
- **Imagery vintage:** 2013-2014 NAIP (NOT the same vintage as this project's own 2023-07-11 NAIP mosaic — see docs/HABITAT_SCHEMA.md and docs/OVERNIGHT_REPORT.md Phase 4 for why this matters)
- **Fetch date:** 2026-11-30
- **Harmonization:** docs/HABITAT_SCHEMA.md
- **Saved to:** `data/raster/md1/official_habitat.tif` (gitignored, pixel-aligned to `naip.tif`), vectorized to `data/geo/md1/official_habitat.geojson` (committed, small, ≥200 m² polygons only)

## NLCD — attempted, not obtained (TODO / unverified)

- **Attempted:** Microsoft Planetary Computer has no `nlcd` collection (confirmed by listing all collections — only a Canada land-cover collection matched). The one public ArcGIS ImageServer mirror of NLCD found (Texas DIR's `MRLC/National_Land_Cover_Database_2019`) requires an authentication token (`"Token Required"`, HTTP 499) and is not usable anonymously.
- **Status:** Not fetched. No NLCD cross-check layer exists in this analysis. Logged as a TODO, not fabricated or silently substituted.

## Chesapeake Conservancy 1 m Land Use / Land Cover — Method A primary source

- **Source:** Microsoft Planetary Computer STAC, collections `chesapeake-lu` (primary, used for schema harmonization) and `chesapeake-lc-13` (cross-check only)
- **Imagery vintage:** 2013-2014 NAIP (NOT the same vintage as this project's own 2023-07-11 NAIP mosaic — see docs/HABITAT_SCHEMA.md and docs/OVERNIGHT_REPORT.md Phase 4 for why this matters)
- **Fetch date:** 2026-11-30
- **Harmonization:** docs/HABITAT_SCHEMA.md
- **Saved to:** `data/raster/md1/official_habitat.tif` (gitignored, pixel-aligned to `naip.tif`), vectorized to `data/geo/md1/official_habitat.geojson` (committed, small, ≥200 m² polygons only)

## NLCD — attempted, not obtained (TODO / unverified)

- **Attempted:** Microsoft Planetary Computer has no `nlcd` collection (confirmed by listing all collections — only a Canada land-cover collection matched). The one public ArcGIS ImageServer mirror of NLCD found (Texas DIR's `MRLC/National_Land_Cover_Database_2019`) requires an authentication token (`"Token Required"`, HTTP 499) and is not usable anonymously.
- **Status:** Not fetched. No NLCD cross-check layer exists in this analysis. Logged as a TODO, not fabricated or silently substituted.

## NAIP imagery (4-band RGB+NIR) — Massey Aerodrome (MD1) 5 km AOI

- **Source:** Microsoft Planetary Computer STAC API, collection `naip`, items: md_m_3907542_sw_18_030_20230711_20231018, md_m_3907542_se_18_030_20230711_20231018, md_m_3907542_nw_18_030_20230711_20231018, md_m_3907542_ne_18_030_20230711_20231018, de_m_3907543_sw_18_030_20230711_20230919, de_m_3907543_nw_18_030_20230711_20230919
- **Acquisition date:** 2023-07-11 (most recent NAIP cycle for this area as of fetch)
- **Fetch date:** 2026-11-30
- **Working resolution:** resampled to 1.0 m/pixel for the AOI mosaic (native source resolution: 0.3 m/pixel) — documented tradeoff for tractable processing on this machine, see `src/habitat/fetch_naip.py` module docstring.
- **License:** NAIP imagery is public domain (USDA Farm Service Agency).
- **Saved to:** `data/raster/md1/naip.tif` (gitignored — large raster; re-run `python -m src.habitat.fetch_naip` to regenerate), quicklooks at `docs/img/md1_naip.png` and `docs/img/md1_naip_nir.png` (committed, small PNGs).
- **Esri World Imagery is NOT used for any analysis in this project — display-basemap only, per this task's ground rules and licensing terms.**

## Chesapeake Conservancy 1 m Land Use / Land Cover — Method A primary source

- **Source:** Microsoft Planetary Computer STAC, collections `chesapeake-lu` (primary, used for schema harmonization) and `chesapeake-lc-13` (cross-check only)
- **Imagery vintage:** 2013-2014 NAIP (NOT the same vintage as this project's own 2023-07-11 NAIP mosaic — see docs/HABITAT_SCHEMA.md and docs/OVERNIGHT_REPORT.md Phase 4 for why this matters)
- **Fetch date:** 2026-11-30
- **Harmonization:** docs/HABITAT_SCHEMA.md
- **Saved to:** `data/raster/md1/official_habitat.tif` (gitignored, pixel-aligned to `naip.tif`), vectorized to `data/geo/md1/official_habitat.geojson` (committed, small, ≥200 m² polygons only)

## NLCD — attempted, not obtained (TODO / unverified)

- **Attempted:** Microsoft Planetary Computer has no `nlcd` collection (confirmed by listing all collections — only a Canada land-cover collection matched). The one public ArcGIS ImageServer mirror of NLCD found (Texas DIR's `MRLC/National_Land_Cover_Database_2019`) requires an authentication token (`"Token Required"`, HTTP 499) and is not usable anonymously.
- **Status:** Not fetched. No NLCD cross-check layer exists in this analysis. Logged as a TODO, not fabricated or silently substituted.
