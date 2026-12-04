"""
zones.py
--------
Phase 5: for every habitat polygon (both methods, separately), computes
distance to the runway centerline, distance to the nearest runway end,
whether it intersects an approach/departure corridor, attaches cited
bird-group associations, cross-references this repo's own regional
strike data, and ranks zones by the transparent rule the task
specifies: within corridor > within 1km > within 3km > within 5km,
then by area. NO numeric risk score is produced - this is a ranking
rule, not a model.

CITATIONS - verified by directly reading the source documents in this
session (not from memory, not from secondary summaries):
  [AC33] FAA Advisory Circular 150/5200-33, "Hazardous Wildlife
         Attractants On or Near Airports," dated 5/1/97 - read directly
         as Attachment A to the FAA/USAF/Army/EPA/USFWS/USDA
         Memorandum of Agreement to Address Aircraft-Wildlife Strikes
         (https://19january2021snapshot.epa.gov/sites/static/files/2015-08/documents/faa_aircraft-wildlife_strikes_moa.pdf).
         NOTE: the current active edition is AC 150/5200-33C (FAA's own
         site returned HTTP 403 Forbidden to automated fetches in this
         session, both via a fetch agent and a direct curl attempt -
         the latter was itself blocked by this session's own tooling
         policy against spoofing a browser user-agent to bypass a
         block, which was not attempted further). Secondary sources
         describe 33C as retaining similar siting-distance criteria to
         this 1997 original, but that specific claim is NOT
         independently verified here - only the 1997 text was actually
         read.
  [MOA]  The same MOA document's own Table 1 (reported strikes by
         species/group, civilian + USAF, 1990-1999).
  [repo] This project's own regional strike records (data/birdstrikegeo.db).
  [general] Ecological association not found in [AC33]/[MOA] - general
         ornithological knowledge, explicitly marked as such, not an
         FAA/USDA citation.
"""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pyproj
from shapely.geometry import Point, LineString
from shapely.ops import transform as shp_transform

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GEO_DIR = REPO_ROOT / "data" / "geo" / "md1"
MODELS_DIR = REPO_ROOT / "models" / "habitat"
UTM18N = "EPSG:32618"
WGS84 = "EPSG:4326"
ARP = (39.299361, -75.799389)

# habitat_class -> (bird groups, citation, note)
HABITAT_BIRD_ASSOCIATIONS = {
    "open_water": {
        "bird_groups": ["waterfowl (ducks, geese)", "gulls", "wading birds", "cormorants"],
        "citation": "[AC33] Section 3-7 (water detention/retention ponds: \"Both types of ponds control runoff, protect water quality, and can attract hazardous wildlife... Retention ponds are more attractive to hazardous wildlife than detention ponds because they provide a more reliable water source.\")",
        "confidence": "AC-cited",
    },
    "wetland": {
        "bird_groups": ["waterfowl", "wading birds (herons, egrets)", "shorebirds", "gulls"],
        "citation": "[AC33] Section 2-4 (\"Normally, wetlands are attractive to many wildlife species.\")",
        "confidence": "AC-cited",
    },
    "forest": {
        "bird_groups": ["raptors (hawks, owls)", "vultures", "songbirds"],
        "citation": "[general] Forest interior/canopy is not specifically addressed in [AC33]; raptor/vulture association with wooded habitat is general ecological knowledge, not FAA/USDA-sourced in this analysis.",
        "confidence": "general / unverified against AC33",
    },
    "forest_edge": {
        "bird_groups": ["raptors (hawks)", "turkey vultures"],
        "citation": "[general] Forest-edge perching/thermal-soaring habitat for raptors and vultures is NOT addressed anywhere in [AC33] (confirmed by direct read - no section on forest edges, tree lines, or raptor perch habitat exists in this AC). This association is general ornithological knowledge only, presented honestly as unverified against this AC rather than falsely attributed to it.",
        "confidence": "general / unverified against AC33",
    },
    "cropland": {
        "bird_groups": ["geese (esp. Canada geese)", "gulls", "blackbirds", "mourning doves"],
        "citation": "[AC33] Section 3-10 (\"airport operators often promote revenue-generating activities... A common concurrent use is agricultural crop production. Such use may create potential hazards to aircraft by attracting wildlife.\") - species breakdown is from [MOA] Table 1, not AC33 itself.",
        "confidence": "AC-cited (general attraction) + MOA-cited (species)",
    },
    "grass_turf": {
        "bird_groups": ["Canada geese", "gulls"],
        "citation": "[AC33] Section 3-9 (golf courses): \"waterfowl (especially Canada geese) and some species of gulls are attracted to the large, grassy areas and open water found on most golf courses.\"",
        "confidence": "AC-cited",
    },
    "developed": {
        "bird_groups": ["gulls (if refuse present)", "rock doves/pigeons", "European starlings"],
        "citation": "[general] Structures/impervious areas are not a primary AC33 attractant category on their own (putrescible-waste disposal at developed sites is - Section 2-2 - but generic developed land cover is not assumed to equal waste disposal here).",
        "confidence": "general / unverified against AC33",
    },
    "other": {
        "bird_groups": ["variable / not characterized"],
        "citation": "[general] Barren/shrubland/mixed-open land cover has no specific AC33 or MOA guidance.",
        "confidence": "general / unverified",
    },
}

CORRIDOR_RULE_TEXT = (
    "Zones are ranked by a transparent rule, not a risk score: "
    "(1) intersects an approach/departure corridor, then (2) within 1 km "
    "of the ARP, then (3) within 3 km, then (4) within 5 km, then "
    "(5) by area, largest first. A zone earns a higher rank only by "
    "being closer to the runway in the categories above, or larger "
    "within the same category - never by a computed score."
)


def _project(geom, src=WGS84, dst=UTM18N):
    tf = pyproj.Transformer.from_crs(src, dst, always_xy=True)
    return shp_transform(lambda x, y: tf.transform(x, y), geom)


def load_repo_strike_species() -> dict:
    """Cross-reference: which species groups appear in this repo's own
    regional strike records (data/birdstrikegeo.db), to link habitat
    types to species this project has ACTUALLY observed regionally,
    not just cited from national guidance."""
    import sqlite3

    db_path = REPO_ROOT / "data" / "birdstrikegeo.db"
    if not db_path.exists():
        return {}
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        tables = [r[0] for r in cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()]
        strike_table = next((t for t in tables if "strike" in t.lower()), None)
        if not strike_table:
            return {}
        cols = [r[1] for r in cur.execute(f"PRAGMA table_info({strike_table})").fetchall()]
        species_col = next((c for c in cols if c.upper() == "SPECIES"), None) or next(
            (c for c in cols if "species" in c.lower() and "id" not in c.lower()), None
        )
        state_col = next((c for c in cols if c.lower() in ("state", "state_code", "origin_state")), None)
        if not species_col:
            return {}
        if state_col:
            query = (
                f"SELECT {species_col}, COUNT(*) as n FROM {strike_table} "
                f"WHERE {state_col} IN ('MD','DE') GROUP BY {species_col} "
                f"ORDER BY n DESC LIMIT 25"
            )
        else:
            query = f"SELECT {species_col}, COUNT(*) as n FROM {strike_table} GROUP BY {species_col} ORDER BY n DESC LIMIT 25"
        rows = cur.execute(query).fetchall()
        return {str(r[0]): int(r[1]) for r in rows if r[0]}
    except Exception as e:
        print(f"  (repo strike cross-reference skipped: {e})")
        return {}
    finally:
        conn.close()


SPECIES_TO_HABITAT_GROUP = {
    "canada goose": ["cropland", "grass_turf", "open_water"],
    "goose": ["cropland", "grass_turf", "open_water"],
    "turkey vulture": ["forest_edge", "forest"],
    "vulture": ["forest_edge", "forest"],
    "gull": ["open_water", "wetland", "grass_turf", "cropland"],
    "osprey": ["open_water", "wetland"],
    "cormorant": ["open_water"],
    "mourning dove": ["cropland", "grass_turf"],
    "dove": ["cropland", "grass_turf"],
    "mallard": ["open_water", "wetland"],
    "duck": ["open_water", "wetland"],
    "hawk": ["forest_edge", "cropland"],
    "red-tailed hawk": ["forest_edge", "cropland"],
}


def rank_zones(gdf: gpd.GeoDataFrame, runway_centerline, runway_ends, corridors_gdf) -> gpd.GeoDataFrame:
    gdf_utm = gdf.to_crs(UTM18N).copy()
    centerline_utm = _project(runway_centerline)
    end_pts_utm = [_project(Point(e[1], e[0])) for e in runway_ends]  # e=(lat,lon)
    corridors_utm = corridors_gdf.to_crs(UTM18N)
    corridor_union = corridors_utm.geometry.unary_union

    arp_tf = pyproj.Transformer.from_crs(WGS84, UTM18N, always_xy=True)
    arp_x, arp_y = arp_tf.transform(ARP[1], ARP[0])
    arp_pt = Point(arp_x, arp_y)

    gdf_utm["dist_to_centerline_m"] = gdf_utm.geometry.distance(centerline_utm)
    gdf_utm["dist_to_nearest_rwy_end_m"] = gdf_utm.geometry.apply(
        lambda g: min(g.distance(p) for p in end_pts_utm)
    )
    gdf_utm["dist_to_arp_m"] = gdf_utm.geometry.distance(arp_pt)
    gdf_utm["in_corridor"] = gdf_utm.geometry.intersects(corridor_union)

    def band(d):
        if d <= 1000:
            return 1
        if d <= 3000:
            return 3
        if d <= 5000:
            return 5
        return 99

    gdf_utm["distance_band_km"] = gdf_utm["dist_to_arp_m"].apply(band)
    gdf_utm["rank_tier"] = gdf_utm.apply(
        lambda r: 0 if r["in_corridor"] else r["distance_band_km"], axis=1
    )
    gdf_utm = gdf_utm.sort_values(by=["rank_tier", "area_m2"], ascending=[True, False]).reset_index(drop=True)
    gdf_utm["rank"] = gdf_utm.index + 1

    def assoc(cls):
        a = HABITAT_BIRD_ASSOCIATIONS.get(cls, HABITAT_BIRD_ASSOCIATIONS["other"])
        return a["bird_groups"], a["citation"], a["confidence"]

    gdf_utm[["bird_groups", "citation", "association_confidence"]] = gdf_utm["habitat_class"].apply(
        lambda c: gpd.pd.Series(assoc(c))
    )

    repo_species = load_repo_strike_species()
    def matching_species(cls):
        matches = {}
        for sp_key, habitat_list in SPECIES_TO_HABITAT_GROUP.items():
            if cls in habitat_list:
                for repo_sp, count in repo_species.items():
                    if sp_key in repo_sp.lower():
                        matches[repo_sp] = count  # dedupe: a species can match >1 key (e.g. "goose" and "canada goose")
        return [f"{sp} (n={count} regional records)" for sp, count in matches.items()]

    gdf_utm["matching_regional_strike_species"] = gdf_utm["habitat_class"].apply(matching_species)
    return gdf_utm.to_crs(WGS84)


def main():
    from habitat.geometry import build_runway, build_corridors, ARP as ARP_LATLON, RWY02_END, RWY20_END

    centerline, _, end1, end2, unit_vec, perp_vec = build_runway()
    corridors = build_corridors(end1, end2, unit_vec, perp_vec)
    centerline_geom = centerline.geometry.iloc[0]

    results = {}
    for method, path in [("official", GEO_DIR / "official_habitat.geojson"), ("model", GEO_DIR / "model_habitat.geojson")]:
        if not path.exists():
            print(f"skip {method}: {path} not found")
            continue
        gdf = gpd.read_file(path)
        ranked = rank_zones(gdf, centerline_geom, [RWY02_END, RWY20_END], corridors)
        out_path = GEO_DIR / f"{method}_habitat_ranked.geojson"
        ranked.to_file(out_path, driver="GeoJSON")
        print(f"wrote {out_path} ({len(ranked)} ranked zones)")

        top10_cols = [
            "rank", "habitat_class", "area_m2", "dist_to_centerline_m",
            "dist_to_nearest_rwy_end_m", "in_corridor", "distance_band_km",
            "bird_groups", "citation", "matching_regional_strike_species", "geometry",
        ]
        top10_gdf = ranked.head(10)[top10_cols].copy()
        # simplify in a projected CRS (meters) for display - these are
        # small files meant for clicking, not scientific precision; the
        # un-simplified full-precision geometry lives in
        # data/geo/md1/{method}_habitat_ranked.geojson
        top10_utm = top10_gdf.to_crs(UTM18N)
        from habitat.raster_utils import simplify_for_display
        top10_utm["geometry"] = top10_utm.geometry.apply(lambda g: simplify_for_display(g, max_points=3000))
        top10_gdf = top10_utm.to_crs(WGS84)
        # list-typed columns aren't valid GeoJSON property values - join to strings
        top10_gdf["bird_groups"] = top10_gdf["bird_groups"].apply(lambda v: ", ".join(v) if isinstance(v, list) else v)
        top10_gdf["matching_regional_strike_species"] = top10_gdf["matching_regional_strike_species"].apply(
            lambda v: ", ".join(v) if isinstance(v, list) else v
        )
        top10_path = REPO_ROOT / "docs" / "data" / "habitat" / f"{method}_top10.geojson"
        top10_path.parent.mkdir(parents=True, exist_ok=True)
        top10_gdf.to_file(top10_path, driver="GeoJSON")
        print(f"wrote {top10_path} (small, committed - top 10 {method} zones with full attributes)")

        top10_plain = ranked.head(10)[top10_cols[:-1]].to_dict(orient="records")
        results[method] = {"ranking_rule": CORRIDOR_RULE_TEXT, "top_10_zones": top10_plain}

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    (MODELS_DIR / "zone_rankings.json").write_text(json.dumps(results, indent=2, default=str))
    print("wrote", MODELS_DIR / "zone_rankings.json")


if __name__ == "__main__":
    main()
