import numpy as np

from habitat.predict import _majority_filter
from habitat.schema import NODATA_ID


def test_majority_filter_cleans_salt_and_pepper_noise():
    # a 7x7 block of class 2 with a few single-pixel class-0 "noise" spots
    arr = np.full((7, 7), 2, dtype=np.uint8)
    arr[3, 3] = 0
    arr[1, 5] = 1
    out = _majority_filter(arr, size=5)
    # the dominant class should still be 2 almost everywhere, including
    # at the noise pixel's location (its neighborhood is mostly class 2)
    assert out[3, 3] == 2
    assert (out == 2).sum() >= (arr == 2).sum()


def test_majority_filter_preserves_only_present_classes():
    arr = np.array([[5, 5, 5], [5, 7, 5], [5, 5, 5]], dtype=np.uint8)
    out = _majority_filter(arr, size=3)
    assert set(np.unique(out)).issubset({5, 7})


def test_majority_filter_handles_nodata_untouched_by_caller():
    # the function itself doesn't special-case NODATA_ID - callers mask
    # it back in afterward (see vectorize_model) - just confirm it runs
    # without error on an array containing it.
    arr = np.full((5, 5), NODATA_ID, dtype=np.uint8)
    arr[2, 2] = 3
    out = _majority_filter(arr, size=3)
    assert out.shape == arr.shape
