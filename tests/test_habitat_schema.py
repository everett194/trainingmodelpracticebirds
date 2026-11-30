import numpy as np

from habitat.schema import (
    CLASSES,
    CLASS_TO_ID,
    NODATA_ID,
    CHESAPEAKE_LU_MAP,
    CHESAPEAKE_LC13_MAP,
    remap_raster,
)


def test_all_classes_have_colors():
    from habitat.schema import CLASS_COLORS
    for c in CLASSES:
        assert c in CLASS_COLORS
        assert CLASS_COLORS[c].startswith("#")


def test_remap_raster_basic():
    arr = np.array([[0, 4, 8], [16, 17, 99]], dtype=np.uint8)
    out = remap_raster(arr, CHESAPEAKE_LU_MAP)
    assert out[0, 0] == NODATA_ID  # 0 is nodata
    assert out[0, 1] == CLASS_TO_ID["open_water"]  # 4 = Water
    assert out[0, 2] == CLASS_TO_ID["forest"]  # 8 = Forest
    assert out[1, 0] == CLASS_TO_ID["cropland"]  # 16 = Cropland
    assert out[1, 1] == CLASS_TO_ID["cropland"]  # 17 = Pasture/Hay
    assert out[1, 2] == NODATA_ID  # unmapped value stays nodata


def test_lu_and_lc13_maps_cover_their_declared_value_ranges():
    assert set(CHESAPEAKE_LU_MAP.keys()) == set(range(18))
    assert set(CHESAPEAKE_LC13_MAP.keys()) == set(range(14))
    for v in CHESAPEAKE_LU_MAP.values():
        assert v is None or v in CLASSES
    for v in CHESAPEAKE_LC13_MAP.values():
        assert v is None or v in CLASSES
