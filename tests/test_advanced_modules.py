import numpy as np
import pytest

from src.camera_motion import CameraMotionEstimator
from src.kalman_tracker import KalmanMultiObjectTracker, _hungarian
from src.target_classifier import classify_red_candidate
from src.vision import VisualDetection


def detection(x, y=40, confidence=0.9):
    return VisualDetection(x, y, 24, 8, float(x + 12), float(y + 4), 100.0, confidence)


def test_hungarian_finds_global_minimum_for_non_greedy_case():
    cost = np.array([[1.0, 2.0], [1.1, 100.0]])
    pairs = _hungarian(cost)
    assert set(pairs) == {(0, 1), (1, 0)}


def test_kalman_tracker_predicts_motion_and_keeps_identity():
    tracker = KalmanMultiObjectTracker(gate_distance=30)
    a = tracker.update([detection(10)], 0)[0]
    tracker.update([detection(20)], 1)
    result = tracker.update([detection(30)], 2)
    assert result[0].track_id == a.track_id
    assert result[0].velocity[0] > 0
    assert result[0].hits == 3


def test_kalman_tracker_rejects_non_monotonic_frames():
    tracker = KalmanMultiObjectTracker()
    tracker.update([], 4)
    with pytest.raises(ValueError):
        tracker.update([], 4)


def test_classifier_accepts_compact_horizontal_red_marker():
    result = classify_red_candidate(detection(20), 640, 480)
    assert result.accepted
    assert result.score >= 0.60


def test_classifier_rejects_bottom_ui_like_region():
    ui = VisualDetection(10, 450, 80, 20, 50.0, 460.0, 900.0, 0.9)
    result = classify_red_candidate(ui, 640, 480)
    assert not result.accepted


def test_camera_motion_first_frame_is_not_claimed_reliable():
    estimator = CameraMotionEstimator()
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    result = estimator.update(frame)
    assert not result.reliable


def test_camera_motion_estimates_synthetic_translation():
    rng = np.random.default_rng(42)
    first = rng.integers(0, 255, (240, 320, 3), dtype=np.uint8)
    second = np.roll(first, 5, axis=1)
    estimator = CameraMotionEstimator(min_features=8, min_inlier_ratio=0.3)
    estimator.update(first)
    result = estimator.update(second)
    assert result.reliable
    assert abs(result.dx - 5) < 2.5


def test_pipeline_reports_candidate_and_safe_observe_on_blank_frame():
    from src.agent_pipeline import OfflineAgentPipeline
    pipeline = OfflineAgentPipeline()
    frame = np.zeros((100, 160, 3), dtype=np.uint8)
    result = pipeline.process(frame, 0)
    assert result.detection_count == 0
    assert result.accepted_candidate_count == 0
    assert result.decision["action"] == "observe"
