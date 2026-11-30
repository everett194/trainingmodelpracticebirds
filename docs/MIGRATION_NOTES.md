# Bird Migration & Activity Notes — Massey Aerodrome (MD1)

Research notes for a single GA airport (Massey Aerodrome, MD1, Massey,
Kent County, Maryland — Eastern Shore, Atlantic Flyway). Compiled from
public web sources via search in November 2026 (no API keys used — no
`EBIRD_ST_ACCESS_KEY` is configured in `.env`, so eBird data here is
limited to public hotspot/region pages, not the Status & Trends API;
see `TODO` items below). **Every external claim below is cited. Where a
source was ambiguous, contradicted another source, or couldn't be
pinned to a specific month/number, that is marked explicitly — nothing
here is invented to fill a gap.**

This is desk research, not a validated risk model. Treat it as
background for Task B (bird-hazard/activity index) context, not as an
input to any trained model in this repo.

---

## 1. What this project's own FAA strike data actually shows

Checked directly against `data/birdstrikegeo.db` (`faa_strikes_ga`
table) in this session:

- **Zero reported strikes at MD1 itself.** Expected for a small,
  privately-owned turf GA field — see `DATA_CARD.md`'s note that GA
  strike reporting is voluntary and this database reflects what was
  reported, not a census.
- **380 reported GA strikes statewide across Maryland + Delaware**
  (`STATE IN ('MD','DE')`), with real lat/lon coordinates on all 380 —
  but **zero of those 380 fall within 13 km of MD1's ARP**. This is why
  the map does not plot any FAA strike points: there are none to plot
  honestly at this location.
- Top reported species in that MD+DE population (count of strikes):
  Unknown bird – small (61), Gulls (55), Unknown bird (34),
  White-tailed deer (27), Canada goose (17), European starling (14),
  Unknown bird – large (14), American kestrel (12), Turkey vulture
  (12). This is airport-strike data for the two states generally, **not
  specific to MD1 or even to the Eastern Shore** — most MD/DE strikes
  are almost certainly concentrated at the region's busier towered
  fields (e.g. BWI), not small turf strips. Treat this as "what gets
  struck in this region's airspace generally," not "what MD1 will see."

## 2. Nocturnal migration monitoring — Cornell Lab BirdCast

- BirdCast's live migration maps are built from the NEXRAD weather
  radar network; the nearest radar to MD1 is **KDOX (Dover, DE)**, about
  35 km northeast. This project did not independently fetch KDOX data —
  BirdCast's own public dashboard (birdcast.info) is the place to check
  live/forecast migration intensity for this area; no scraping was done.
- Forecast/live maps represent **nocturnal migration**, centered on the
  hours after local sunset: birds generally take off 30–45 minutes
  after sunset, with migration intensity peaking roughly **2–3 hours
  after sunset**, and often continuing all night in good conditions
  ([All About Birds](https://www.allaboutbirds.org/news/?p=34689),
  [BirdCast Forecast and Analysis](https://birdcast.info/?p=12379)).
  This matches this repo's existing dawn/dusk cyclical time features
  (see `MODELING_APPROACH.md`) — nocturnal migration itself happens
  well after dusk, not exactly at it.
- BirdCast's documented fall migration data season runs **August 1 –
  November 15** in at least one cited year
  ([farmersalmanac.com](https://farmersalmanac.com/millions-of-birds-are-flying-overhead-at-night-right-now-heres-how-to-witness-the-great-fall-migration)),
  but spring migration (roughly March–June) is tracked too — **this
  project did not confirm an exact year-round BirdCast coverage window
  and that date range should be verified directly on birdcast.info
  before being treated as authoritative.** TODO.
- **TODO (uncertain):** no source found gives a MD1- or Kent-County-
  specific nocturnal migration intensity figure. BirdCast's maps are
  regional/county-resolution at best from public search; getting an
  MD1-specific number would require either the BirdCast API or reading
  the live dashboard directly, not just search snippets.

## 3. eBird — Millington WMA and nearby hotspots

- Millington WMA has **9 separate eBird hotspots**, is **3,943 acres**
  (the largest contiguous forested tract in Kent County), and **over
  175 species** have been reported there on eBird
  ([Birders' Guide to MD/DC](https://birdersguidemddc.org/?p=15650)).
  It's recognized as the **Millington Important Bird Area** by the
  National Audubon Society (same source).
- Habitat mix: hardwood forest with some pine stands, multiple wetland
  types, fallow managed fields, meadow plantings, and open agricultural
  fields (Maryland DNR,
  [dnr.maryland.gov/wildlife/.../millington.aspx](https://dnr.maryland.gov/wildlife/pages/publiclands/eastern/millington.aspx)).
  This matches what the real WMA polygon fetched in step 3 shows
  directly bordering MD1's runway.
- The main hotspot found by name is **"Millington WMA — Headquarters"**
  (eBird location ID `L1082337`); the other 8 hotspots' names weren't
  retrieved from search snippets alone. **TODO:** get the full list of
  9 hotspot IDs/names and, ideally, their species lists, by reading the
  eBird hotspot pages directly (a browser/manual task, or the eBird API
  once `EBIRD_ST_ACCESS_KEY` is configured — see `.env.example` and
  `BIRD_DATA_SOURCE_COMPARISON.md` for why this project hasn't yet
  confirmed eBird's redistribution terms).
- Access note (operationally relevant, not a bird fact): birders must
  sign in at the WMA office before using trails, and the area is
  described as busy during hunting season.

## 4. Maryland DNR — Millington WMA wildlife & waterfowl

- DNR's own species list for the WMA includes white-tailed deer,
  turkeys, gray squirrels, rabbits, quail, **woodcock**, **waterfowl**,
  furbearers and songbirds; public hunting is permitted in-season with
  restrictions the source excerpt didn't detail
  ([Maryland DNR](https://dnr.maryland.gov/wildlife/pages/publiclands/eastern/millington.aspx)).
  This project did **not** find a waterfowl count specific to Millington
  WMA itself (as opposed to the Eastern Shore/Chesapeake region
  generally) — TODO, would need the DNR Wildlife and Heritage Service
  directly (410-260-8540, per the DNR waterfowl guide) or a site visit.

## 5. Canada goose / snow goose timing — Atlantic Flyway, Eastern Shore

- **Canada geese:** reach the Eastern Shore in **late September**, stay
  through **February–March**, with numbers **typically peaking in
  November**
  ([University of Maryland Extension, FS612](https://extension.umd.edu/sites/extension.umd.edu/files/2021-03/FS612_CanadaGoose.pdf)).
  Maryland's official **midwinter waterfowl survey** (a January count
  that feeds Atlantic Flyway trend data) counted **509,400 Canada geese
  in 2026**, up from **414,200 in 2025**
  ([Maryland DNR news release, 2026-02-03](https://news.maryland.gov/dnr/2026/02/03/midwinter-waterfowl-survey-shows-second-consecutive-population-increase/)).
  That survey is a single January snapshot, not itself proof of a
  November peak — the November-peak claim rests on the UMD Extension
  source above, not on the survey.
- **Snow geese:** this project found **no sourced peak month specific
  to Maryland's Eastern Shore**. Greater snow geese winter mainly within
  the Atlantic Flyway, but the specific month-by-month pattern at/near
  Kent County was not confirmed — **TODO, marked uncertain, do not
  assert a snow-goose peak month without better sourcing.**
  Blackwater National Wildlife Refuge (a major nearby wintering area,
  though well south of MD1 — not at Kent County) notes that duck/goose
  abundance rises gradually as cold weather pushes birds south from
  further north
  ([USFWS Blackwater](https://www.fws.gov/refuge/blackwater/species)).
- **Hunting season dates** (context, not a bird-biology claim): per
  Maryland's Waterfowl Pocket Guide, the proposed/listed 2026–2027
  Atlantic Population Canada goose season is **Nov 24–27** and **Dec
  15–Jan 30** with specific bag limits that two DNR sources gave
  inconsistently (1 vs. 2 per day) — **do not treat either bag-limit
  figure as confirmed**; check the current official guide before citing
  a specific number.

## 6. Highest-risk species by body mass / flocking (general FAA literature)

- Dolbeer et al. (2000) established the standard method for ranking bird
  species by relative hazard to aircraft using FAA strike records; a
  2009-era follow-up analysis specifically used **body mass, body
  density, and flocking/group size** as predictors of strike severity
  ([UNL Bird Strike Committee Proceedings](https://digitalcommons.unl.edu/birdstrike2011/11)).
- A 2016 study using FAA civil strike records found **cormorants,
  ducks, geese, and — to a lesser extent — gulls and raptors (including
  vultures)** were the groups most likely to cause damage or
  substantial damage, with **body mass an important predictor**
  ([PMC6211720](https://pmc.ncbi.nlm.nih.gov/articles/PMC6211720)).
  The search excerpt available did not confirm its specific finding on
  flock/group size, so that part is **not** asserted here beyond the
  2009 methodology reference above.
- A separate USAF-specific ranking (not the FAA's civil database, so
  not directly transferable to MD1) placed **vultures first and geese
  second** by hazard index among military strike records
  ([USGS](https://www.usgs.gov/publications/ranking-risk-wildlife-species-hazardous-military-aircraft)).
  Given turkey vultures already show up as a real struck species in
  this project's own MD/DE data (§1) and are commonly resident/soaring
  near open farmland like the land around MD1, they're worth flagging
  as a candidate high-mass, high-frequency local risk even without an
  MD1-specific count.
- **Practical read for MD1** (synthesis, not a new finding): the
  species groups with the strongest literature support for
  "high body mass + real presence near this airport" are **Canada
  geese** (confirmed locally present per §4/§5, large body mass, strong
  flocking) and **turkey vultures** (confirmed struck in this project's
  own MD/DE data, large body mass, soars over open farmland like the
  land bordering MD1's runway). Gulls appear most frequently in the raw
  MD/DE strike counts (§1) but that count isn't MD1- or Eastern-Shore-
  specific, and gulls are lower body mass than geese/vultures — flagged
  here as a real but less certain local risk.

## 7. Month-by-month risk calendar for MD1 (synthesis)

**This calendar synthesizes everything cited above. Every row says
explicitly which part is sourced and which part is inference/TODO —
do not strip that qualification out if this table is reused elsewhere.**

| Month | Species / activity | Basis | Confidence |
|---|---|---|---|
| Jan | Canada geese present (winter range); DNR midwinter survey conducted this month | §5 (UMD Extension range; DNR survey timing) | Sourced |
| Feb–Mar | Canada geese depart by ~March; spring migration likely beginning | §5 (UMD Extension departure window) | Sourced (departure window); spring-migration-onset timing itself not separately confirmed — TODO |
| Apr–May | Spring landbird migration likely active regionally (eBird's 175+ species list implies strong spring/fall passage use of Millington WMA) | §3 (species richness) | Inference — no month-specific spring count found, TODO |
| Jun–Jul | Lowest expected migratory activity (breeding season for resident/short-distance species) | General ornithological convention, not separately cited here | Inference, low confidence — TODO verify |
| Aug–Nov 15 | Core BirdCast nocturnal fall migration season (at least for the one year checked) | §2 | Sourced for that year; year-to-year consistency not confirmed |
| Sep (late) | Canada geese begin arriving on Eastern Shore | §5 (UMD Extension) | Sourced |
| Nov | Canada goose numbers typically peak; Canada goose hunting season opens (dates vary by year) | §5 | Sourced |
| Dec–Jan | Canada geese remain at high numbers; goose hunting season continues | §5 | Sourced |
| All year, nightly | Nocturnal migration (when active) concentrated ~2–3 hours after local sunset | §2 | Sourced |

**Time-of-day pattern that applies regardless of month:** nocturnal
migrants move mostly after dusk (peak ~2–3h post-sunset); diurnal
raptors/vultures and resident waterfowl/geese are a daytime risk,
especially around dawn/dusk movement between roosting and feeding
sites — this project did not find an MD1-specific dawn/dusk movement
study, so that last clause is general ornithological inference, not a
cited MD1 fact. **TODO.**

## 8. Open TODOs from this research pass

1. Get BirdCast's actual current-year migration-season date range
   directly from birdcast.info (not just one cited year from search).
2. Identify and read all 9 Millington WMA eBird hotspots (only 1 of 9
   was named in available search results).
3. Get an eBird Status & Trends key (`EBIRD_ST_ACCESS_KEY` in `.env`) and
   confirm its redistribution terms (see `BIRD_DATA_SOURCE_COMPARISON.md`)
   before using it for anything beyond this project's own research.
4. Find a sourced snow-goose peak month for Kent County / the upper
   Eastern Shore specifically (Blackwater refuge data is for a
   different, more southerly part of the Chesapeake).
5. Resolve the conflicting Canada-goose bag-limit figures (1 vs. 2
   per day) against the current official DNR guide before citing either.
6. Find an MD1- or Millington-specific (not just Eastern-Shore-general)
   dawn/dusk bird movement pattern, if one exists in any published source.
