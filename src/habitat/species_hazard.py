"""
species_hazard.py
------------------
Phase 5 (Task 5): "Birds in this zone" - joins the Top-10 ranked zones
(src/habitat/zones.py output) against the cited species table (Task 3,
data/species_md1.csv) and the FBBO monthly presence table (Task 4,
data/species_presence_md1.csv) to produce, for every (zone, month)
pair, a list of species that are both habitat-matched to that zone's
class AND plausibly present that month, each with a transparent
hazard score.

SCORING RULE (documented here, in docs/FINDINGS_REPORT.md, and in a
short note in the UI - this is a transparent, documented convention,
NOT a calibrated probability or a hidden model):

    likely_species(zone, month) = { species : habitat_match(species, zone's habitat_class) == 1
                                              AND presence_weight(species, month) > 0 }

    habitat_match(species, zone_class) = 1 if zone_class is in that
        species' `habitats_schema_classes` column (data/species_md1.csv,
        Task 3), else 0. Binary, not fuzzy.

    presence_weight(species, month) is derived from
        data/species_presence_md1.csv's presence_status for that
        species/month (Task 4), mapped as:
          - "detected"               -> 1.0  (real FBBO capture evidence)
          - "not_detected_monitored" -> 0.1  (station was monitoring,
                                              genuinely saw none - weak
                                              evidence of absence, not
                                              proof)
          - "not_sampled_by_method"  -> 0.5  (mist nets structurally
                                              cannot catch this species
                                              in any month - genuinely
                                              UNKNOWN, not "absent" -
                                              see Task 4's README. 0.5
                                              is a neutral "could well
                                              be present" default, not
                                              a measurement.)
          - "not_monitored"          -> 0.5  (station wasn't operating
                                              that month at all - same
                                              "unknown, not absent"
                                              logic.)
        A species/month with no presence row at all (e.g. Common
        Grackle, which Task 4 added but Task 3 did not) is EXCLUDED
        entirely, not defaulted - it has no habitat/mass/damage data
        to join against, logged below.

    severity(species) = damage_proxy_pct_relative(species) [Task 3's
        FAA body-mass/damage proxy, NOT this project's own Bayesian
        model - see docs/SPECIES_TABLE.md] x flocking_factor, where
        flocking_factor = 1.0 for the two species Task 3's table
        explicitly marks "NOT a flocking species" (Osprey, American
        Kestrel), else 1.5 (a simple, documented multiplier - not
        derived from any cited source, logged as such).

    hazard(species, zone, month) = presence_weight x severity
        (habitat_match already gates whether this pair is computed at
        all - a non-match is never scored, not scored-as-zero-and-kept).

This produces a RANKING within each zone/month, and across the whole
top-10 set for "top hazards" - never a claimed absolute probability.
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = REPO_ROOT / "data"
WEB_DIR = REPO_ROOT / "docs" / "data" / "habitat"
IMG_DIR = REPO_ROOT / "docs" / "img"

NOT_FLOCKING = {"Osprey", "American kestrel"}

PRESENCE_WEIGHT = {
    "detected": 1.0,
    "not_detected_monitored": 0.1,
    "not_sampled_by_method": 0.5,
    "not_monitored": 0.5,
}


def _normalize_species_key(name: str) -> str:
    """Strip parentheticals/group annotations so Task 3's and Task 4's
    independently-chosen species strings join correctly, e.g.
    'Red-winged blackbird (ADDED from FBBO data -- see ...)' ->
    'red-winged blackbird', 'Gulls (group: Ring-billed Gull & Herring
    Gull)' -> 'gulls'."""
    base = re.split(r"\s*\(", name, maxsplit=1)[0].strip().lower()
    return base


def load_species_table() -> dict:
    path = DATA_DIR / "species_md1.csv"
    species = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            key = _normalize_species_key(row["species_common_name"])
            habitats = [h.strip() for h in re.split(r"[|,]", row["habitats_schema_classes"]) if h.strip()]
            # Two rows (Gulls, Red-winged blackbird) report a composite
            # value (per-subspecies or mean/max) rather than one number,
            # e.g. "6.40 (Ring-billed) / 12.96 (Herring)". Rather than
            # drop them, take the MAX of every number found - the
            # conservative, safety-first choice for a hazard ranking -
            # and say so explicitly in this row's own note.
            raw = row["damage_proxy_pct_relative"]
            numbers = [float(n) for n in re.findall(r"\d+\.?\d*", raw)]
            if not numbers:
                severity_base = None
                severity_source_note = "no numeric value found - excluded"
            elif len(numbers) == 1:
                severity_base = numbers[0]
                severity_source_note = "single reported value"
            else:
                severity_base = max(numbers)
                severity_source_note = f"composite value '{raw}' - used max ({severity_base}) as the conservative choice"
            flocking_factor = 1.0 if row["species_common_name"].split(" (")[0].strip() in NOT_FLOCKING else 1.5
            species[key] = {
                "display_name": row["species_common_name"].split(" (")[0].strip(),
                "habitats": habitats,
                "severity_base": severity_base,
                "severity_source_note": severity_source_note,
                "flocking_factor": flocking_factor,
                "severity": (severity_base * flocking_factor) if severity_base is not None else None,
            }
    return species


def load_presence_table() -> dict:
    path = DATA_DIR / "species_presence_md1.csv"
    presence = defaultdict(dict)
    unmapped_statuses = set()
    with path.open() as f:
        for row in csv.DictReader(f):
            key = _normalize_species_key(row["species"])
            month = int(row["month"])
            status = row["presence_status"]
            if status not in PRESENCE_WEIGHT:
                unmapped_statuses.add(status)
                continue
            presence[key][month] = {"status": status, "weight": PRESENCE_WEIGHT[status]}
    if unmapped_statuses:
        print(f"  WARNING: unmapped presence_status values seen and skipped: {unmapped_statuses}")
    return presence


def load_top10_zones() -> list[dict]:
    path = WEB_DIR / "official_top10.geojson"
    gj = json.loads(path.read_text())
    zones = []
    for feat in gj["features"]:
        p = feat["properties"]
        zones.append({"rank": p["rank"], "habitat_class": p["habitat_class"], "area_m2": p.get("area_m2")})
    return zones


def build_hazard_table():
    species_table = load_species_table()
    presence_table = load_presence_table()
    zones = load_top10_zones()

    species_keys = set(species_table) & set(presence_table)
    skipped_no_species_data = sorted(set(presence_table) - set(species_table))
    skipped_no_presence_data = sorted(set(species_table) - set(presence_table))
    print(f"  species with both habitat+presence data: {len(species_keys)}")
    if skipped_no_species_data:
        print(f"  skipped (presence data but no habitat/mass/damage row - Task 3 didn't cover them): {skipped_no_species_data}")
    if skipped_no_presence_data:
        print(f"  skipped (habitat/mass data but no presence row): {skipped_no_presence_data}")

    zones_out = {}
    all_combos = []  # for top-hazards + heatmap
    for zone in zones:
        rank = zone["rank"]
        zone_cls = zone["habitat_class"]
        months_out = {}
        for month in range(1, 13):
            likely = []
            for key in species_keys:
                sp = species_table[key]
                if zone_cls not in sp["habitats"]:
                    continue
                pres = presence_table[key].get(month)
                if pres is None or sp["severity"] is None:
                    continue
                hazard = pres["weight"] * sp["severity"]
                item = {
                    "species": sp["display_name"],
                    "presence_status": pres["status"],
                    "presence_weight": pres["weight"],
                    "severity": round(sp["severity"], 3),
                    "hazard": round(hazard, 4),
                }
                likely.append(item)
                all_combos.append({**item, "zone_rank": rank, "habitat_class": zone_cls, "month": month})
            likely.sort(key=lambda x: x["hazard"], reverse=True)
            months_out[month] = likely
        zones_out[rank] = {"habitat_class": zone_cls, "area_m2": zone["area_m2"], "months": months_out}

    all_combos.sort(key=lambda x: x["hazard"], reverse=True)
    top_hazards = all_combos[:5]

    result = {
        "scoring_note": (
            "Likely species = binary habitat match (species' known habitats, Task 3, "
            "vs. this zone's habitat class) AND a month where FBBO presence data exists "
            "for that species. Hazard = presence_weight (1.0 actually detected that "
            "month, 0.5 unknown/unsampled, 0.1 monitored-and-not-detected) x severity "
            "(Task 3's FAA body-mass/damage proxy x a 1.5 flocking multiplier, 1.0 for "
            "non-flocking species). This is a transparent ranking convention for "
            "tonight's demo, NOT a calibrated probability and NOT this project's "
            "Bayesian model (data/birdstrikegeo.db is unavailable this session). "
            "See src/habitat/species_hazard.py module docstring for the exact rule."
        ),
        "species_with_data": sorted(species_keys),
        "species_skipped_no_habitat_data": skipped_no_species_data,
        "species_skipped_no_presence_data": skipped_no_presence_data,
        "zones": zones_out,
        "top_hazards": top_hazards,
    }
    out_path = WEB_DIR / "species_hazard.json"
    out_path.write_text(json.dumps(result, indent=2))
    print(f"wrote {out_path}")
    return result, all_combos, species_table


def make_heatmap(all_combos, species_table):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    species_order = sorted({c["species"] for c in all_combos})
    if not species_order:
        print("  no species/month/zone combos with data - skipping heatmap (not fabricating one)")
        return
    grid = np.zeros((len(species_order), 12))
    for c in all_combos:
        i = species_order.index(c["species"])
        j = c["month"] - 1
        grid[i, j] = max(grid[i, j], c["hazard"])  # best-case zone pairing that month

    fig, ax = plt.subplots(figsize=(10, max(4, 0.4 * len(species_order) + 1)))
    im = ax.imshow(grid, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(12))
    ax.set_xticklabels(["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"])
    ax.set_yticks(range(len(species_order)))
    ax.set_yticklabels(species_order)
    ax.set_title("MD1 species x month hazard (best-case top-10 zone pairing)\nTransparent ranking convention, not a calibrated risk score - see docs/FINDINGS_REPORT.md")
    fig.colorbar(im, ax=ax, label="hazard (presence_weight x severity)")
    plt.tight_layout()
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    out = IMG_DIR / "md1_species_month_risk.png"
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"wrote {out}")


def main():
    result, all_combos, species_table = build_hazard_table()
    make_heatmap(all_combos, species_table)


if __name__ == "__main__":
    main()
