# "Birds in this zone" — scoring methodology (Task 5)

This note documents exactly how the `/habitat` page's **Likely birds**
and **Top hazards at MD1** panels compute what they show. It is a
**transparent ranking convention for tonight's demo**, not a
calibrated probability and not this project's own Bayesian strike
model (`src/birdstrikegeo/dashboard/shrinkage.py`, which needs
`data/birdstrikegeo.db` — unavailable this session, see
`docs/OVERNIGHT_REPORT.md`).

## Inputs

- **Top-10 ranked zones** — `src/habitat/zones.py` output
  (`docs/data/habitat/official_top10.geojson`), one `habitat_class`
  per zone.
- **Species habitat/severity table** — Task 3's
  `data/species_md1.csv`: each species' known habitats (this
  project's 8-class schema) and a body-mass/damage proxy derived from
  the FAA's 1990–2025 report (R² = 0.85 relationship, **not** this
  project's own model — see `docs/SPECIES_TABLE.md`).
- **Monthly presence** — Task 4's `data/species_presence_md1.csv`,
  FBBO-derived presence status per species/month.

11 of the 12 species across both tables join successfully (same
normalized name, stripping group/parenthetical annotations). **Common
Grackle** has FBBO presence data (Task 4) but no habitat/body-mass/
damage row (Task 3 didn't cover it) — it is excluded entirely from
hazard scoring rather than guessed at, and this gap is logged in the
pipeline's own console output.

## The formula

```
likely_species(zone, month) =
    { species : habitat_match(species, zone.habitat_class) == 1
                 AND a presence row exists for (species, month) }

habitat_match(species, zone_class) =
    1 if zone_class in species.habitats_schema_classes, else 0
    (binary — not fuzzy, not distance-weighted)

presence_weight(species, month), from Task 4's presence_status:
    "detected"                -> 1.0   (real FBBO capture that month)
    "not_detected_monitored"  -> 0.1   (station monitoring, genuinely
                                        saw none — weak evidence of
                                        absence, not proof)
    "not_sampled_by_method"   -> 0.5   (mist nets structurally cannot
                                        catch this species, ANY month —
                                        genuinely UNKNOWN, not absent)
    "not_monitored"           -> 0.5   (station wasn't operating that
                                        month — same "unknown" logic)

severity(species) = severity_base(species) x flocking_factor(species)
    severity_base = Task 3's FAA body-mass/damage proxy value. Two
        species (Gulls, Red-winged Blackbird) report a composite value
        in that column rather than one number (e.g. separate
        per-subspecies figures) — the MAX of the numbers found is
        used, as the conservative, safety-first choice, logged per
        species in species_hazard.json's internal notes.
    flocking_factor = 1.0 for the two species Task 3's table
        explicitly marks "NOT a flocking species" (Osprey, American
        Kestrel), else 1.5. This multiplier is a simple, documented
        modeling choice for tonight — it is NOT itself cited to any
        source (the underlying severity_base already is).

hazard(species, zone, month) = presence_weight x severity
    (only computed for pairs that already passed habitat_match — a
    non-match is never scored at all, not scored-as-zero-and-shown)
```

## What this is, and isn't

- It **is**: a transparent, fully-reproducible ranking rule anyone can
  recompute by hand from the two CSVs — useful for tonight's demo to
  show *which* species/zone/month combinations deserve a human look
  first.
- It **is not**: a calibrated probability, an output of this
  project's Bayesian strike model, or validated against any real MD1
  strike outcome (there are zero FAA strike records within the
  original 13km pull radius around MD1 — see `docs/MIGRATION_NOTES.md`
  from the first overnight session).
- The single highest-hazard combination tonight (Canada goose,
  cropland zones, nearly every month) is driven almost entirely by
  body mass, and its presence evidence is `not_sampled_by_method` /
  `not_monitored` in most months — i.e. the **highest-scoring species
  is also the one FBBO's mist-net method can say the least about**.
  This is exactly the kind of limitation this document exists to
  surface, not hide.

## Reproduction

```
PYTHONPATH=src python -m src.habitat.species_hazard
```

Reads `data/species_md1.csv` + `data/species_presence_md1.csv` +
`docs/data/habitat/official_top10.geojson`, writes
`docs/data/habitat/species_hazard.json` (consumed by the `/habitat`
page's "Likely birds" and "Top hazards at MD1" panels) and
`docs/img/md1_species_month_risk.png`.
