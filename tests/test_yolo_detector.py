import numpy as np
import pytest

from src.yolo_detector import YoloPersonDetector


class Tensor:
    def __init__(self, value):
        self.value = np.asarray(value)
    def cpu(self):
        return self
    def numpy(self):
        return self.value


class FakeBoxes:
    xyxy = Tensor([[10, 20, 50, 90], [1, 2, 8, 9]])
    conf = Tensor([0.95, 0.99])
    cls = Tensor([0, 2])


class FakeKeypoints:
    data = Tensor([[[30, 25, .9], [25, 22, .8], [35, 22, .8], [20, 25, .7], [40, 25, .7]],
                   [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]]])


class FakeResult:
    boxes = FakeBoxes()
    keypoints = FakeKeypoints()
    names = {0: "person", 2: "car"}


class FakeModel:
    def predict(self, **kwargs):
        return [FakeResult()]


def test_yolo_adapter_returns_person_and_head_keypoints():
    detector = YoloPersonDetector(model=FakeModel())
    found = detector.predict(np.zeros((100, 100, 3), dtype=np.uint8))
    assert len(found) == 1
    assert found[0].label == "person_visual_observation"
    assert found[0].head_x == pytest.approx(30)
    assert found[0].head_y == pytest.approx(23.8, abs=.2)


def test_yolo_adapter_rejects_bad_frame():
    with pytest.raises(ValueError):
        YoloPersonDetector(model=FakeModel()).predict(np.zeros((10, 10), dtype=np.uint8))
