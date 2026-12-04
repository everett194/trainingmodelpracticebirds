from habitat.species_hazard import _normalize_species_key, PRESENCE_WEIGHT, build_hazard_table
from habitat import web_data


def test_normalize_species_key_strips_parentheticals():
    assert _normalize_species_key("Red-winged blackbird (ADDED from FBBO data)") == "red-winged blackbird"
    assert _normalize_species_key("Gulls (group: Ring-billed Gull & Herring Gull)") == "gulls"
    assert _normalize_species_key("Osprey") == "osprey"


def test_presence_weight_values_are_bounded_and_ordered():
    # detected should score strictly higher than an unknown/unsampled
    # month, which should score higher than monitored-and-absent -
    # this ordering is the whole point of the convention.
    assert 0.0 <= PRESENCE_WEIGHT["not_detected_monitored"] < PRESENCE_WEIGHT["not_sampled_by_method"]
    assert PRESENCE_WEIGHT["not_sampled_by_method"] < PRESENCE_WEIGHT["detected"] <= 1.0
    assert PRESENCE_WEIGHT["not_monitored"] == PRESENCE_WEIGHT["not_sampled_by_method"]


def test_build_hazard_table_structure_and_invariants():
    result, all_combos, species_table = build_hazard_table()

    assert "common grackle" in result["species_skipped_no_habitat_data"]
    assert "zones" in result and len(result["zones"]) == 10  # top-10 zones

    for rank, zone in result["zones"].items():
        assert set(zone["months"].keys()) == set(range(1, 13))
        for month, likely in zone["months"].items():
            hazards = [item["hazard"] for item in likely]
            assert hazards == sorted(hazards, reverse=True), "likely species must be sorted by hazard desc"
            for item in likely:
                assert item["hazard"] >= 0
                assert item["presence_status"] in PRESENCE_WEIGHT

    assert len(result["top_hazards"]) <= 5
    top_hazard_values = [h["hazard"] for h in result["top_hazards"]]
    assert top_hazard_values == sorted(top_hazard_values, reverse=True)
    if all_combos:
        assert result["top_hazards"][0]["hazard"] == max(c["hazard"] for c in all_combos)


def test_hazards_payload_filters_by_month():
    full = web_data.hazards_payload("MD1", None)
    assert full is not None
    filtered = web_data.hazards_payload("MD1", 6)
    assert filtered["month"] == 6
    for rank, zone in filtered["zones"].items():
        assert "likely_species" in zone
    for h in filtered["top_hazards"]:
        assert h["month"] == 6


def test_hazards_payload_rejects_unsupported_airport():
    assert web_data.hazards_payload("KXYZ", 1) is None
