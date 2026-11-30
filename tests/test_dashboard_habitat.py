import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from birdstrikegeo.dashboard.habitat import index_by_airport, load_habitat_features  # noqa: E402


def test_header_only_file_yields_empty_list(tmp_path):
    csv_path = tmp_path / "habitat.csv"
    csv_path.write_text("airport_id,water_distance_km,wetland_ag_share_5km\n")
    assert load_habitat_features(csv_path) == []


def test_missing_file_yields_empty_list(tmp_path):
    assert load_habitat_features(tmp_path / "missing.csv") == []


def test_loads_and_normalizes_airport_id(tmp_path):
    csv_path = tmp_path / "habitat.csv"
    csv_path.write_text("airport_id,water_distance_km,wetland_ag_share_5km\nk58m,1.2,0.35\n")
    rows = load_habitat_features(csv_path)
    assert rows[0]["airport_id"] == "K58M"
    assert rows[0]["water_distance_km"] == 1.2

    by_airport = index_by_airport(rows)
    assert by_airport["K58M"]["wetland_ag_share_5km"] == 0.35
