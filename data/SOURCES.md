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
