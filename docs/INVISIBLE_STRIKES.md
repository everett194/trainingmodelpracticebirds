# The Invisible Strikes: Do Non-Towered GA Airports Have More Unreported Bird Strikes?

**STATUS: HYPOTHESIS + METHOD ONLY. This is NOT a results document. No strike-rate
estimate, confidence interval, or "unreported strikes/year" number in this file is a
computed result — none exists yet.**

## Why this is hypothesis-only tonight

The original task called for computing strikes-per-10,000-operations and
damage-share by towered vs. non-towered airport, from row-level FAA National
Wildlife Strike Database (NWSD) records, with bootstrap confidence intervals.
That requires two things that are **both confirmed unavailable tonight**:

1. The FAA's live NWSD bulk download (wildlife.faa.gov) was tested directly
   tonight and returns an HTML "issue with access" error page instead of data —
   a real, verified outage, not a shortcut.
2. This project's local ingested database (`data/birdstrikegeo.db`) is
   gitignored and was built from a 156MB raw export that lives only on a
   machine unreachable tonight.

Row-level, airport-by-airport strike-rate analysis is therefore **not
achievable right now**. What follows instead is (a) the real, directly-cited
evidence already sitting in the current FAA/USDA national strike report that
bears on this question, (b) a concrete, runnable method for a future session
to turn this into an actual estimate once the NWSD is reachable again, and (c)
an explicit, labeled hypothesis about direction and mechanism — not magnitude.

Nothing below should be read into a dashboard, a demo slide, or a number
anyone repeats as a finding. If the CEO demo needs a one-liner, the honest one
is: *"We have a well-documented, real reason to suspect non-towered GA fields
undercount strikes relative to towered/certificated airports — we have not yet
quantified it, and we're not going to make a number up."*

---

## 1. What the FAA's own current report already shows (real, cited)

Source for everything in this section: **Wildlife Strikes to Civil Aircraft in
the United States, 1990–2025** (Serial Report 32), FAA/USDA, the current
(through 2025) edition, downloaded directly from faa.gov
(`faa_wildlife_report_1990_2024.pdf` in this session's scratchpad; 154 pages).
Page numbers below are the report's own printed page numbers (footer), not PDF
page indices.

### 1.1 The headline sentence and the numbers behind it

Executive summary (p. vi):

> "Both Part 139-certificated airports and GA airports have recorded
> significant increases in reported strikes per 100,000 movements from
> 2000-2025. However, the number of damaging strikes per 100,000 movements
> below 1,500 feet AGL has remained stable at Part 139-certificated airports
> from 2000-2025 whereas there has been a significant increase in the
> damaging strike rate at GA airports and at Part-139 airports for flights on
> approach or climb at >1,500 feet AGL."

The underlying numbers, from the Results section (p. 6) and Tables 3–4 (pp.
40–41):

- Part 139-certificated airports (335 larger airports with usable movement
  data): reported strikes per 100,000 movements rose **3.3-fold, from 12.72
  (2000) to a record 47.23 (2025)**; the damaging-strike rate was **1.40
  (2000) → 1.76 (2025, a record high, vs. 1.46 in 2024)**. Both trends
  statistically significant.
- GA airports (115 larger non-Part-139-certificated airports with usable
  movement data): reported strikes per 100,000 movements rose **3.2-fold,
  from 0.79 (2000) to 2.54 (2025)**; the damaging-strike rate rose **from 0.26
  (2000) to 0.37 (2025)**. Both trends statistically significant.

These exact year-by-year figures (both "all strikes" and "strikes with
damage," 2000–2025, both airport classes) are transcribed into
`docs/img/invisible_strikes.png` (see §4) directly from Tables 3 and 4 — every
value was cross-checked against the extracted PDF text before it went into the
chart.

**What this section does NOT show:** the report's own Figure 3 (p. 96) further
splits the damaging-strike rate by altitude (<1,500 ft AGL vs. >1,500 ft AGL)
and that is the basis for the "stable vs. GA airports" contrast in the
executive-summary sentence above. The altitude-split numbers behind Figure 3
were not in a table we could extract cleanly tonight (Figure 3 is a rendered
chart, not a data table) — `docs/img/invisible_strikes.png` reproduces Figure
2 (overall rates), not Figure 3 (altitude-split rates). **A future session
should re-extract Figure 3's underlying data, if a table for it exists
elsewhere in the report or in the NWSD query tool, before citing the
altitude-split claim with specific numbers.**

### 1.2 Who actually reports a strike — the real mechanism

Table 6 (p. 43), "Methods of reporting and source of information," 2025:

| Who filed the report | % of 2025 reports | % of 1990–2025 reports |
|---|---|---|
| Airport Operations personnel | 57% | 55% |
| Pilot | 23% | 20% |
| Tower (ATC) | 10% | 11% |
| Air Transport Operations personnel | 4% | 11% |
| Other | 6% | 3% |

Footnotes to this table are the real mechanism behind the hypothesis:

> "Airport personnel observed the strike or reported a strike that had been
> communicated to them by pilot, tower, or airline." (footnote 2, defining
> "Airport Operations" / "Misc. reports")

> "Airport personnel found fresh wildlife remains within 250 feet of a runway
> centerline or elsewhere on or near airport that appeared to have been
> struck by aircraft, but no strike was observed or reported by pilot, tower,
> or airline (FAA Advisory Circular 150/5200-32B)." (footnote 3, defining
> "Carcass Found")

In other words: **90% of all strike reports (Airport Operations + Tower +
Air Transport Operations, 2025) come from someone who is professionally
present and paid to be watching the airfield** — airport operations staff,
air traffic controllers, or airline ramp/safety personnel. Only "Pilot" (23%)
and "Other" (6%) come from a party who happens to notice a strike without
that being part of a staffed, continuously-present role.

Reporting is also explicitly **asymmetric by obligation**:

- For Air Traffic Control personnel, reporting is **mandatory**: "Under FAA
  Order JO 7210.632, (effective 30 Jan 2012), ATO personnel are required to
  report all bird strikes of which they become aware" (p. 7).
- For everyone else — pilots, airport operations staff, maintenance personnel
  — Appendix B (p. 113) uses only "should report," not "must": *"Pilots,
  airport operations, aircraft maintenance personnel, and anyone else having
  knowledge of a strike **should report** the incident to the FAA Wildlife
  Strike Database..."* The report elsewhere calls the whole system a
  "voluntary strike reporting environment where the absolute number of bird
  strikes is not known" (Performance Metrics section, p. 23).

**The chain of logic:** a towered, Part 139-certificated airport has (a) a
staffed control tower with a *mandatory* strike-reporting duty, and (b)
paid, on-site airport operations personnel whose job includes watching the
movement area and filing "Carcass Found" reports even when no one saw the
strike happen. A non-towered GA airport typically has **neither** — no tower,
and often no full-time on-site operations staff at all (many non-towered GA
fields are unattended much of the day). Reporting for a strike at such a
field falls entirely on a GA pilot voluntarily filling out FAA Form 5200-7
after the fact — and only if the pilot notices and knows to do so.

### 1.3 Direct evidence that GA reporting is lower (not just the mechanism — the report says so explicitly)

Table 24 footnote 3 (p. 92), and the matching sentence in the Economic Losses
section (p. 14):

> "Strike reporting for commercial transport aircraft at Part 139 airports was
> an estimated 91% in 2009-2013; reporting of strikes with damage was
> estimated at 93% (Dolbeer 2015). Strike reporting for aircraft at GA
> airports is lower (Dolbeer et al. 2008)."

This is the FAA/USDA report's own authors stating, in their current (2025)
edition, that GA-airport reporting completeness is lower than the ~91–93%
estimated for Part 139 commercial traffic — citing Dolbeer, R. A., M. J.
Begier, and S. E. Wright. 2008. "Animal ambush: the challenge of managing
wildlife hazards at general aviation airports." Proceedings of the 53rd
Annual Corporate Aviation Safety Seminar. The current report does **not**
give an updated numeric GA reporting-rate estimate — it only says "lower." No
other number should be attributed to this sentence.

### 1.4 A related, real severity datapoint (not itself about underreporting, but relevant context)

From the Aircraft Destroyed section (p. 13): of 89 U.S. civil aircraft
destroyed or damaged beyond repair by wildlife strikes, 1990–2025, **51 (57%)
occurred at U.S. GA airports**, and the report attributes part of this to GA
airports "often located in rural areas with inadequate fencing to exclude
large mammals" (DeVault et al. 2008; Dolbeer et al. 2008). This is a
*consequence-severity* fact, not a reporting-completeness fact — it says GA
strikes that do get reported are disproportionately catastrophic, which is a
separate (if related) risk story. It is included here because it reinforces
why underreporting at GA fields matters operationally: if detection/reporting
at these fields is also weaker, the already-disproportionate severe-outcome
share may itself be a lower bound.

---

## 2. Outside literature (real, cited; nothing invented)

A general web search tonight for GAO/NTSB statements or peer-reviewed
estimates specific to "GA strike underreporting fraction" did **not** turn up
a GAO report on this exact topic, and did not turn up a peer-reviewed study
giving a precise GA-specific underreporting percentage distinct from what the
FAA report itself already states (§1.3 above). What it did turn up, and what
is and isn't solid:

- **Dolbeer (2015), "Trends in Reporting of Wildlife Strikes" / "Trends in
  strike reporting, 1990-2013"** (the same report cited in §1.3, as a special
  report to FAA's Office of Airport Safety and Standards, 45 pp.): trade-press
  coverage (aviationpros.com, AIN, General Aviation News, Aviation Today, all
  reporting on the same May 2015 release) is consistent in stating the
  **overall, blended estimate** that **47% of all U.S. wildlife strikes from
  2009–2013 were reported** to the NWSD, up from **42% for 2004–2008**. This
  is a system-wide blended figure (all aircraft types/airport classes
  combined), **not** broken out by Part 139 vs. GA in any source we could
  verify tonight — we could not retrieve the original Dolbeer (2015) PDF text
  itself (the archived copy returned empty), so the airport-type breakdown
  the full report may contain is unverified.
  - **An inference worth flagging explicitly as our own arithmetic, not a
    reported figure:** Dolbeer (2015)/the current FAA report both state Part
    139 commercial-transport reporting was ~91% for 2009–2013 (§1.3). If the
    *overall* blended reporting rate for the same years was only ~47%, and
    Part 139 commercial traffic accounts for the large majority of total
    reports and movements, simple weighted-average arithmetic means the
    non-Part-139/GA-weighted reporting rate must be substantially below 47%
    to pull the blend down that far from 91%. **This is a back-of-envelope
    deduction from two real cited numbers, not a number either source
    states — flagged here so nobody mistakes it for a citation.**
- **AvWeb, "Hit A Bird? FAA Needs To Know" (Nov. 9, 2011):** reports the FAA
  itself said "General aviation operators and airports need to do a better
  job of reporting wildlife strikes," citing a study that found of **more
  than 100,000 total strike reports, only about 6,000 originated from GA
  operations** — described in the article as indicating "a reporting gap."
  The FAA responded by distributing 12,000 posters to GA airports and
  redesigning its reporting website. This is a 2011 article/dated figure (the
  ~6,000-of-100,000 split reflects that era's report volume, not current
  2025 volume — current volume is ~24,000 reports/year per §1.1) — useful as
  historical corroboration that FAA itself has treated GA underreporting as
  real and action-worthy, not as a current-year number.
- **No GAO report found.** A direct search for a GAO report on FAA bird-strike
  reporting completeness did not surface one tonight. If one exists, it was
  not found in this search; this should not be cited as "no GAO report
  exists," only as "none found tonight."

---

## 3. The hypothesis itself (directional, not a computed estimate)

**HYPOTHESIS (directional, not a computed estimate):** Non-towered GA
airports have a materially higher *rate of unreported* bird strikes than
towered/Part 139-certificated airports, because:

1. Reporting at towered/certificated fields is structurally over-determined —
   it is backstopped by a mandatory-reporting duty for ATC personnel (FAA
   Order JO 7210.632) *and* by paid, on-site airport operations staff who
   both observe strikes directly and proactively search for carcass evidence
   even absent an observed strike (the "Carcass Found" report category, 25–29%
   of all reports, which has no non-towered-GA equivalent process described
   anywhere in this report).
2. Reporting at non-towered GA fields depends almost entirely on a single,
   voluntary step: a GA pilot noticing damage or an impact and choosing to
   file FAA Form 5200-7 afterward, often with no ground witness and often with
   no professional staff present to prompt or file it for them.
3. The FAA/USDA report's own authors state directly, in the current (2025)
   edition, that GA-airport reporting completeness is lower than the
   ~91–93% estimated for Part 139 commercial traffic (§1.3), and this has been
   a recognized problem since at least 2008–2011 (§1.4, §2) without an
   updated numeric GA estimate ever being published in the main report series
   since.

**Expected direction and why (explicitly not a point estimate):** we would
expect the true (not just reported) damaging-strike rate at non-towered GA
airports to be **higher, and the gap between reported and true rate wider,**
than at Part 139/towered airports — because the detection mechanism itself
(staffed observation + mandatory reporting + carcass search) is largely
absent at non-towered fields, not because birds strike GA aircraft more
often in some biological sense. We explicitly decline to put a multiplier
(e.g., "2x," "5x") on this tonight: we have one real data point bracketing
plausible system-wide underreporting (42–47% reported, 2004–2013, blended
across all airport types) and one qualitative statement ("lower," unquantified)
specific to GA — that is not enough to interpolate a GA-specific number
without inventing one.

---

## 4. The chart: what it does and does not show

`docs/img/invisible_strikes.png` — two panels, both built directly from real
Table 3 (Part 139, p. 40) and Table 4 (GA, p. 41) data, 2000–2025:

- Left: all reported strikes per 100,000 movements, Part 139 vs. GA.
- Right: damaging strikes per 100,000 movements, Part 139 vs. GA.

This chart shows **reported** strike rates rising for both airport classes —
it is a faithful reproduction of real, cited FAA numbers (§1.1). **It is not,
and should not be presented as, a measurement of the unreported-strike gap.**
The chart's own caption and footer note say this explicitly, including the
caveat that the report's "GA airports" category (115 non-Part-139-certificated
airports) is not a strict 1:1 match for "non-towered airports" — some GA
category fields do have towers, and some smaller Part 139 fields may not
match every non-towered field. A future session reproducing this with real
tower-status data (§5) should replace this proxy with an exact towered/
non-towered split.

Underlying transcribed data: the CSV and plotting script used are not part of
this repo (they lived in the session scratchpad); the numbers are fully
reproducible from Tables 3 and 4 of the cited report, which is the real
source of record.

---

## 5. Concrete method for a future session (runnable once NWSD is back up)

This is a recipe, not vague guidance. Each step names a real, specific data
source and what to do with it.

### Step 1 — Pull real row-level NWSD data
- Source: `https://wildlife.faa.gov` bulk CSV/Access-DB export (the one
  confirmed down tonight) — retry; FAA also sometimes mirrors recent-year
  extracts via `https://www.faa.gov/airports/airport_safety/wildlife/`.
- Required fields per strike row: airport LID/identifier, strike date,
  "effect on flight"/damage flag, and — critically for this analysis — the
  **"source of report"** field (the same categories as Table 6: Airport
  Operations, Pilot, Tower, Air Transport Operations, Other, Carcass Found).
  This field is the key instrument: a strike reported via "Carcass Found" or
  "Tower" implies an institutional detection mechanism was present; a strike
  reported only by "Pilot" with no tower/ops corroboration is the proxy for
  "would have gone undetected if the pilot hadn't self-reported."

### Step 2 — Get a real towered/non-towered flag per airport
- Source: FAA NASR (National Airspace System Resources) Subscription, the
  `APT` (airport facility data) file —
  `https://www.faa.gov/air_traffic/flight_info/aeronav/Aero_Data/NASR_Subscription/`
  — contains a tower-status field per airport (ATCT y/n, hours of operation).
- Cross-reference against the FAA's published ATCT/contract-tower facility
  list (`https://www.faa.gov/about/office_org/headquarters_offices/ato/
  service_units/air_traffic_services/atct` and the `fct_list` contract-tower
  page) to catch contract-tower fields that might not be obviously flagged.
- This is a **better** classifier for this specific hypothesis than Part 139
  certification status (which is about scheduled/unscheduled air-carrier
  service, not about whether a tower exists) — use towered/non-towered as the
  primary split, and keep Part 139/GA as a secondary cross-tab for
  comparability with the FAA report's own published tables.

### Step 3 — Get real per-airport operations counts (the denominator)
- Source: FAA Air Traffic Activity Data System (ATADS),
  `https://aspm.faa.gov/opsnet/sys/` (public, no login, released after the
  20th of the month for the prior month) — note: ATADS "Airport Operations"
  counts are themselves **reported by the tower**, so non-towered airports
  have **no ATADS operations count at all**. For non-towered fields, fall
  back to FAA Terminal Area Forecast (TAF) estimates
  (`https://taf.faa.gov/`), which do estimate operations at non-towered
  GA airports, with the caveat that TAF non-towered estimates are themselves
  modeled, not counted, and are a known source of additional uncertainty that
  should be carried into any confidence interval.

### Step 4 — Compute the actual comparison
For each airport in the merged NWSD × NASR × ATADS/TAF table:
1. `strikes_per_10k_ops = 10000 * strike_count / operations_count`, grouped by
   towered vs. non-towered (and, separately, Part 139 vs. GA for
   comparability with the published report).
2. `damage_share = damaging_strikes / total_strikes`, same grouping.
3. **The underreporting-specific metric**: for each group, compute
   `pct_reported_by_institutional_source = (Tower + Airport Operations +
   Air Transport Operations + Carcass Found) / Total reports`, using the
   NWSD "source of report" field from Step 1. A materially lower
   institutional-source share at non-towered airports, combined with a flat
   or declining per-ops strike rate for GA relative to Part 139 at
   comparable true exposure, would be the actual, defensible evidence for
   underreporting (as opposed to the trivially true fact that reported rates
   differ).
4. Bootstrap CIs: resample airports with replacement within each group (1,000+
   resamples), recompute the group-level rate ratio
   (`non_towered_rate / towered_rate`) each time, and report the 2.5/50/97.5
   percentiles. Use airport-level (not strike-level) resampling to avoid
   pseudo-replication within an airport-year.
5. Sensitivity check: rerun steps 1–4 restricted to strikes reported via
   "Carcass Found" or "Tower" only (the two source categories least
   dependent on pilot self-report) as a partial correction for the
   detection-mechanism confound — if the towered/non-towered gap shrinks a
   lot under this restriction, that's direct evidence the gap in the raw
   numbers is partly a reporting artifact, not a true strike-rate difference,
   which is exactly what this hypothesis predicts.

### Step 5 — Report honestly
State the CI, state the airport-classification caveat (Part 139 ≠ towered,
exactly), state the TAF-estimate caveat for non-towered denominators, and
distinguish explicitly between "reported strike rate differs" (which this
method can measure) and "true strike rate differs" (which it cannot fully
disentangle from the reporting-mechanism confound without the Step-4.5
sensitivity check).

---

## 6. What would make this solid

- [ ] NWSD bulk download back up and successfully pulled (verify row count
      and date range against the published report's totals — 343,556
      strikes, 1990–2025 — as a sanity check before trusting the extract).
- [ ] A verified towered/non-towered flag for every airport in the extract
      (NASR APT file, cross-checked against the ATCT/contract-tower list),
      not just the Part 139/GA proxy used in this document's chart.
- [ ] A real per-airport operations denominator for non-towered GA fields
      (TAF estimates, with their modeled-not-counted caveat carried forward).
- [ ] The Step-4 "source of report" breakdown computed per group, not just
      the headline strike rate — this is the actual evidence for
      *underreporting* specifically, as opposed to a true rate difference.
- [ ] Bootstrap CIs at the airport-resampling level, reported alongside the
      point estimate, not instead of it.
- [ ] The Step-4.5 sensitivity check (institutional-source-only subsample) run
      and reported, since it's the cleanest available test of "is this a
      detection artifact or a real difference."
- [ ] Ideally, a second independent source (e.g., an NTSB or peer-reviewed
      estimate of true GA strike incidence, if one can be found) to
      triangulate against the NWSD-derived number, since the NWSD is itself
      a voluntary-reporting system and cannot fully audit its own blind spot.
- [ ] If a GA-specific numeric reporting-rate estimate is ever found (the
      current FAA report only says "lower" — §1.3), cite it directly instead
      of relying on the blended 47%/42% system-wide figures as a proxy.

---

## Full citation list for this document

- Federal Aviation Administration / USDA. *Wildlife Strikes to Civil Aircraft
  in the United States, 1990–2025* (Serial Report 32), 2026. 154 pp.
  (downloaded from faa.gov; pp. vi, 5–8, 13–14, 23, 40–44, 92, 95–96, 113
  cited above).
- Dolbeer, R. A. 2015. *Trends in reporting of wildlife strikes with civil
  aircraft and in identification of species struck under a primarily
  voluntary reporting system, 1990-2013.* Special report to U.S. DOT/FAA,
  Office of the Associate Administrator of Airports, Airport Safety and
  Standards. 45 pp. (full text not independently retrieved tonight; cited via
  the current FAA report's footnotes and contemporaneous trade-press coverage
  — see inline notes in §1.3 and §2 on what is/isn't independently verified.)
- Dolbeer, R. A., M. J. Begier, and S. E. Wright. 2008. "Animal ambush: the
  challenge of managing wildlife hazards at general aviation airports."
  Proceedings of the 53rd Annual Corporate Aviation Safety Seminar, 30 April–1
  May 2008, Palm Harbor, Florida.
- DeVault, T. L., J. E. Kubel, D. J. Glista, and O. E. Rhodes, Jr. 2008.
  "Mammalian hazards at small airports in Indiana: impact of perimeter
  fencing." Human-Wildlife Conflicts 2(2):240-247.
- AvWeb. "Hit A Bird? FAA Needs To Know." Nov. 9, 2011.
  https://avweb.com/news/hit-a-bird-faa-needs-to-know/
- Trade-press coverage of Dolbeer (2015), consulted for the 47%/42%
  system-wide reporting-rate figures (consistent across multiple outlets):
  aviationpros.com ("Wildlife Strike Reporting Continues to Increase"),
  Aviation Today ("FAA Wildlife Strike Report Sees Increased Reporting," Aug.
  2015), AIN, General Aviation News (Aug. 2015 coverage).
