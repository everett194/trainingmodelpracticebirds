# BirdStrikeNet — Massey Aerodrome (MD1) satellite habitat pilot

**One page for a 9:30 AM conversation, not a sales sheet.** Every number
below is reproducible from this repo tonight — see citations inline.

## Top 5 bird hazards at MD1 (this session's transparent ranking)

![Top hazards panel, live from /habitat?airport=MD1](img/md1_top_hazards_panel.png)

| # | Species | Zone (rank, class) | Month | Why it ranks here |
|---|---|---|---|---|
| 1 | Canada goose | #1, Cropland | Jan | Heaviest species in this set (4,181 g mean) — body mass drives the FAA's own damage-likelihood relationship (R²=0.85) more than any other factor |
| 2 | Black vulture | #1, Cropland | Jan | Second-heaviest, highly social/communal roosting |
| 3 | Double-crested cormorant | #4, Wetland | Jan | Large colonial waterbird, open-water/wetland zone |
| 4 | Turkey vulture | #1, Cropland | Jan | Soars/forages in loose groups over open fields |
| 5 | Gulls | #1, Cropland | Jan | Damaging-strike group per FAA's own national report |

**The honest catch:** every one of these top 5 has `not_monitored` or
`not_sampled_by_method` presence evidence — the local FBBO banding
station uses mist nets, which structurally cannot catch large
soaring/flocking birds. **The species this tool ranks most hazardous
are exactly the ones its own ground-truth data source can say the
least about.** That's not a bug we're hiding — it's the single
clearest argument for the next step below.

Full scoring rule: `docs/FINDINGS_REPORT.md`. Full species table with
citations: `docs/SPECIES_TABLE.md`.

## The Invisible Strikes (hypothesis, not yet a number)

The FAA's own current report (1990–2025, just downloaded tonight)
already shows GA airports' *damaging*-strike rate has risen while
Part-139 airports' has stayed flat since 2000, and that GA strike
reporting is known to be less complete than commercial reporting — but
gives no updated GA-specific reporting-rate figure. We could not get a
solid towered-vs-non-towered number tonight because the FAA's live
strike-database download was independently confirmed down. Full
writeup, real citations, and a runnable method for next time:
`docs/INVISIBLE_STRIKES.md`.

## Proposed next step

**Put a camera + radio transcription at MD1 for one season, and
measure it against this prediction.** This tool currently predicts
*where* and *when* hazard should concentrate from satellite imagery +
cited ecology + (thin) banding data alone. The honest gap above is a
ground-truth problem, not a modeling problem — and it's exactly the
gap a remote digital tower's own sensors are positioned to close. One
season of real observations at MD1 would let us validate or correct
every ranking in this document against ground truth, for the first
time.

---
*Historical analysis and airport planning only — not a real-time or
operational safety system. See `docs/LIKELY_QUESTIONS.md` for the
hard questions and `docs/DEMO_SCRIPT.md` for the live walkthrough.*
