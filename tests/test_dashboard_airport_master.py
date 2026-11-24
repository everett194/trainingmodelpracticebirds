import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from birdstrikegeo.dashboard.airport_master import (  # noqa: E402
    index_by_lid,
    load_airport_master,
    load_runway_counts,
)


def test_header_only_file_yields_empty_list(tmp_path):
    csv_path = tmp_path / "master.csv"
    csv_path.write_text("LOC_ID,FACILITY_NAME,CONTROL_TOWER,SE,ME,J,H,GLIDERS,MILITARY,ULTRA_LIGHT\n")
    assert load_airport_master(csv_path) == []


def test_missing_file_yields_empty_list(tmp_path):
    assert load_airport_master(tmp_path / "does_not_exist.csv") == []


def test_parses_known_column_spellings(tmp_path):
    csv_path = tmp_path / "master.csv"
    csv_path.write_text(
        "LOC_ID,FACILITY_NAME,CONTROL_TOWER,SE,ME,J,H,GLIDERS,MILITARY,ULTRA_LIGHT\n"
        "k58m,Cecil County Airport,N,12,3,0,1,,,2\n"
        "KESN,Easton Airport,Y,20,5,1,0,0,0,0\n"
    )
    rows = load_airport_master(csv_path)
    assert len(rows) == 2
    by_lid = index_by_lid(rows)

    cecil = by_lid["K58M"]
    assert cecil["facility_name"] == "Cecil County Airport"
    assert cecil["control_tower"] is False
    assert cecil["based_aircraft"]["single_engine"] == 12
    assert cecil["based_aircraft"]["gliders"] is None  # blank cell, not fabricated as 0
    assert cecil["based_aircraft"]["total"] == 12 + 3 + 0 + 1 + 2

    easton = by_lid["KESN"]
    assert easton["control_tower"] is True
    assert easton["based_aircraft"]["total"] == 20 + 5 + 1 + 0 + 0 + 0 + 0


def test_alias_resolution_accepts_alternate_header_spelling(tmp_path):
    csv_path = tmp_path / "master.csv"
    csv_path.write_text("ARPT_ID,ARPT_NAME,TWR_ON_SITE,SE,ME,J,H,GLIDERS,MILITARY,ULTRA_LIGHT\nKSBY,Salisbury,Y,10,2,0,0,0,0,0\n")
    rows = load_airport_master(csv_path)
    assert rows[0]["faa_lid"] == "KSBY"
    assert rows[0]["control_tower"] is True


def test_unresolvable_required_column_raises_loudly(tmp_path):
    csv_path = tmp_path / "master.csv"
    csv_path.write_text("SOME_OTHER_ID,NAME\nKSBY,Salisbury\n")
    with pytest.raises(ValueError, match="couldn't find a column"):
        load_airport_master(csv_path)


def test_load_runway_counts_derives_count_from_sub_records(tmp_path):
    csv_path = tmp_path / "runways.csv"
    csv_path.write_text("LOC_ID,RUNWAY_ID\nKESN,04/22\nKESN,15/33\nK58M,09/27\n")
    counts = load_runway_counts(csv_path)
    assert counts["KESN"] == 2
    assert counts["K58M"] == 1


def test_runway_counts_empty_when_file_missing(tmp_path):
    assert load_runway_counts(tmp_path / "missing.csv") == {}
