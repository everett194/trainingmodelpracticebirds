import math

from habitat.geometry import (
    AOI_RADIUS_M,
    RUNWAY_LENGTH_FT,
    RUNWAY_WIDTH_FT,
    FT_TO_M,
    build_aoi,
    build_runway,
    build_corridors,
)


def test_aoi_radius_and_area():
    aoi_wgs84, aoi_utm = build_aoi()
    area_km2 = aoi_utm.geometry.area.iloc[0] / 1e6
    expected = math.pi * (AOI_RADIUS_M / 1000) ** 2
    assert abs(area_km2 - expected) / expected < 0.01
    assert aoi_wgs84.crs.to_epsg() == 4326


def test_runway_length_matches_nominal():
    centerline, poly, end1, end2, unit_vec, perp_vec = build_runway()
    length_m = centerline.to_crs(32618).geometry.length.iloc[0]
    expected_m = RUNWAY_LENGTH_FT * FT_TO_M
    # runway ends are real-world coords, not an exact 3000 ft line, so
    # allow a few meters of slack
    assert abs(length_m - expected_m) < 10


def test_runway_polygon_width():
    centerline, poly, end1, end2, unit_vec, perp_vec = build_runway()
    poly_utm = poly.to_crs(32618).geometry.iloc[0]
    length_utm = centerline.to_crs(32618).geometry.length.iloc[0]
    expected_width_m = RUNWAY_WIDTH_FT * FT_TO_M
    expected_area = length_utm * expected_width_m
    assert abs(poly_utm.area - expected_area) / expected_area < 0.01


def test_corridors_are_illustrative_and_sized():
    centerline, poly, end1, end2, unit_vec, perp_vec = build_runway()
    corridors = build_corridors(end1, end2, unit_vec, perp_vec)
    assert len(corridors) == 2
    assert corridors["illustrative"].all()
    assert set(corridors["name"]) == {
        "rwy02_approach_departure",
        "rwy20_approach_departure",
    }
