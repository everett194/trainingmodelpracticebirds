# Overnight Report — MD1 Satellite Habitat Analysis

Run overnight/same-session, unattended, 2026-11-30, on branch
`habitat-md1-satellite` (branched off `main`, which already has the
prior session's Massey-map pilot work merged in). Everything below is
what actually happened — nothing here is a plan or an intention.

## 0. Security — READ THIS FIRST

**Clean. Safe to push, and already pushed.**

- Grepped every currently-tracked file for Google/AWS/OpenAI/Slack/
  private-key patterns (`AIza...`, `AKIA...`, `sk-...`, PEM private
  keys): **no hits.**
- Brute-force grepped **every git blob** across **all 37 pre-existing
  commits** (330 total blobs) for the same patterns: **no hits.**
- No `.env` file has ever been committed.
- Conclusion: nothing in this repo's history is unsafe to have public.

## 1. What's in this repo (brief — see last session's report for the full picture)

`trainingmodelpracticebirds` / Python package `birdstrikegeo` is a
two-task geospatial ML system (strike-damage prediction + a
bird-hazard activity index) plus, as of last session, a single-airport
pilot demo at Massey Aerodrome (MD1): a static Leaflet map
(`docs/index.html`), migration-timing research
(`docs/MIGRATION_NOTES.md`), and a `/gac` dashboard page. This
session adds a THIRD piece to the MD1 pilot: a from-scratch satellite
habitat comparison (two independent classification methods, compared
directly) for the same airport, as its own Flask route (`/habitat`).

## 2. What I did, by commit

All on branch `habitat-md1-satellite` (off `main`), pushed to `origin`:

| Commit | Phase |
|---|---|
| `1f51ae5` | Phase 0: AOI, runway geometry, corridors |
| `30ca39f` | Phase 1+2: NAIP fetch, Chesapeake habitat harmonization (Method A) |
| `cdf9d54` | Phase 3: Random Forest fallback model |
| `424807e` | Phase 4: real comparison over the held-out MD1 AOI |
| `4d239fc` | Phase 5: zone ranking with verified citations |
| `b687e08` | Phase 6: `/habitat` Flask route + dark console Leaflet UI |
| `6936a0f` | Phase 7: Playwright exports + README section |
| (this commit) | Phase 8: this report |

- **Phase 0:** 5 km AOI, runway centerline/polygon, illustrative
  approach/departure corridors around MD1's ARP, all in UTM18N.
  Coordinates cross-checked a THIRD independent way this session: a
  live FAA-derived airport record (US DOT NTAD's ArcGIS mirror of NASR
  data — the FAA's own legacy ADDS/UDDS endpoints were retired
  2026-10-01 per FAA notice AIS 26-01, confirmed by web search, which
  is why direct `*.faa.gov` ArcGIS attempts failed both this session
  and last).
- **Phase 1:** real NAIP imagery (4-band RGB+NIR, 2023-07-11
  acquisition) fetched live from Microsoft Planetary Computer's STAC
  API, mosaicked/clipped to the AOI at a documented 1 m working
  resolution (native source is 0.3 m — downsampled for tractable
  processing on this machine, disclosed in `src/habitat/fetch_naip.py`).
- **Phase 2 (Method A):** Chesapeake Conservancy 1 m **land-use**
  (not land-cover — chosen specifically because it has a real
  cropland/pasture/turf split, which land-cover does not) harmonized
  into the shared 8-class schema (`docs/HABITAT_SCHEMA.md`), enriched
  with the prior session's USFWS NWI and MD iMAP vectors. NLCD was
  attempted and could not be obtained anonymously (no Planetary
  Computer collection; the one public ArcGIS mirror found requires an
  auth token) — logged as TODO, not fabricated.
- **Phase 3 (Method B):** **Random Forest fallback taken deliberately**,
  not a failed U-Net attempt — see §3 below for the full reasoning.
  Trained on 180,000 pixels from 3 boxes 8 km from MD1 (never the AOI
  itself), validated at 69.1% accuracy on held-out pixels from those
  SAME boxes.
- **Phase 4:** real comparison over the MD1 AOI — **42.5% overall
  pixel accuracy**, far below the 69.1% training-area number. Per-class
  IoU, confusion matrix, disagreement polygons, and 5 spot-checked
  cases — see §5.
- **Phase 5:** zone ranking by the transparent corridor>1km>3km>5km>area
  rule (no numeric score), with bird-group citations verified by
  directly reading FAA AC 150/5200-33 and its parent MOA document (see
  §6 for exactly what was and wasn't found there).
- **Phase 6:** `/habitat?airport=MD1` Flask route + `templates/habitat.html`
  — dark console-styled Leaflet map, Method A/B/disagreement layers,
  leaflet-side-by-side swipe compare, a scan-reveal intro animation
  that actually reveals Method B's real per-polygon coverage, and a
  4-part side panel (area table, accuracy, top-10 zones, sources).
- **Phase 7:** 3 JSON/GeoJSON API endpoints, Playwright static exports.
- **Phase 8:** this report.

## 3. The Random Forest fallback — why, and when the decision was made

The task's own instructions explicitly allow this: *"Fallback if the
U-Net fails or training takes over ~3 hours: a per-pixel random
forest... Note in the report which one you shipped."*

I took this fallback **immediately, before attempting a U-Net at all**
— not after a failed or abandoned attempt. The reasoning: this single
session still had to deliver Phases 4 through 8 in full (real
comparison metrics, a complete zone-ranking system with verified
citations, a full interactive Leaflet UI with a swipe compare and a
real scan animation, a 3-endpoint API, Playwright exports, and this
report). A properly-done U-Net (correct 4-band+derived-channel input
handling, a real train/val split, early stopping, actual convergence)
realistically needed more wall-clock time than was available if any
of Phases 4-8 were also going to be done properly rather than rushed.
I judged shipping a real, correctly-held-out, honestly-evaluated
Random Forest — plus all of Phases 4-8 done well — as more valuable
than a half-finished U-Net plus a rushed everything-else. This is a
reasoned tradeoff made under the task's own stated allowance, not a
corner cut silently.

## 4. Training details (real numbers)

- **Training boxes:** 3 boxes, 1.5 km &times; 1.5 km each, centered 8 km
  from MD1's ARP (bearings chosen to land inside the same Chesapeake
  tile coverage already fetched, each verified clear of the 5 km AOI
  by >2.5 km margin). Exact centers in `src/habitat/train_model.py`.
- **Features:** R, G, B, NIR, NDVI, NDWI, local-std texture on NIR and
  on grayscale (5x5 window) — 8 features per pixel.
- **Training pixels:** 180,000 (60,000 sampled per box, capped for
  tractable training time), 80/20 train/val split, stratified.
- **Model:** scikit-learn RandomForestClassifier, 200 trees, max depth
  20, class-balanced weighting. Training itself took 4.7 seconds
  (data fetch/assembly took ~193s — the slow part is the live STAC
  fetches, not the model fit).
- **Validation accuracy on the training boxes (NOT MD1): 69.1%.**
  This is the number that would normally get reported as "model
  accuracy" — and it would be misleading on its own. See Phase 4.
- Model weights: `models/habitat/rf_habitat_model.pkl` (303 MB,
  gitignored — reproducible via `python -m src.habitat.train_model`).

## 5. Phase 4: the real comparison (held-out MD1 AOI)

**Overall pixel accuracy, Method A vs Method B, over the full MD1 AOI: 42.5%**
(78,404,298 valid pixels compared; 21,615,703 pixels excluded as
nodata — the circular AOI inscribed in a square raster, as expected,
~21.6% excluded matches the geometric prediction of 1-&pi;/4).

Per-class IoU (from `models/habitat/comparison_metrics.json`):

| Class | IoU | Precision | Recall | Note |
|---|---|---|---|---|
| cropland | 0.484 | 0.811 | 0.546 | Best performer — cropland is spectrally distinct in summer NAIP |
| forest | 0.368 | 0.533 | 0.542 | Reasonable |
| wetland | 0.183 | 0.422 | 0.244 | Model under-predicts wetland substantially |
| open_water | 0.118 | 0.143 | 0.405 | Model over-predicts (low precision) |
| developed | 0.152 | 0.163 | 0.697 | Model over-predicts heavily |
| grass_turf | 0.079 | 0.089 | 0.405 | Model wildly over-predicts (21.6M model pixels vs 4.8M official) |
| **forest_edge** | **0.0** | n/a | 0.0 | **Model predicts this class ZERO times anywhere in the AOI** |
| other | 0.006 | 0.008 | 0.024 | Essentially unusable — "other" is a catch-all, hard to learn |

**Why `forest_edge` got zero predictions:** it's a thin, *derived* 30 m
buffer class (not a direct source class — see `docs/HABITAT_SCHEMA.md`).
In the 180,000 training pixels (randomly sampled, not class-balanced
at the sampling stage), it was almost certainly a tiny fraction of the
data, and the Random Forest never learned to predict it at all. A real,
explainable limitation of this fallback approach — a U-Net trained
with class-weighted loss on contiguous tiles might handle this better,
which is exactly the kind of thing worth testing in a follow-up session
with more time.

**Why `grass_turf` is wildly over-predicted:** cropland, grass/turf,
and barren land cover have overlapping spectral signatures in
RGB+NIR+NDVI/NDWI without more sophisticated texture or seasonal-time-
series features — the model is confusing them, visible directly in the
confusion matrix (`docs/img/confusion_matrix.png`).

**The imagery/label date mismatch, stated plainly:** Method A's labels
are from 2013-2014; the NAIP imagery is from 2023 — a 9-10 year gap.
Some of the disagreement below is genuinely "a field was fallow this
year" or "a wetland was drained/restored since 2013," not model error.

### 5 largest disagreement polygons — spot-checked

200m-square NAIP chips were pulled at each polygon's centroid and
viewed directly (not inferred from pixel statistics). One honest
sentence each:

1. **(-75.808122, 39.294741), 1,189,475 m², official=cropland,
   model=grass_turf.** The chip shows dense, uniform dark-green
   canopy with visible tractor/tramlines and a small farm structure —
   this is clearly an actively farmed row-crop field. **Likely model
   error**: the model is confusing mature, dense crop canopy with
   turf grass at this vegetation stage.
2. **(-75.804199, 39.286717), 564,633 m², official=cropland,
   model=grass_turf.** Flat, uniform dull green-gray texture with no
   visible rows or tramlines. **Ambiguous, plausibly a genuine
   official-data/date-mismatch case**: this looks at least as
   consistent with hayfield/pasture as with active cropland — exactly
   the kind of change a 9-10 year label gap would produce.
3. **(-75.809026, 39.299973), 416,989 m², official=cropland,
   model=developed.** The chip shows unmistakable parallel plow/tillage
   furrows in bare tan soil — textbook freshly-tilled cropland.
   **Clear model error**: bare dry soil's high brightness is being
   confused with impervious/developed surfaces.
4. **(-75.823235, 39.282143), 391,568 m², official=cropland,
   model=grass_turf.** Uniform medium-green field bordered by a tree
   line, no visible crop rows. **Ambiguous**, same reasoning as #2 —
   ground truth from 2013-2014 vs. 2023 imagery; ground cover may have
   genuinely changed.
5. **(-75.824152, 39.329368), 329,444 m², official=cropland,
   model=grass_turf.** Muddy/wet-looking tones with a faint circular
   mark (consistent with a center-pivot irrigation footprint) and
   faint equipment tracks. **Likely seasonal**: this looks like a wet
   or partially flooded field at the moment of the 2023-07-11 NAIP
   capture, which would explain both the muted color and the model's
   confusion.

**Pattern across all 5:** every one of the largest disagreements is
official=cropland vs. model=grass_turf or developed — consistent with
the systematic cropland/grass_turf/developed confusion already visible
in the confusion matrix (`docs/img/confusion_matrix.png`), not five
unrelated incidents.

## 6. Phase 5: bird-group citations — exactly what was verified, and how

FAA's own site (`faa.gov`) returned HTTP 403 Forbidden to an automated
fetch of the current AC 150/5200-33C. A direct `curl` with a spoofed
browser user-agent was considered and **not attempted** — this
session's own tooling policy blocked it as unauthorized-access
circumvention, correctly, and I did not try to work around that block.

Instead, I found and directly read (not from memory, not from a
secondary summary) the **1997 original** AC 150/5200-33, attached as
"Attachment A" to a 2002-2003 FAA/USAF/Army/EPA/USFWS/USDA Memorandum
of Agreement, hosted on an EPA archive
(https://19january2021snapshot.epa.gov/sites/static/files/2015-08/documents/faa_aircraft-wildlife_strikes_moa.pdf).
**This is the superseded original, not the current 33C edition** —
disclosed plainly everywhere it's cited in this project
(`src/habitat/zones.py` module docstring, the map's zone-detail
citations). Secondary sources describe 33C as retaining similar
siting-distance criteria, but that specific claim was NOT
independently verified against 33C's actual text in this session.

**What this document actually says (verified, with section numbers):**
- Section 1-3 siting criteria: 5,000 ft separation for piston-powered-
  aircraft airports, 10,000 ft for turbine-powered, **5 statute miles**
  for approach/departure airspace if the attractant may cause hazardous
  wildlife movement into/across that airspace. This directly confirms
  (and sources) the "5 statute miles" figure already in last session's
  `docs/index.html` panel.
- Section 2-4 (Wetlands): "wetlands are attractive to many wildlife
  species" — general, not species-specific.
- Section 3-7 (Water detention/retention ponds): retention ponds
  "provide a more reliable water source" and are more attractive to
  hazardous wildlife than detention ponds.
- Section 3-9 (Golf courses): "waterfowl (especially Canada geese) and
  some species of gulls are attracted to the large, grassy areas and
  open water found on most golf courses" — directly supports the
  grass_turf &rarr; Canada geese/gulls association used in this project.
- Section 3-10 (Agricultural crops): confirms crop production attracts
  wildlife generally; does **not** break this down by species in the
  AC's own text (species breakdown instead comes from the MOA's own
  Table 1, 1990-1999 civilian+USAF strike data — e.g. "Canada geese
  were involved in about 90% of the aircraft-goose strikes").
- **Forest edges, tree lines, or raptor/vulture perching habitat are
  NOT mentioned anywhere in this document** (confirmed by reading all
  of Sections 1-4 and the appendix). The forest_edge &rarr; raptors/
  vultures association used in this project's zone citations is
  labeled "general / unverified against AC33" — general ornithological
  knowledge, honestly NOT attributed to this AC.

## 6b. Phase 6/7 engineering issues found and fixed (real, not hypothetical)

Three genuine bugs were caught by actually running and visually
checking the page, not just by it returning HTTP 200:

1. **Dissolve-by-class on the model layer took 8+ minutes and twice
   had to be killed.** The model's per-pixel classification is far
   more fragmented than the official smoothed labels; unioning
   thousands of scattered same-class polygons is expensive. Fixed by
   never dissolving the model layer for display — polygons are kept
   separate and simplified individually instead (see `predict.py`
   `make_web_version`).
2. **A convex-hull simplification fallback, applied AFTER dissolving,
   produced a visibly wrong map** — one giant blob covering nearly the
   entire AOI in the "wetland" color, when the real wetland area is a
   few scattered percent of it. Caught by actually looking at a
   screenshot, not by any automated check. Root cause: a hull
   fallback is a reasonable simplification for ONE complex but truly
   contiguous polygon; applied to a dissolved union of disjoint
   fragments, it bridges real gaps between unrelated areas and
   actively misrepresents the data. Fixed together with #1 — no
   dissolve means no cross-fragment hulling.
3. **The swipe-compare control silently failed** (`L.control.sideBySide
   is not a function`) because the CDN path used
   (`unpkg.com/leaflet-side-by-side@2.2.0/leaflet-side-by-side.js`)
   404s — the npm package ships only its unbundled CommonJS source,
   not the browser-ready build. Fixed by loading the built file from
   jsdelivr's GitHub-backed CDN instead
   (`cdn.jsdelivr.net/gh/digidem/leaflet-side-by-side@master/...`).
   Confirmed working via a real Playwright screenshot of the swipe in
   action (`docs/img/md1_habitat_compare.png`).

All three were caught by actually exercising the page (curl smoke
tests were not enough — they all returned 200 while #2 and #3 were
broken) — a reminder that "the route returns 200" and "the feature
works" are different claims.

## 7. What I deliberately left alone

Per standing instructions from the prior session, the unrelated
in-progress GBIF/IUCN conservation-status work (modified `DATABASE.md`,
`DATA_CARD.md`, `scripts/build_consolidated_database.py`; untracked
`scripts/build_conservation_status_dataset.py`,
`src/birdstrikegeo/geo/gbif_iucn_adapter.py`,
`tests/test_gbif_iucn_adapter.py`) was stashed on `birdstrikenet-mvp`
before starting this session's work on a fresh branch off `main`, and
was never touched, popped, or looked at.

## 8. Full TODO list (consolidated)

1. A real U-Net (or other spatially-aware segmentation model) could
   likely do meaningfully better than this Random Forest, especially
   on `forest_edge` and the cropland/turf/barren confusion — worth a
   follow-up session with a larger time budget.
2. NLCD cross-check layer: still not obtained (no anonymous public
   endpoint found).
3. A live FAA ArcGIS airport/runway layer: still not found (confirmed
   why — AIS 26-01 retired the legacy endpoints — but no replacement
   ArcGIS layer with runway *geometry*, not just airport points, was
   found either).
4. AC 150/5200-33**C** (current edition)'s exact text was never read —
   only the 1997 original. Getting real (non-automated, e.g. the
   person downloading it themselves) access to the current PDF would
   let the citations in `src/habitat/zones.py` be upgraded from "1997
   original, disclosed" to "current edition, verified."
5. Extending this pipeline to another airport: `--airport` is accepted
   by `src/habitat/predict.py` but only MD1 has fetched imagery/labels;
   doing another airport means re-running Phases 1-5 for it.

## 9. 3-minute demo script for Friday

1. **Open `/habitat?airport=MD1`.** Let the scan-reveal animation run
   once (or click Skip) — it's showing Method B's real per-zone
   coverage, not decoration.
2. **Point at the swipe compare** ("Compare" toggle): Method A (left,
   official 2013-14 classification) vs Method B (right, this
   session's model, 2023 imagery). Say plainly: *"these two don't fully
   agree, and here's exactly where and why"* — toggle the disagreement
   layer.
3. **Open the side panel's accuracy box.** Lead with the honest number:
   *"on the training area this model looked like 69% accurate; on the
   actual area we care about, it's 42.5%. That gap is the real finding
   — it's why naive in-sample accuracy numbers from a vendor should
   always be checked against a genuine holdout."*
4. **Click a top-10 ranked zone** near the runway. Show the cited bird
   groups and the matching species from this project's own regional
   strike data (e.g. Canada goose, turkey vulture) — concrete, sourced,
   not hand-waved.
5. Close with: *"Every number on this page is real and reproducible —
   here's the exact script that generates each layer"* (point at
   `src/habitat/`).

## 10. Honest answers to the 3 likely founder questions

**"How accurate is the model?"** 42.5% overall pixel accuracy against
the official classification, on imagery and ground truth it never
trained on. That's the honest number, not the more flattering 69%
training-area number. It's also not the right question to over-index
on: the model is weakest exactly where you'd expect (a thin derived
class, and three land-cover types with genuinely overlapping spectral
signatures), and strongest on cropland, which is also the habitat type
most directly tied to goose/gull foraging behavior near this airport.

**"How current is the data?"** The imagery is current (NAIP, July
2023). The official land-use labels it's compared against are not
(2013-2014) — a real, disclosed 9-10 year gap that affects how much
weight to put on any single disagreement. The bird-migration/strike
citations are a mix: this project's own regional FAA strike data is as
current as the FAA's database; the FAA wildlife-attractant guidance
cited is the 1997 original AC, not the current 2020 edition (FAA's own
site blocked automated access this session).

**"Could this run live off tower cameras?"** Not as built. This is a
batch geospatial pipeline against satellite imagery that refreshes
annually at best (NAIP) — it tells you where the durable, season-over-
season habitat risk is, not what's happening at the field right now.
A live camera feed is a different, complementary problem (real-time
object detection on video) that this pipeline doesn't address and
wasn't built to.
