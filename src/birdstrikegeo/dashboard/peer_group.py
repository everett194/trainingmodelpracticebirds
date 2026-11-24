"""
birdstrikegeo.dashboard.peer_group
------------------------------------
Peer-group fallback for a GAC prospect airport with too few local
reports to say anything on its own (< PEER_GROUP_MINIMUM_N, same
threshold spirit as dashboard.query's small-sample/insufficient-
evidence thresholds). Finds other non-towered GA airports with similar
habitat (distance to open water, wetland/ag land-cover share) and
similar size (based-aircraft total, when known) - a second, orthogonal
pooling axis alongside dashboard.evidence's existing region/national
fallback, not a replacement for it: a peer group is "airports like this
one, regardless of where they are," region is "airports near this one,
regardless of what they're like."

Pure/offline: takes plain dicts/lists already loaded by data_access,
airport_sets, airport_master, and habitat - no I/O of its own, so it's
directly unit-testable on synthetic rows.
"""

from __future__ import annotations

import math

PEER_GROUP_MINIMUM_N = 10


def _habitat_vector(habitat_row: dict | None) -> tuple[float, float] | None:
    if habitat_row is None:
        return None
    water = habitat_row.get("water_distance_km")
    wetland_ag = habitat_row.get("wetland_ag_share_5km")
    if water is None or wetland_ag is None or (isinstance(water, float) and math.isnan(water)):
        return None
    return (float(water), float(wetland_ag))


def _size_tier(based_aircraft_total: int | None) -> str:
    """Coarse, transparent size buckets - never a trained/black-box classifier."""
    if based_aircraft_total is None:
        return "unknown"
    if based_aircraft_total < 10:
        return "small"
    if based_aircraft_total < 30:
        return "medium"
    return "large"


def find_peer_airports(
    target_airport_id: str, roster: list[dict], habitat_by_airport: dict[str, dict],
    airport_master_by_lid: dict[str, dict] | None = None, max_peers: int = 10,
) -> dict:
    """
    Returns {"peers": [airport_id, ...] (nearest first), "reason": str
    describing why there are 0 peers, if there are 0}. Candidates are
    every OTHER airport in `roster` marked towered=False with resolvable
    habitat data; ranked by Euclidean distance in (water_distance_km,
    wetland_ag_share_5km) space to the target's own habitat vector,
    with same-size-tier candidates (based-aircraft total, when known on
    both sides) preferred via a tie-break, never a hard filter - a
    close habitat match of a different size is still a better peer than
    an unmatched-habitat airport of the same size.
    """
    target_id = target_airport_id.strip().upper()
    target_vector = _habitat_vector(habitat_by_airport.get(target_id))
    if target_vector is None:
        return {"peers": [], "reason": "no_habitat_data_for_target"}

    master_by_lid = airport_master_by_lid or {}
    target_master = master_by_lid.get(target_id, {})
    target_size = _size_tier((target_master.get("based_aircraft") or {}).get("total"))

    candidates = []
    for airport in roster:
        candidate_id = airport["faa_lid"].strip().upper()
        if candidate_id == target_id or airport.get("towered"):
            continue
        candidate_vector = _habitat_vector(habitat_by_airport.get(candidate_id))
        if candidate_vector is None:
            continue
        distance = math.hypot(candidate_vector[0] - target_vector[0], candidate_vector[1] - target_vector[1])
        candidate_master = master_by_lid.get(candidate_id, {})
        candidate_size = _size_tier((candidate_master.get("based_aircraft") or {}).get("total"))
        same_size_tier = candidate_size == target_size and target_size != "unknown"
        candidates.append((distance, 0 if same_size_tier else 1, candidate_id))

    if not candidates:
        return {"peers": [], "reason": "no_non_towered_candidates_with_habitat_data"}

    candidates.sort(key=lambda c: (c[0], c[1]))
    return {"peers": [c[2] for c in candidates[:max_peers]], "reason": None}
