# BirdStrikeGeo

A portfolio/educational geospatial machine-learning project exploring
reported wildlife strikes to aircraft and bird-migration monitoring
data. **Not operational aviation-safety software.**

This repo has two parts: a single-airport pilot demo (this section,
Massey Aerodrome) showing what the geospatial side looks like end to
end at one real GA field, and the broader multi-airport modeling system
described after it (damage-probability model + bird-hazard activity
index, see "The broader BirdStrikeGeo system" below).

---

## Pilot site: Massey Aerodrome (MD1)

![Massey Aerodrome (MD1): turf runway 02/20 bordered by farmland, forest and the Millington Wildlife Management Area](docs/img/massey-map-google.png)
*Massey Aerodrome (MD1), Kent County, Maryland. The runway sits between open cropland, a forest edge and the Millington Wildlife Management Area — a typical GA bird-strike setting. Imagery © Google.*

### Problem

Bird strikes at small general aviation fields are underreported and
largely untooled: most wildlife-hazard analysis targets large
towered airports, leaving fields like Massey Aerodrome (MD1) — a
privately-owned, 3,000 ft turf strip on Maryland's Eastern Shore —
without any geospatial picture of what's actually around them.

### What it does

For this one airport, this project assembles a real geospatial and
ecological picture instead of a guess:

- A Leaflet map (Esri World Imagery basemap) with the runway, airport
  reference point, and 5 km / 13 km reference rings, built from
  coordinates cross-checked across three independent sources.
- Real, live-fetched public layers clipped to 13 km around MD1: the
  **actual Millington Wildlife Management Area boundary** (not a
  guessed marker), USFWS National Wetlands Inventory wetlands, and
  MD iMAP streams/lakes — each toggleable.
- A seasonal info panel summarizing cited bird-migration/activity
  research for this specific location and time of year (see
  `docs/MIGRATION_NOTES.md`).

![Final layered map: Millington WMA boundary, wetlands, streams, lakes and reference rings around MD1](docs/img/massey-layers.png)
*The same map with every real data layer switched on and zoomed out to the 13 km data-extent ring.*

### Live map

**[View the interactive map](https://everett194.github.io/trainingmodelpracticebirds/)**
(GitHub Pages, served from this branch's `/docs` folder — enabled
2026-11-30; if the link 404s, Pages can take a few minutes to build
after being turned on).

### Satellite habitat analysis

**[Open the live habitat map](http://127.0.0.1:5001/habitat?airport=MD1)** (runs
locally — `PYTHONPATH=src python app.py`, then open the link; this is a
Flask route, not part of the static GitHub Pages map above).

Two independent methods map bird-attracting habitat within 5 km of
MD1's runway, compared directly:

- **Method A (official):** Chesapeake Conservancy 1 m land-use
  classification (2013-2014), enriched with USFWS National Wetlands
  Inventory and MD iMAP water/protected-land polygons, harmonized into
  one 8-class schema (`docs/HABITAT_SCHEMA.md`).
- **Method B (model):** a Random Forest classifier (NAIP RGB+NIR bands
  + NDVI/NDWI + local-texture features) trained to predict that same
  schema from raw 2023 NAIP imagery.

**Holdout design (the point of this exercise):** the model trained
only on three 1.5 km&sup2; boxes 8 km from MD1 — it never saw the MD1
AOI during training. All numbers below are its performance on that
genuinely held-out area, not a training-set score.

**Real metrics (from `models/habitat/comparison_metrics.json` and
`models/habitat/train_metrics.json` — nothing here is estimated):**

| Metric | Value |
|---|---|
| Validation accuracy on the 3 training boxes (NOT MD1) | 69.1% |
| **Overall pixel accuracy on the MD1 AOI (the real test)** | **42.5%** |
| Best-performing class (IoU) | Cropland, 0.48 |
| Worst-performing class | `forest_edge` — model predicts this class **zero** times anywhere in the AOI (IoU 0.0) |

The drop from 69% (training-area validation) to 42.5% (true held-out
area) is the headline finding, not a flaw to hide: it's exactly what
the holdout design was built to surface, and it's a more honest signal
than either number alone. See `docs/OVERNIGHT_REPORT.md` Phase 4 for
the full confusion matrix, per-class precision/recall, and five
spot-checked disagreement cases.

**Why this matters, and why it's imperfect on purpose:**
- `forest_edge` is a thin, derived 30 m buffer class — a tiny minority
  of training pixels, which is almost certainly why the model never
  learned to predict it. A real limitation, named rather than hidden.
- The official labels are from **2013-2014**; the NAIP imagery (both
  methods' effective input) is from **2023** — a 9-10 year gap.
  Cropland/pasture boundaries change year to year; some disagreement is
  simply "which crop was planted when," not model error.
- A Random Forest was used instead of the originally-planned U-Net —
  a deliberate, disclosed tradeoff given everything else in scope for
  this build (see `docs/OVERNIGHT_REPORT.md` Phase 3), not a discovered
  failure.

![MD1 habitat comparison: official vs. model classification, side by side](docs/img/md1_habitat_compare.png)
*Method A (left) vs Method B (right) over the same imagery. Full
confusion matrix: `docs/img/confusion_matrix.png`. Individual method
views: `docs/img/md1_habitat_official.png`, `docs/img/md1_habitat_model.png`.*

![MD1 NAIP true-color quicklook](docs/img/md1_naip.png)
*Raw 2023-07-11 NAIP imagery (true color) over the 5 km AOI — the only
imagery any model/analysis here uses; Esri World Imagery above is
display-only. False-color NIR version (vegetation=red, water=dark):
`docs/img/md1_naip_nir.png`.*

### Data sources (Massey pilot)

| Source | What | How it's joined |
|---|---|---|
| AirNav / AirportGuide / Wikipedia | MD1 identity, coordinates, runway | Cross-checked, not independently re-derived from a live FAA ArcGIS feed (none could be reached — see `docs/OVERNIGHT_REPORT.md`) |
| [MD iMAP Protected Lands](https://mdgeodata.md.gov/imap/rest/services/Environment/MD_ProtectedLands/FeatureServer) | Millington WMA real boundary + other nearby protected land | Fetched live via `src/fetch_esri_layers.py`, clipped to 13 km, simplified for display |
| [USFWS National Wetlands Inventory](https://fwspublicservices.wim.usgs.gov/wetlandsmapservice/rest/services/Wetlands/MapServer) | Wetlands (>1 acre fragments shown) | Same pipeline |
| [MD iMAP Hydrology](https://mdgeodata.md.gov/imap/rest/services/Hydrology/MD_Waterbodies/FeatureServer) | Streams, lakes | Same pipeline |
| This project's own `data/birdstrikegeo.db` | FAA GA strike records, MD+DE | Queried directly — see Results below |
| Public research (BirdCast, eBird, Maryland DNR, USFWS, FAA/academic literature) | Migration timing, species risk context | `docs/MIGRATION_NOTES.md`, every claim cited |

Full provenance (exact URL + fetch date + feature count per layer):
`data/SOURCES.md`.

### Results (real numbers only; nothing below is modeled or estimated)

- **Zero** FAA-reported wildlife strikes at MD1 itself, and **zero**
  within 13 km of it, in this project's own consolidated strike
  database — checked directly, not assumed.
- **380** real, geolocated FAA-reported GA wildlife strikes across
  Maryland + Delaware combined (not MD1-specific — see
  `docs/MIGRATION_NOTES.md` §1 for why that distinction matters).
  Most frequently reported species in that regional population: gulls,
  Canada goose, European starling, turkey vulture, American kestrel.
- Millington WMA (bordering MD1's runway) has **175+ eBird species**
  recorded across its 9 hotspots and is a National Audubon **Important
  Bird Area** — real, cited figures, not this project's estimate.
- Everything else on the map (wetland/water/protected-land geometry) is
  the actual shape returned by the live government services listed
  above, simplified only for file size, never altered in substance.

### Limitations (Massey pilot)

- GA strike reporting is voluntary and underreported — the "zero
  strikes at MD1" result above reflects *reporting*, not necessarily
  *absence of risk*.
- Bird-observation coverage this close to a small, non-towered field is
  sparse; eBird/DNR data describes Millington WMA generally, not MD1's
  immediate airspace.
- No live FAA ArcGIS airport/runway layer could be reached to
  independently re-verify MD1's coordinates (worked around via
  cross-checking three other public sources instead — see
  `docs/OVERNIGHT_REPORT.md`).
- The seasonal panel is a synthesis of cited public sources, not a
  trained or validated model — several rows are explicitly marked
  "inference" rather than "sourced" (see `docs/MIGRATION_NOTES.md` §7).
- See "Scientific limitations" further below for limitations that apply
  to the broader project too.

### Next steps

- Add NLCD land-cover context (raster; needs a tile/image-service
  integration this pass didn't have time to build — see
  `docs/OVERNIGHT_REPORT.md` TODOs).
- Partner with Massey Aerodrome's operator for any local wildlife
  observations not in any public database.
- Re-attempt a live FAA ADDS/NASR ArcGIS feed for independent airport
  data verification.
- Get the full list of Millington WMA's 9 eBird hotspots (only 1 was
  identified this pass).

---

## The broader BirdStrikeGeo system

## The problem

Wildlife strikes to aircraft are a real, ongoing aviation-safety
concern. Two genuinely different questions come up when studying them:

1. **Given that a strike was reported, was it damaging?** Some
   information is usually known at strike-report time (species, flight
   phase, speed, conditions) that correlates with whether the aircraft
   was damaged.
2. **Is wildlife activity around a given airport, right now, elevated or
   not?** Birds migrate seasonally and daily; geographic context
   (proximity to water, migration corridors, monitored bird-activity
   data) plausibly says something about relative risk exposure.

These are **not the same question**, and conflating them is a common
mistake. BirdStrikeGeo keeps them explicitly separate.

## What this project actually predicts

**As of the Phase 1/2 audit and consolidation** (see
`DATA_AUDIT_REPORT.md`, `LEGACY_SYSTEMS.md`), each task now has a
PRIMARY (current, authoritative) implementation and a preserved LEGACY
one — the same treatment `synthetic_demo/` has always gotten.

| Task | Question answered | Primary implementation | Legacy implementation |
|---|---|---|---|
| **A — Damage model** | *Given a reported wildlife strike*, estimated probability it caused aircraft damage. | `/ga-damage` — calibrated CatBoost, confirmed GA population only | `/damage` — PyTorch NN, all aircraft types (see `LEGACY_SYSTEMS.md`) |
| **B — Bird-hazard / activity index** | A relative measure of bird presence/hazard for an airport during a time window, from nearby bird-migration monitoring. | `/hazard` — FAA-derived species-severity risk joined to local Trektellen activity | `/activity` — a transparent `activity_index` formula (see `LEGACY_SYSTEMS.md`) |

**Neither task predicts the probability that a wildlife strike will
occur.** That would require knowing how many flights *didn't* have a
strike — a flight-exposure denominator (e.g. BTS T-100 departures) this
project does not yet have. See "Scientific limitations" below.

## Why bird migration and geography matter

Bird activity near an airport isn't uniform across the year or the day:
migration season, dawn/dusk timing, proximity to water and wetlands, and
recent local activity all plausibly shift risk exposure. Task B exists
to explore whether *publicly available bird-migration monitoring data*
can say anything useful about that — while being honest that monitoring
coverage is sparse and uneven, so the resulting index is only as good as
the nearest available observations (surfaced explicitly via
`distance_warning` / `low_coverage_warning` on every result).

## Current development status

Functional skeleton, running end-to-end **on synthetic sample data**.
Real-data mode (`--mode real`) is fully wired up in every script and
fails gracefully — with an exact list of missing files and a pointer to
`DATA_DOWNLOAD_GUIDE.md` — until you supply real FAA/Trektellen data.
90 automated tests pass without any real data or network access.

---

## Architecture diagram (Task A — DamageNet)

```
raw strike record (34 FAA fields, alias-resolved)
        │
        ▼
leakage-safe feature selection (damage_flag, cost, injuries, ... BLOCKED)
        │
        ▼
time/season features (cyclical month/hour, dawn/dusk via sunrise-sunset)
        │
        ▼
preprocessing (fit on TRAIN split only)
  numeric  → impute (median) → standardize
  categorical → rare-category bucketing → one-hot encode
        │
        ▼
   encoded_input (84 features, sample data)
        │
        ▼
   Linear(64) → ReLU → Dropout(0.20)
        │
   Linear(32) → ReLU → Dropout(0.10)
        │
   Linear(1)                                    ← raw logit
        │
   sigmoid (inference only)
        │
        ▼
"Estimated probability of aircraft damage,
 conditional on a reported wildlife strike"
```

## Data-flow diagram (both tasks)

```
data/raw/*  (real, gitignored)  ──┐
data/sample/*  (synthetic, committed)  ──┤
                                          ▼
                              scripts/*.py  (birdstrikegeo.cli wraps these)
                                          │
        ┌─────────────────────────────────┼─────────────────────────────────┐
        ▼                                 ▼                                 ▼
 prepare_data.py                build_geospatial_features.py       train_models.py
 (FAA ingest → target →         (Trektellen ingest → CRS-aware      (baselines + DamageNet
  leakage-safe features →        joins → activity features →        → threshold tuning →
  chronological split)           GeoJSON/GPKG/GeoParquet exports)    evaluation → checkpoint)
        │                                 │                                 │
        ▼                                 ▼                                 ▼
data/processed/*                data/processed/layers/*          models/damage/*.pt
results/damage/*_quality*.json  results/activity/*_quality*.json  results/damage/*
                                          │
                                          ▼
                                       app.py  (Flask, 3 modes)
                                  /synthetic  /damage  /activity
```

---

## Quick start (sample data — no downloads required)

> **If this repo lives under iCloud Drive (e.g. `~/Documents`)**, exclude
> `.venv` from sync BEFORE installing anything, or every Python
> invocation can silently degrade to 100-250x slower (confirmed: a bare
> `import pandas` took 255 seconds with `.venv` iCloud-synced vs. under
> 1 second with it excluded) and large files under `data/` can get
> evicted to 0-byte placeholders that hang on read until re-downloaded
> (`brctl download <path>`):
> ```bash
> mv .venv .venv.nosync && ln -s .venv.nosync .venv
> ```
> Do this every time `.venv` is recreated from scratch in this location.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pip install -e .

python -m birdstrikegeo.cli generate-sample-data
python -m birdstrikegeo.cli prepare-data --mode sample
python -m birdstrikegeo.cli build-geo-features --mode sample
python -m birdstrikegeo.cli train --task damage --mode sample
python -m birdstrikegeo.cli evaluate --task damage --mode sample
python -m birdstrikegeo.cli export-layers --mode sample
python -m birdstrikegeo.cli run-app
# open http://localhost:5001
```

Or run the test suite (no data generation needed first — it generates
its own fixtures):

```bash
pytest tests/ -v
```

## Moving to real data

```bash
# after downloading real files into data/raw/ - see DATA_DOWNLOAD_GUIDE.md
python -m birdstrikegeo.cli validate-data --mode real
python -m birdstrikegeo.cli prepare-data --mode real
python -m birdstrikegeo.cli build-geo-features --mode real
python -m birdstrikegeo.cli train --task damage --mode real
```

Every `--mode real` command checks for its required files first and
exits with an exact list of what's missing (never a raw stack trace) if
something isn't there yet.

---

## The five kinds of data in this repository

| Kind | Where | Real or synthetic? | Used by |
|---|---|---|---|
| **Synthetic educational data** | `synthetic_demo/` | 100% synthetic, hand-designed | The original 8-input neural-network demo — unrelated to BirdStrikeGeo's real tasks. |
| **Sample integration fixtures** | `data/sample/` | 100% synthetic, deterministic (seed 42) | Exercises the full BirdStrikeGeo pipeline (`--mode sample`) without downloads. |
| **Real FAA strike data** | `data/raw/faa_wildlife_strikes.csv` | Real, user-downloaded | Task A, `--mode real`. |
| **Real Trektellen data** | `data/raw/trektellen_*.csv` | Real, user-downloaded, requires provenance record | Task B, `--mode real`. |
| **Future flight-exposure data** | `data/raw/bts_t100_departures.csv` (placeholder) | Real, not yet integrated | A future, more rigorous strike-*probability* model — see limitations below. |

## Project structure

```
synthetic_demo/          Original educational demo (preserved, self-contained)
src/birdstrikegeo/       The BirdStrikeGeo package
  schemas/                 Canonical field definitions (FAA, Trektellen, airports, weather)
  data/                     Ingestion, column-alias resolution, validation, quality reports
  geo/                      CRS strategy, spatial/temporal joins, layer exports, ArcGIS adapter
  features/                 Target construction, leakage guard, damage/activity feature building
  models/                   DamageNet (PyTorch), baselines, activity_index formula, checkpoints
  training/                 Chronological splitting, DamageNet training loop, threshold tuning
  evaluation/                Metrics, calibration, bootstrap CIs, explainability, plots
  inference/                 predict_damage(), calculate_activity_for_airport()
  cli.py                    python -m birdstrikegeo.cli ...
scripts/                  Standalone, independently-runnable pipeline scripts
configs/                  YAML configuration (no important choices hardcoded)
data/{raw,sample,interim,processed}/
templates/, static/, app.py    Flask app: 3 modes (synthetic / damage / activity)
tests/                    90 tests, no real data or network access required
.github/workflows/tests.yml    CI: sample pipeline + tests on every push
```

## Documentation map

- **`DATABASE.md`** — the consolidated SQLite database (`data/birdstrikegeo.db`): schema, example queries, how to rebuild it. Start here for the fastest way to explore this project's data.
- **`DATA_AUDIT_REPORT.md`** — Phase 1 repository/data audit: what exists, what's duplicated, what's unverified.
- **`LEGACY_SYSTEMS.md`** — which pipeline is primary vs. legacy for each task, and why.
- **`BIRD_DATA_SOURCE_COMPARISON.md`** — eBird/BirdCast/USGS/Movebank/Motus/Audubon/Esri source comparison for future bird-data integration.
- **`DATA_CARD.md`** — every dataset, real and synthetic, and its known limitations.
- **`MODEL_CARD.md`** — both models' architecture, training, sample-data results, and limitations.
- **`GEOSPATIAL_METHODS.md`** — CRS strategy, distance-decay weighting, layer exports, ArcGIS interoperability, H3 grid indexing.
- **`ESRI_DISCUSSION_NOTES.md`** — a project summary and 20 open GIS design questions for a real analyst.
- **`DATA_DOWNLOAD_GUIDE.md`** — exactly what to download and where to put it.
- **`reports/latest/data_inventory.json`** — machine-readable data inventory (row counts, columns, missingness per file).

## Scientific limitations

- FAA wildlife-strike reporting is not a complete census of all strikes.
- Trektellen sites are not uniformly distributed.
- Observer effort varies session to session.
- Visible migration counts, captures, and nocturnal flight calls measure
  different processes and are never silently combined.
- A distant monitoring site may not represent activity at a given
  airport.
- Missing observations do not mean zero birds.
- Reported damage may have missingness or reporting bias.
- Correlation does not demonstrate causation.
- An activity index is not a certified operational risk forecast.
- Results from Europe (denser Trektellen coverage) may not generalize to
  North America.
- Trektellen's usefulness for a given airport depends entirely on
  spatial and temporal proximity of the nearest monitoring.
- A true strike-*probability* model requires defensible non-strike or
  flight-exposure observations this project does not yet have.

This project is a demonstration of a responsible approach to a hard,
data-limited problem — not a finished operational tool.
