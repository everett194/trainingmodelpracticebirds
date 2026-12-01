import numpy as np

from habitat.compare import confusion_and_metrics
from habitat.schema import CLASSES, NODATA_ID


def test_confusion_and_metrics_perfect_agreement():
    official = np.array([[0, 0, 1], [1, 2, 2]], dtype=np.uint8)
    model = official.copy()
    cm, overall_acc, per_class, n_valid, n_invalid = confusion_and_metrics(official, model)
    assert overall_acc == 1.0
    assert n_valid == 6
    assert n_invalid == 0
    assert per_class[CLASSES[0]]["iou"] == 1.0


def test_confusion_and_metrics_excludes_nodata():
    official = np.array([[0, NODATA_ID], [1, 1]], dtype=np.uint8)
    model = np.array([[0, 5], [1, 0]], dtype=np.uint8)
    cm, overall_acc, per_class, n_valid, n_invalid = confusion_and_metrics(official, model)
    # only the 3 non-NODATA_ID official pixels are compared (model's own
    # value of 5 at that masked pixel is irrelevant - official side was nodata)
    assert n_valid == 3
    assert n_invalid == 1


def test_confusion_and_metrics_total_disagreement():
    official = np.full((2, 2), 0, dtype=np.uint8)
    model = np.full((2, 2), 1, dtype=np.uint8)
    cm, overall_acc, per_class, n_valid, n_invalid = confusion_and_metrics(official, model)
    assert overall_acc == 0.0
    assert per_class[CLASSES[0]]["recall"] == 0.0
    assert per_class[CLASSES[1]]["precision"] == 0.0
