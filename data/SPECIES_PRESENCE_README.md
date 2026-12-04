# Species presence near MD1 (`species_presence_md1.csv`)

This table covers 12 species/groups x 12 months (144 rows), built entirely
from the FBBO (Foreman's Branch Bird Observatory, Trektellen site 3460)
mist-net banding dataset already committed under `data/reference/`:
`trektellen_fbbo_yeartotals_all_presets.xlsx` (species x month capture
totals), its `_index.csv` companion (month-level operating summary), and
`trektellen_fbbo_annual_banding_totals_2016-2025.pdf` (year-by-year totals,
used here to cross-check a couple of unusual rows). **eBird enrichment was
skipped this run only because `EBIRD_API_KEY`/`EBIRD_ST_ACCESS_KEY` was not
set in this session and `src/birdstrikegeo/geo/ebird_adapter.py` is a
documented placeholder with no working download path or confirmed
redistribution Terms of Use — not because eBird data wasn't wanted.** Adding
it is a clear next step once a key is available and the ToU question is
resolved; until then, every row below is sourced to FBBO alone.

## What `presence_status` means

FBBO is a **mist-net banding station**, a method that structurally cannot
catch large, soaring, waterbound, or ground-dwelling birds (geese, vultures,
gulls, cormorants, large raptors). This table follows the exact three-state
convention already implemented in
`src/birdstrikegeo/dashboard/activity.py`/`taxonomy.py`, split one step
further for readability:

- **`detected`** — FBBO logged a real capture of this species in this month
  (count > 0). Equivalent to activity.py's `"monitored"` with a nonzero
  count.
- **`not_detected_monitored`** — the station WAS actively banding that month
  and is capable of catching this species, but logged zero captures. A
  genuine monitored zero, not missing data. Equivalent to activity.py's
  `"monitored"` with a zero count.
- **`not_sampled_by_method`** — this species/group cannot be caught by mist
  nets at all (its taxonomy group has `banding_detectable=False`), so no
  count is reported regardless of the month. **A blank/`not_sampled_by_method`
  cell here must never be read as "this species is absent near MD1."** It
  only means this particular instrument cannot see it. This applies to
  Canada goose, turkey vulture, black vulture, gulls, double-crested
  cormorant, osprey, and American kestrel in this table.
- **`not_monitored`** — the station was not operating at all that month (see
  below), so there is no data of any kind, for any species, that month.

Two raptors (**osprey** and **American kestrel**) have a documented wrinkle:
the raw workbook shows one incidental capture each (both in 2023 — Osprey in
August, kestrel split across March/April), confirmed against the annual PDF.
Per this project's existing convention, raptors stay `not_sampled_by_method`
regardless — a single incidental net capture isn't treated as reliable
sampling effort — but the `notes` column flags this explicitly as
**TODO/unverified** rather than silently dropping it.

## Which months FBBO actually monitors

Per the index workbook, FBBO records **zero species in any year 2017–2026**
in **January, February, June, July, and December** — a structural seasonal
gap (no winter or summer breeding-season banding), not missing data. Active
banding months are **March, April, May, August, September, October,
November**, matching typical spring/fall migration-banding operation.
`not_monitored` months in this table cover those five closed months for
every species; don't mistake them for "species absent," they mean "no FBBO
data exists this month, period."

Counts in the `detected`/`not_detected_monitored` rows are each species'
**cumulative "Total 2017–2026" figure** from the workbook, which in practice
reflects real activity from 2022 onward only (2016/2017–2021 contributed
zero at this station per both source files) — so a count of, say, 106 for
Barn swallow in May is a multi-year (2022–2026) aggregate, not a single
season's count.

## Known data caveats (see per-row `notes` for details)

- **European starling** is recorded as plain `"Starling"` in the FBBO
  workbook; mapped 1:1. Its counts are very low (1–3 per active month) —
  mist nets are known to undercount flock-forming, net-avoidant species like
  starlings, so low counts here reflect **sampling limitation**, not true
  local scarcity.
- **Barn swallow** has no exact match in the FBBO workbook. It's mapped to
  an undifferentiated `"Swallow"` row (distinct from FBBO's separately
  tracked `"Tree Swallow"` and `"Northern Rough-winged Swallow"`), on the
  assumption this is the remaining common local swallow species — **this
  identification is not independently confirmed** and should be treated as
  approximate.
- **Red-winged blackbird** and **Common grackle** were added beyond the
  base species list because the FBBO data itself shows them as common,
  large flocking species at this station (red-winged blackbird alone
  totals ~2,950 captures across the dataset, concentrated in spring), and
  both are well-documented bird-strike-risk taxa — not guessed additions.
