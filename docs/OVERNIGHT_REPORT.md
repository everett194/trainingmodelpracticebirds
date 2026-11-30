# Overnight Report — Massey Aerodrome (MD1) Pilot

Run overnight, unattended, starting 2026-11-29 night / 2026-11-30 (dates
per this machine's clock). Everything below is what actually happened
in this run — nothing here is a plan or an intention, it's a record.

## 0. Security — READ THIS FIRST

**Clean. Safe to push, and already pushed.**

- Grepped every currently-tracked file for Google/AWS/OpenAI/Slack/
  private-key patterns (`AIza...`, `AKIA...`, `sk-...`, PEM private
  keys): **no hits.**
- Brute-force grepped **every git blob** across **all 30 pre-existing
  commits** (312 total blobs) for the same patterns: **no hits.**
- Confirmed **no `.env` file was ever committed** — only `.env.example`,
  and every value in it is an empty placeholder (checked its literal
  contents, not just the filename).
- Conclusion: there is no key to rotate, and nothing in this repo's
  history is unsafe to have public.

**One thing you should know, not a security issue but a surprise-
avoidance note:** this branch (`birdstrikenet-mvp`) was already **8
commits ahead of `origin/birdstrikenet-mvp`** before tonight, from an
earlier session, unrelated to this task. Every `git push` tonight
pushed those along with tonight's new commits (it's one linear branch
— there was no way to push only the new ones without rewriting
history, which nobody asked for and I didn't do). Those earlier commits
were included in the full-history security scan above, so this isn't a
new risk — just flagging that more landed on `origin` tonight than just
the Massey work, in case that's not what you expected to see in the
diff.

## 1. What's in this repo (read before touching anything else)

This repo (`trainingmodelpracticebirds` on GitHub, Python package name
`birdstrikegeo`) is **not** a single-airport project at its core — it's
a two-task geospatial ML system:

- **Task A (damage model):** given a reported wildlife strike, predict
  whether it caused damage. Primary implementation: calibrated
  CatBoost on the confirmed-GA population (`/ga-damage`). Legacy:
  PyTorch NN on all aircraft types (`/damage`).
- **Task B (bird-hazard/activity index):** a relative bird-activity
  index for an airport/time-window, built from FAA species-severity
  risk joined to Trektellen (European bird-migration monitoring
  network) activity data.

It explicitly does **not** predict strike *probability* (no flight-
exposure denominator yet). Real data: FAA Wildlife Strike Database
(29,522 GA rows in `data/birdstrikegeo.db`), Trektellen (93,450 count
rows), NASR/5010 airport master data (currently header-only templates —
no real rows yet), FAA-wide species severity risk (484 species), and a
GBIF-sourced IUCN conservation-status table (another in-progress,
unrelated piece of work — see "What I deliberately left alone" below).
Flask app (`app.py`) serves a dashboard with several modes. 354
automated tests, all passing (see §6).

Tonight's task — a single-airport pilot demo at Massey Aerodrome (MD1)
for an aviation-founder audience — sits alongside this system, not in
place of it. See the restructured `README.md` for how the two are now
presented together.

## 2. What I did, by commit

All pushed to `origin/birdstrikenet-mvp`.

1. **`9813eb8`** — Brought in the map page and screenshot you'd already
   built and zipped up at `~/birdstrikegeo-massey.zip` (this wasn't in
   the repo yet — see "A premise mismatch I had to resolve" below).
   `docs/index.html` (Leaflet + Esri World Imagery, runway, 5km/13km
   rings) and `docs/img/massey-map-google.png`.
2. **`2db9676`** — Real geospatial layers. `src/fetch_esri_layers.py`
   fetches live public ArcGIS data (MD iMAP Protected Lands including
   the **real** Millington WMA boundary, USFWS wetlands, MD iMAP
   streams/lakes), clipped to 13km, logged to `data/SOURCES.md`.
   Simplified copies in `docs/data/`, wired into `index.html` as
   toggleable layers, replacing the old approximate WMA marker with the
   real polygon. Fixed a real pagination bug along the way (§4).
3. **`14c60a8`** — `docs/MIGRATION_NOTES.md`: cited bird-migration/
   activity research (BirdCast, eBird, MD DNR, USFWS, FAA strike
   literature) plus a seasonal info panel in `index.html` built
   directly from that research.
4. **`7644fbc`** — Rewrote `README.md`'s top section around the Massey
   pilot (Problem / What it does / Live map / Data sources / Results /
   Limitations / Next steps), added the final layered-map screenshot
   (`docs/img/massey-layers.png`), enabled GitHub Pages.

**Live map:** <https://everett194.github.io/trainingmodelpracticebirds/>
— confirmed loading (HTTP 200) and serving all five `docs/data/*.geojson`
layers and both PNGs, tested directly against the live URL, not just
locally.

## 3. A premise mismatch I had to resolve before starting

Your instructions said "docs/index.html ... (I added these files)" and
referenced `docs/img/massey-map-google.png` as already present. Neither
file existed anywhere in this repo when I started — there was no
`docs/` directory at all. Before assuming the instructions were simply
wrong (or for a different repo), I searched this machine and found
`/Users/everettsmith/birdstrikegeo-massey.zip`, dated the night before,
containing exactly `docs/index.html`, `docs/img/massey-map-google.png`,
and a `README_SNIPPET.md` matching your description precisely. That
confirmed this was the right repo and the right task — you'd built
those files separately and hadn't copied them into the repo yet. I
copied them in as commit 1 and built on them from there, per "extend,
don't replace."

## 4. A real bug I found and fixed

`fetch_esri_layers.py`'s first version paginated ArcGIS REST queries by
checking "did I get back fewer features than I asked for." The USFWS
Wetlands Inventory service silently caps `resultRecordCount` at **500**
regardless of what's requested (I asked for 1000), so that check looked
like "last page" after the very first page and would have **silently
dropped every wetland fragment past the first 500** with no error. I
caught this by checking the response's own `exceededTransferLimit`
flag, found 9000+ features actually exist within 13km (way more NWI
polygon fragments than expected — mostly tiny roadside-ditch/farmland
fragments), added proper pagination plus an explicit 6,000-feature
safety cap (logged as `truncated: true` in `data/SOURCES.md`, not
hidden), and separately filtered the *display* copy in `docs/data/` to
>1 acre fragments to keep the GitHub Pages payload reasonable (noted
plainly in `data/SOURCES.md` and the map's own layer name).

## 5. Verified vs. not found vs. gave up on

**Verified (real, checked live):**
- MD1 coordinates (ARP, both runway ends) — cross-checked against
  AirNav, AirportGuide, and Wikipedia; all three agree with each other
  and with what was already in `index.html`.
- Millington WMA's real boundary polygon — fetched live from MD iMAP's
  Protected Lands FeatureServer, and it visibly follows the actual
  tree-line/field-edge in the Esri imagery (see the screenshot).
- Every GeoJSON layer in `docs/data/` — fetched live with an `f=geojson`
  query, not invented; sources + fetch dates + feature counts in
  `data/SOURCES.md`.
- FAA AC 150/5200-33C's actual wildlife-attractant guidance: it's
  **conditional** (5 statute miles, only when a specific land use would
  draw wildlife into/across the approach/departure path), **not** a
  blanket radius — the original zip's `index.html` had labeled the 13km
  ring as "wildlife-attractant zone, TODO: confirm FAA figure," which
  would have overstated a real regulatory guidance as a blanket zone.
  I corrected the panel text rather than just removing the TODO.
- Zero FAA strike records within 13km of MD1, zero at MD1 itself (query
  run directly against `data/birdstrikegeo.db` — see
  `MIGRATION_NOTES.md` §1). This is why no strike points are plotted.

**Tried, genuinely unavailable (not a shortcut — logged in
`fetch_esri_layers.py`'s `KNOWN_UNAVAILABLE` list and in
`data/SOURCES.md`):**
- `geodata.md.gov`'s `MD_Wetlands` MapServer: HTTP 503 "Site
  Maintenance" at fetch time. (Worked around with the USFWS NWI service
  instead, which has equivalent coverage.)
- A DOT ArcGIS Airports FeatureServer (`geo.dot.gov`): returned HTTP 200
  but the payload itself was a server-side error ("The connection
  attempt failed."). No FAA ADDS ArcGIS airport/runway layer could be
  reached at all this session, despite several search attempts for the
  right endpoint — MD1's coordinates were instead verified via three
  independent non-ArcGIS sources (see above). **If you need a live FAA
  ArcGIS feed specifically (not just verified coordinates), that's
  still open — TODO.**
- NLCD land cover: it's a raster/image service, not a simple GeoJSON
  FeatureServer like the others, and wiring an ArcGIS ImageServer tile
  export into Leaflet properly was more work than the remaining time
  budget allowed for one pass. **Not fetched, not faked — just not
  attempted. TODO**, noted in `README.md`'s Next Steps too.
- eBird: no `EBIRD_ST_ACCESS_KEY` is configured (per your own existing
  `.env.example` note that its redistribution terms were never
  confirmed — see `BIRD_DATA_SOURCE_COMPARISON.md`), so only public
  eBird pages were used, not the API. Only 1 of Millington WMA's 9
  eBird hotspots was identified by name from search results. TODO.

**Did not fabricate (said so instead):**
- Snow goose peak month for this specific area — no source found,
  marked uncertain in `MIGRATION_NOTES.md` rather than guessed.
- Two DNR sources gave conflicting Canada-goose bag limits (1 vs. 2 per
  day) — both are quoted, neither is asserted as correct.
- The national "most-struck species in MD/DE" list (§1 of
  `MIGRATION_NOTES.md`) is explicitly labeled as *not* MD1-specific,
  since nothing in this project's real data supports a stronger claim.

## 6. Verification performed

- `scripts/screenshot_massey_map.py` (Playwright/Chromium, newly
  installed — added to `requirements-dev.txt`) was used to actually
  load `index.html` in a real headless browser twice: once right after
  the layer changes (zero console/page errors), and once for the final
  `docs/img/massey-layers.png` export. Both runs are real renders, not
  assumptions that the HTML/JS was correct.
- Confirmed live, after pushing: the GitHub Pages URL loads (HTTP 200),
  serves the correct `<title>`, and serves every `docs/data/*.geojson`
  file and both PNGs at their expected paths.
- Ran the full test suite: **354 passed, 6 skipped, 0 failed**
  (`PYTHONPATH=src .venv/bin/python3 -m pytest tests/ -q`). Note: this
  repo's local `.venv` has a pre-existing broken editable install (its
  `__editable__...pth` file isn't being processed by this Python
  installation, for reasons unrelated to tonight's changes — `pip show
  birdstrikegeo` reports it as correctly installed, but `import
  birdstrikegeo` fails without `PYTHONPATH=src` set manually). This is
  **not something tonight's changes caused** — it reproduces on a plain
  `import birdstrikegeo` with no code changes at all. Worth fixing
  separately, but out of scope for tonight. **TODO.**
- Reverted one incidental change before committing: running the test
  suite regenerated `data/sample/airports_sample.geojson`'s
  `generated_at` timestamp (expected — it's a reproducible fixture).
  That's not part of tonight's task, so it was git-checked-out back to
  original rather than committed.

## 7. What I deliberately left alone

Per your instructions, these were already-modified/untracked files
belonging to a different, already-in-progress task (GBIF/IUCN
conservation-status work) and were never staged, committed, or touched
by anything tonight:
- `DATABASE.md`, `DATA_CARD.md`, `scripts/build_consolidated_database.py`
  (modified, left modified)
- `scripts/build_conservation_status_dataset.py`,
  `src/birdstrikegeo/geo/gbif_iucn_adapter.py`,
  `tests/test_gbif_iucn_adapter.py` (untracked, left untracked)

Confirmed via `git status` before every commit tonight that these
remained untouched.

## 8. Full TODO list (consolidated)

1. Find a working live FAA ADDS/NASR ArcGIS endpoint for independent
   airport/runway verification (not blocking — coordinates are already
   cross-verified three other ways).
2. Add NLCD land cover as a map layer (needs ArcGIS ImageServer tile
   export wiring, not just a GeoJSON query).
3. Get the full list of Millington WMA's 9 eBird hotspots (only 1 was
   named in available search results) — and consider getting an eBird
   Status & Trends key once its redistribution terms are confirmed.
4. Find a sourced snow-goose peak month specific to Kent County/upper
   Eastern Shore.
5. Resolve the conflicting Canada-goose bag-limit figures against the
   current official DNR guide.
6. Retry `geodata.md.gov`'s `MD_Wetlands` MapServer (was in maintenance
   at fetch time — may be back up now) and the DOT Airports
   FeatureServer.
7. Fix the local `.venv`'s broken editable install (`pip install -e .`
   again, or regenerate the venv) — unrelated to tonight, but worth
   doing so `pytest` works without `PYTHONPATH=src`.
8. Consider whether `birdstrikenet-mvp` should be merged to `main` at
   some point — it's 12 commits ahead now and nobody asked me to merge
   it tonight, so I didn't.

## 9. What you should check first

1. Open <https://everett194.github.io/trainingmodelpracticebirds/> and
   toggle every layer — it's real, but you should see it with your own
   eyes before a founder does.
2. Read the "Pilot site: Massey Aerodrome (MD1)" section at the top of
   `README.md` — it's the part a founder will actually read first.
3. Note that GitHub Pages is serving from the `birdstrikenet-mvp`
   branch, not `main` (main doesn't have any of tonight's work, or the
   8 prior unpushed-until-tonight commits). If you merge to `main`
   later, either update the Pages source or keep it pointed at this
   branch deliberately.
4. The 8 pre-existing commits that got pushed alongside tonight's work
   (see §0) — make sure that's work you intended to be on `origin`.
