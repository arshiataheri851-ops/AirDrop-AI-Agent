import numpy as np

from src.decision_engine import choose_action
from src.threat_analyzer import ThreatAssessment, assess_tracks
from src.tracker import MultiObjectTracker
from src.vision import VisualDetection


def det(x, y=40):
    return VisualDetection(x, y, 20, 8, float(x + 10), float(y + 4), 90.0, 0.9)


def test_tracker_keeps_identity_for_nearby_detection():
    tracker = MultiObjectTracker(max_match_distance=30)
    first = tracker.update([det(10)], 0)
    second = tracker.update([det(14)], 1)
    assert first[0].track_id == second[0].track_id
    assert second[0].displacement > 0


def test_tracker_expires_lost_track():
    tracker = MultiObjectTracker(max_missed_frames=1)
    tracker.update([det(10)], 0)
    tracker.update([], 1)
    result = tracker.update([], 2)
    assert result == []


def test_threat_assessment_returns_ranked_candidate():
    tracker = MultiObjectTracker()
    tracker.update([det(10)], 0)
    tracks = tracker.update([det(20)], 1)
    scores = assess_tracks(tracks, 640, 480)
    assert len(scores) == 1
    assert scores[0].label == "moving_visual_candidate"  # 10 px/frame exceeds the motion threshold


def test_decision_requires_motion_evidence():
    stationary = ThreatAssessment(1, 0.9, 0.0, 0.9, "stationary_or_unconfirmed")
    assert choose_action([stationary]).action == "observe"
    moving = ThreatAssessment(2, 0.8, 3.0, 0.9, "moving_visual_candidate")
    decision = choose_action([stationary, moving])
    assert decision.action == "inspect_candidate"
    assert decision.selected_track_id == 2


def test_offline_pipeline_handles_empty_frame():
    from src.agent_pipeline import OfflineAgentPipeline
    pipeline = OfflineAgentPipeline()
    frame = np.zeros((100, 160, 3), dtype=np.uint8)
    result = pipeline.process(frame, 0)
    assert result.detection_count == 0
    assert result.decision["action"] == "observe"
