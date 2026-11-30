# Airport master data (tower status, runways, based aircraft)

BirdStrikeNet's GAC page only shows tower status, runway count, and
based-aircraft figures when a matching row actually exists in one of
these files. No file, or no matching row -> the page says exactly
what's missing, never a guessed or interpolated value. See
`birdstrikegeo/dashboard/airport_master.py`.

Neither file is here yet (both are header-only templates) - this
project has no real NASR/5010 airport master data as of this writing.

## 1. `nasr_airport_master.csv` — tower status + based aircraft

**Columns:** see the header row in the template below. The exact
literal column header in a real FAA export is **not guaranteed** to
match the names in this template - `airport_master.py` resolves columns
by alias (case-insensitive) against a list of known spellings, and
raises a clear error (listing the real file's actual columns) if it
can't find one, rather than silently reading the wrong column. If your
real export uses a header not already in the alias list, add it there
instead of renaming your export.

Field semantics, verified against the FAA's own **Airport Master
Records Data Dictionary**
(https://adip.faa.gov/agis/public/data/onlineHelp/pdf/amr/AirportMasterRecordsDataDictionary.pdf)
as of this writing:

- Location identifier ("LOC ID" in the dictionary) - the same FAA LID
  used elsewhere in this project (`configs/airport_sets/*.yaml`'s
  `faa_lid`, the FAA Wildlife Strike Database's `AIRPORT_ID`).
- Facility Name (field 2).
- Control Tower (field 85) - Y/N, existence of an Airport Traffic
  Control Tower. This is the field GAC's whole pitch is about: a
  non-towered field is exactly their target customer.
- Based aircraft (fields 90-96): Single Engine (SE), Multi Engine (ME),
  Jet (J), Helicopters (H), Gliders, Military, Ultra-Light - each its
  own count, "for airports not in the National Based Aircraft
  Inventory Program only" per the dictionary, which covers essentially
  every small non-towered field this project targets. There is no
  single combined "based aircraft" field on the record; the loader
  sums whichever categories are present into a `total`.

**Where to get it:** the FAA's Airport Data and Information Portal
(ADIP) — https://adip.faa.gov — Facility Search, then the airport's
Airport Master Record (5010); or the FAA's 56-day NASR Subscription
(https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/),
APT CSV group, which bundles every airport's base record. **As of this
writing, faa.gov blocks simple automated fetches of the NASR
subscription pages themselves** (confirmed: a plain HTTPS GET returned
403) - download it through a real browser, not a script, and verify the
downloaded file's actual column headers before relying on this
project's alias list matching them.

## 2. `nasr_runway_extract.csv` — runway count

**Columns:** a location-identifier column (same aliases as above) plus
one row per physical runway at that airport - `airport_master.py`
derives `runway_count` by counting rows per airport, since **the
airport master record itself has no single "number of runways"
field** (verified against the same data dictionary above - runways are
their own sub-records). Comes from the same NASR APT CSV group's
runway-level file, or ADIP's Airport Master Record runway section.

## Adding data

1. Download the real values for the airport(s) you need from the
   sources above, through a browser (not a script - see the 403 note).
2. Replace the matching CSV, keeping a column `airport_master.py` can
   resolve by alias (see its `LOC_ID_ALIASES` etc.) - if your export's
   header doesn't match any alias, add it there.
3. Re-run the app - `dashboard.airport_master` picks up new rows
   automatically, no other code change needed.
