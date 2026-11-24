import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from birdstrikegeo.dashboard.airport_sets import (  # noqa: E402
    find_airport_in_sets,
    find_set_by_id,
    resolve_airport,
)


def _set(set_id, airports):
    return {"set_id": set_id, "label": set_id, "airports": airports}


def _airport(faa_lid, name="Test Field", towered=False):
    return {"faa_lid": faa_lid, "name": name, "municipality": "Anytown", "county": "Any", "towered": towered}


def test_find_set_by_id():
    sets = [_set("a", []), _set("b", [])]
    assert find_set_by_id(sets, "b")["set_id"] == "b"
    assert find_set_by_id(sets, "missing") is None


def test_find_airport_in_sets_is_case_insensitive():
    sets = [_set("a", [_airport("K58M")])]
    assert find_airport_in_sets("k58m", sets)["faa_lid"] == "K58M"
    assert find_airport_in_sets("NOPE", sets) is None


def test_resolve_airport_prefers_curated_set_entry():
    sets = [_set("a", [_airport("KESN", towered=True)])]
    resolved = resolve_airport("KESN", sets, master_rows_by_lid={"KESN": {"faa_lid": "KESN", "facility_name": "Wrong Name", "control_tower": False}})
    assert resolved["source"] == "airport_set"
    assert resolved["towered"] is True


def test_resolve_airport_falls_back_to_nasr_master_when_not_in_any_set():
    sets = [_set("a", [_airport("KESN")])]
    master = {"K58M": {"faa_lid": "K58M", "facility_name": "Cecil County Airport", "control_tower": False}}
    resolved = resolve_airport("K58M", sets, master_rows_by_lid=master)
    assert resolved["source"] == "nasr_5010"
    assert resolved["name"] == "Cecil County Airport"
    assert resolved["towered"] is False
    assert resolved["municipality"] is None


def test_resolve_airport_returns_none_when_unresolvable():
    sets = [_set("a", [])]
    assert resolve_airport("UNKNOWN", sets, master_rows_by_lid={}) is None
    assert resolve_airport("UNKNOWN", sets, master_rows_by_lid=None) is None
