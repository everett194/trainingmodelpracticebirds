import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from birdstrikegeo.dashboard.peer_group import find_peer_airports  # noqa: E402


def _airport(faa_lid, towered=False):
    return {"faa_lid": faa_lid, "name": faa_lid, "municipality": "x", "county": "x", "towered": towered}


def test_no_peers_when_target_has_no_habitat_data():
    roster = [_airport("A"), _airport("B")]
    habitat = {"B": {"water_distance_km": 1.0, "wetland_ag_share_5km": 0.5}}
    result = find_peer_airports("A", roster, habitat)
    assert result["peers"] == []
    assert result["reason"] == "no_habitat_data_for_target"


def test_no_peers_when_no_non_towered_candidates_have_habitat_data():
    roster = [_airport("A"), _airport("B", towered=True)]
    habitat = {"A": {"water_distance_km": 1.0, "wetland_ag_share_5km": 0.5}}
    result = find_peer_airports("A", roster, habitat)
    assert result["peers"] == []
    assert result["reason"] == "no_non_towered_candidates_with_habitat_data"


def test_towered_airports_are_never_peers():
    roster = [_airport("A"), _airport("B", towered=True)]
    habitat = {
        "A": {"water_distance_km": 1.0, "wetland_ag_share_5km": 0.5},
        "B": {"water_distance_km": 1.0, "wetland_ag_share_5km": 0.5},
    }
    result = find_peer_airports("A", roster, habitat)
    assert result["peers"] == []


def test_ranks_by_habitat_distance_nearest_first():
    roster = [_airport("A"), _airport("B"), _airport("C")]
    habitat = {
        "A": {"water_distance_km": 1.0, "wetland_ag_share_5km": 0.5},
        "B": {"water_distance_km": 1.1, "wetland_ag_share_5km": 0.5},  # close
        "C": {"water_distance_km": 10.0, "wetland_ag_share_5km": 0.0},  # far
    }
    result = find_peer_airports("A", roster, habitat)
    assert result["peers"] == ["B", "C"]


def test_same_size_tier_breaks_ties_at_equal_distance():
    roster = [_airport("A"), _airport("B"), _airport("C")]
    habitat = {
        "A": {"water_distance_km": 1.0, "wetland_ag_share_5km": 0.5},
        "B": {"water_distance_km": 2.0, "wetland_ag_share_5km": 0.5},
        "C": {"water_distance_km": 2.0, "wetland_ag_share_5km": 0.5},
    }
    master = {
        "A": {"based_aircraft": {"total": 5}},   # small
        "B": {"based_aircraft": {"total": 40}},  # large
        "C": {"based_aircraft": {"total": 5}},   # small, same tier as A
    }
    result = find_peer_airports("A", roster, habitat, airport_master_by_lid=master)
    assert result["peers"][0] == "C"  # same size tier wins the tie


def test_max_peers_caps_result_length():
    roster = [_airport("A")] + [_airport(f"P{i}") for i in range(20)]
    habitat = {"A": {"water_distance_km": 1.0, "wetland_ag_share_5km": 0.5}}
    habitat.update({f"P{i}": {"water_distance_km": 1.0 + i, "wetland_ag_share_5km": 0.5} for i in range(20)})
    result = find_peer_airports("A", roster, habitat, max_peers=5)
    assert len(result["peers"]) == 5
