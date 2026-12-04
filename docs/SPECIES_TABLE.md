# MD1 (Massey Aerodrome) cited species table

Species of interest for BirdStrikeNet's Massey Aerodrome / MD1 (Kent
County, MD) analysis, with every fact cited to a real, checkable
source. No number, behavior claim, or citation in this table was
invented — anywhere evidence was thin, that is written out plainly
("TODO / unverified" or "not in FBBO dataset") instead of guessed at.

## Plain-language note on the "damage probability" column — read this first

This project's own damage-risk model (a Bayesian/shrinkage estimator
in `src/birdstrikegeo/dashboard/shrinkage.py`) needs this project's
local strike database (`data/birdstrikegeo.db`), which is **not
available in tonight's working copy** — it's built from a 156 MB raw
FAA export that only exists on the original machine, and that machine
is currently inaccessible. We also checked the live FAA bulk
strike-database download (wildlife.faa.gov) directly tonight and it is
genuinely down — it returns an HTML error page, not data. This is a
real, verified outage, not something we skipped.

So the "damage probability" column below is **not** BirdStrikeNet's
own model output. It is a **substitute, honestly labeled**: the FAA's
own 1990–2025 national report states that, across the 33 species most
frequently struck in 2025, heavier birds are reliably more likely to
cause damage when struck (R² = 0.85 — a strong statistical
relationship) — specifically, **every 100 grams of body mass adds
about 1.13 percentage points of damage likelihood**, nationally. We
applied that one published relationship to each species' own body
mass to get a transparent, back-of-envelope relative score (shown with
the arithmetic, in the table). It tells you how a species' *mass alone*
would push its damage risk relative to other species in this table,
nationally — it does **not** account for MD1's airport traffic,
terrain, altitude profile, or local strike history, which is exactly
what the project's own Bayesian model is built to do once the local
database is back. Treat this column as a rough, size-based ranking
tool for tonight's demo, not as a calibrated probability.

## Months-present caveat

eBird was not available this session (no API key configured, and the
eBird adapter in this codebase is a documented placeholder with no
real download logic — we did not attempt any eBird network call).
"Months present near MD1" below comes **only** from the Foreman's
Branch Bird Observatory (FBBO) banding data already exported into this
repo (`data/reference/trektellen_fbbo_yeartotals_all_presets.xlsx`,
`..._index.csv`, and the companion PDF). FBBO is a real Kent County,
MD banding station — but it catches birds in **mist nets**, which
structurally cannot catch large, soaring, or open-field flocking
species (geese, vultures, gulls, cormorants, swallows-in-flight,
starlings-in-the-field). This project's own taxonomy code
(`src/birdstrikegeo/dashboard/taxonomy.py`, `banding_detectable`
field) documents this exact limitation. So for those species, FBBO
genuinely has little or no data — that is written below as "not in
FBBO dataset," which means "structurally not catchable by mist nets,"
**not** "absent from MD1." No month was invented to fill the gap.

## Habitat classes

Habitats are mapped only onto this project's existing 8-class schema
(`src/habitat/schema.py` `CLASSES`, documented in
`docs/HABITAT_SCHEMA.md`): `open_water`, `wetland`, `forest`,
`forest_edge`, `cropland`, `grass_turf`, `developed`, `other`. No new
classes were invented.

## Additional species added from FBBO data

The task asked us to add any additional large flocking species the
FBBO data itself shows are common near Kent County, MD. Because FBBO
is mist-net data, it structurally cannot show "large" flocking species
(see above) — but it does show **Red-winged Blackbird** is one of the
most frequently captured species in the entire 2017–2026 dataset
(2,953 combined captures across March–May, Aug–Sep, Nov per
`trektellen_fbbo_yeartotals_all_presets.xlsx`; 2,399 in the companion
2016–2025 annual-totals PDF), and it is a textbook large-flock species
(roosts of thousands to millions, Cornell Birds of the World). It is
added below as the one data-justified addition. No other species in
the FBBO top-40 by volume is a large/flocking species in the
aviation-hazard sense (the rest are small resident/migrant songbirds
such as White-throated Sparrow, Song Sparrow, Gray Catbird — real FBBO
data, just not relevant additions for this table).

---

## Table

| Species | FAA taxonomy group¹ | Body mass (g)² | Flocking behavior³ | Habitats (8-class schema)⁴ | Months present near MD1⁵ | Damage-likelihood proxy⁶ (NOT the project's Bayesian model — see caveat above) |
|---|---|---|---|---|---|---|
| Canada goose (*Branta canadensis*) | waterfowl | Mean 4,181 / Max 4,727 | Highly gregarious; flocks of up to thousands outside breeding season (Cornell All About Birds, "Canada Goose"). FAA's own 2025 report notes multiple geese were seen/struck in 65% of Canada goose strike events. | `grass_turf`, `cropland`, `open_water`, `wetland` | Not in FBBO dataset — large waterfowl are not mist-net catchable (`taxonomy.py` `banding_detectable=False`); zero records in all 12 FBBO month sheets. | 4,181g ÷ 100 × 1.13% = **47.25** (relative units, not a probability) |
| Turkey vulture (*Cathartes aura*) | vultures | Mean 2,006 / Max not reported | Roosts communally, sometimes in large numbers (dozens–hundreds), and often soars/forages in loose groups ("kettles") (Cornell All About Birds, "Turkey Vulture"). | `forest`, `forest_edge`, `cropland`, `grass_turf`, `other` | Not in FBBO dataset — soaring raptor, not mist-net catchable; zero records. | 2,006g ÷ 100 × 1.13% = **22.67** |
| Black vulture (*Coragyps atratus*) | vultures | Mean 2,159 / Max not reported | Highly social; communal roosting and foraging, generally more gregarious than Turkey Vulture (Cornell All About Birds, "Black Vulture"). | `forest_edge`, `cropland`, `grass_turf`, `developed`, `other` | Not in FBBO dataset — soaring raptor, not mist-net catchable; zero records. | 2,159g ÷ 100 × 1.13% = **24.40** |
| Gulls (group — Ring-billed Gull *Larus delawarensis* & Herring Gull *Larus argentatus* as the two most relevant Chesapeake-region species; see `taxonomy.py` `gulls` group) | gulls | Ring-billed: Mean 566 / Max 650. Herring: Mean 1,147 / Max 1,775. | Forage and roost in large, dense flocks, especially at open water, agricultural fields, and human food sources (Cornell All About Birds, "Ring-billed Gull" and "Herring Gull"). FAA's own report lists gulls among the three bird groups with the most *damaging* strikes nationally (waterfowl, raptors, gulls). | `open_water`, `wetland`, `developed`, `grass_turf`, `cropland` | Not in FBBO dataset — gulls are not mist-net catchable; zero records for any gull species across all 12 month sheets. | Ring-billed: 566g ÷ 100 × 1.13% = **6.40**. Herring: 1,147g ÷ 100 × 1.13% = **12.96** |
| Double-crested cormorant (*Nannopterum auritum*) | large_waterbirds | Mean 2,089 / Max not reported | Colonial nester; forages and roosts in groups, often seen in long flight lines (Cornell All About Birds, "Double-crested Cormorant"). | `open_water`, `wetland` | Not in FBBO dataset — large waterbird, not mist-net catchable; zero records. | 2,089g ÷ 100 × 1.13% = **23.61** |
| Osprey (*Pandion haliaetus*) | raptors | Mean 1,568 / Max 1,900 | NOT a flocking species — solitary or paired hunter; only loose, non-social aggregations at migration stopovers (Cornell All About Birds, "Osprey"). | `open_water`, `wetland` | FBBO shows exactly **1** incidental banding record, in **August** (2023), per `trektellen_fbbo_yeartotals_all_presets.xlsx` (August sheet). Too small a sample to establish seasonality — reported as-is, not extrapolated. | 1,568g ÷ 100 × 1.13% = **17.72** |
| Mourning dove (*Zenaida macroura*) | doves_pigeons | Mean 123 / Max not reported | Forms small-to-medium flocks, especially during migration and at shared food/water sources (Cornell All About Birds, "Mourning Dove"). | `cropland`, `grass_turf`, `developed`, `forest_edge` | FBBO shows combined captures in **March, April, May, August, September, October, November** (207 total, 2017–2026), per the March–November sheets of `trektellen_fbbo_yeartotals_all_presets.xlsx`. Spring-through-fall presence confirmed by real capture data. | 123g ÷ 100 × 1.13% = **1.39** |
| European starling (*Sturnus vulgaris*) | songbirds_small | Mean 88 / Max 100 | Forms enormous flocks (murmurations), especially in winter, frequently mixed with blackbirds (Cornell All About Birds, "European Starling"). | `developed`, `grass_turf`, `cropland` | FBBO shows only **5** incidental records total — May (1), August (3), September (1) — per the May/August/September sheets. This is too few to characterize true seasonality: starlings are an open-field flocking species, and mist nets structurally undersample exactly that behavior (the same bias `taxonomy.py` documents for this group). Cornell All About Birds describes European Starling as a year-round resident in this region, which is a *separate, cited* source for presence — not inferred from the thin FBBO count. | 88g ÷ 100 × 1.13% = **0.99** |
| Barn swallow (*Hirundo rustica*) | songbirds_small | Mean 19 / Max not reported | Forages in loose flocks over open fields/water and forms large communal roosts during migration; colonial nester on structures (Cornell All About Birds, "Barn Swallow"). | `open_water`, `wetland`, `grass_turf`, `cropland`, `developed` | Not in FBBO dataset — zero records of "Barn Swallow" specifically in any of the 12 month sheets or the companion annual PDF (aerial forager, essentially never caught in a mist net at ground level). | 19g ÷ 100 × 1.13% = **0.21** |
| American kestrel (*Falco sparverius*) | raptors | Mean 132 / Max not reported | NOT a flocking species — solitary hunter; loosely gregarious at best during migration (Cornell All About Birds, "American Kestrel"). | `grass_turf`, `cropland`, `other`, `developed`, `forest_edge` | FBBO shows **2** incidental records, in **March and April** (2023), per the March/April sheets. Too small a sample for seasonal confidence; reported as-is. | 132g ÷ 100 × 1.13% = **1.49** |
| **Red-winged blackbird** (*Agelaius phoeniceus*) — *added from FBBO data, see note above* | songbirds_small | Mean 65 / Max 72 | One of the most gregarious North American landbirds — forms flocks (often mixed with other blackbirds/starlings) numbering in the thousands to millions at major post-breeding/winter roosts (Cornell All About Birds, "Red-winged Blackbird"). | `wetland`, `cropland`, `grass_turf` | FBBO shows combined captures in **March, April, May, August, September, November**, totaling **2,953** (2017–2026, `trektellen_fbbo_yeartotals_all_presets.xlsx`) / **2,399** (2016–2025, companion annual-totals PDF) — one of the top-10 most-captured species in the entire dataset, directly supporting "common and flocking near MD1." | 65g ÷ 100 × 1.13% = **0.735** (mean) to 72g ÷ 100 × 1.13% = **0.814** (max) |

---

### Footnotes / sources

1. FAA-common-name taxonomy group per this project's own
   `src/birdstrikegeo/dashboard/taxonomy.py` `classify()` function and
   `GROUP_LABELS` table (not re-derived — used as the project already
   defines it).
2. **FAA/USDA National Wildlife Strike Database, Appendix D,
   *Wildlife Strikes to Civil Aircraft in the United States,
   1990–2025*, Serial Report 32** (PDF pages 137–153 of
   `faa_wildlife_report_1990_2024.pdf`, extracted with `pypdf`). Body
   masses for birds in Appendix D are themselves sourced by FAA/USDA to
   Dunning (2008), per the appendix's own footnote — cited here exactly
   as the FAA report cites it. All ten required species plus
   Red-winged Blackbird were found by name in Appendix D; no
   substitute source was needed for body mass.
3. Cornell Lab of Ornithology, *Birds of the World* / *All About
   Birds* species accounts, as named per species above (one or two
   sentences paraphrased, source cited inline). The FAA report's own
   executive summary is additionally cited where it independently
   corroborates flocking/damage context (Canada goose, gulls).
4. This project's shared 8-class habitat schema,
   `src/habitat/schema.py` (`CLASSES` / `ID_TO_CLASS`) and
   `docs/HABITAT_SCHEMA.md` — no class outside this list was used.
5. `data/reference/trektellen_fbbo_yeartotals_all_presets.xlsx`
   (per-species, per-month sheets, "Combined (newly ringed + retraps)"
   row, "Total 2017–2026" column) and, as a cross-check,
   `data/reference/trektellen_fbbo_annual_banding_totals_2016-2025.pdf`.
   Both are real exports from Foreman's Branch Bird Observatory
   (Trektellen site 3460), a Kent County, MD banding station. eBird
   was not queried (no API key this session; see caveat above).
6. Arithmetic shown is `(mean body mass in grams ÷ 100) × 1.13%`,
   applying the FAA report's own stated national relationship ("For
   every 100-gram increase in body mass, there was a 1.13% increase in
   the likelihood of damage," R² = 0.85 for the 33 most-frequently-struck
   species of 2025) — quoted from page vi (PDF page 7) of
   `faa_wildlife_report_1990_2024.pdf`. This is a relative, mass-only
   index for ranking species in this table against each other, **not**
   a calibrated absolute probability and **not** this project's own
   Bayesian/shrinkage posterior (`src/birdstrikegeo/dashboard/shrinkage.py`),
   which requires `data/birdstrikegeo.db` — unavailable this session
   (see plain-language note above).

### What's TODO / unverified

Nothing in this table was fabricated. The explicit gaps, stated
plainly rather than guessed around, are: (1) the "Max" body mass for
Turkey Vulture, Black Vulture, Double-crested Cormorant, Mourning
Dove, Barn Swallow, and American Kestrel — Appendix D reports only a
mean for these species, so no max is given; (2) real seasonal presence
for Osprey, European Starling, and American Kestrel near MD1 rests on
very small FBBO incidental-capture counts (1, 5, and 2 records
respectively) and should be treated as weak evidence, not a
confirmed seasonal pattern; (3) Canada goose, Turkey/Black vulture,
gulls, Double-crested cormorant, and Barn swallow have **no** FBBO
presence data at all, for the structural mist-net reason explained
above — their actual presence near MD1 is plausible (all are common
Chesapeake-region species) but not evidenced by any source used this
session, and should be marked TODO for eBird verification once that
service is available.
