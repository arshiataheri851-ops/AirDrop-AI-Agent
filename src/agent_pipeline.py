"""Offline perception-to-decision pipeline with camera compensation and Kalman tracking."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
import numpy as np
from dataclasses import replace

from .camera_motion import CameraMotionEstimator
from .decision_engine import AgentDecision, choose_action
from .kalman_tracker import KalmanMultiObjectTracker
from .target_classifier import classify_red_candidate
from .telemetry import Telemetry
from .threat_analyzer import ThreatAssessment
from .vision import VisualDetection, detect_candidates
from .yolo_detector import YoloPersonDetector


@dataclass
class PipelineResult:
    frame_index: int
    detection_count: int
    accepted_candidate_count: int
    camera_motion: dict[str, Any]
    tracks: list[dict[str, Any]]
    assessments: list[dict[str, Any]]
    decision: dict[str, Any]
    yolo_observation_count: int


class OfflineAgentPipeline:
    """Processes caller-supplied saved frames; never captures screen or controls a game."""
    def __init__(self, telemetry_path: Path | None = None, yolo_detector: YoloPersonDetector | None = None) -> None:
        self.camera_motion = CameraMotionEstimator()
        self.tracker = KalmanMultiObjectTracker()
        self.telemetry = Telemetry(telemetry_path) if telemetry_path else None
        self.yolo_detector = yolo_detector
        self._last_frame_index: int | None = None

    def process(self, frame_bgr: np.ndarray, frame_index: int) -> PipelineResult:
        if self._last_frame_index is not None and frame_index <= self._last_frame_index:
            raise ValueError("frame_index must increase monotonically")
        self._last_frame_index = frame_index
        detections = detect_candidates(frame_bgr)
        height, width = frame_bgr.shape[:2]
        motion = self.camera_motion.update(frame_bgr)
        classified = [(d, classify_red_candidate(d, width, height)) for d in detections]
        accepted = [d for d, c in classified if c.accepted]
        yolo_observations = self.yolo_detector.predict(frame_bgr) if self.yolo_detector else []
        # YOLO people are visual observations, never confirmed enemies.
        for obs in yolo_observations:
            x, y = obs.x1, obs.y1
            w, h = max(1.0, obs.x2 - obs.x1), max(1.0, obs.y2 - obs.y1)
            accepted.append(VisualDetection(int(x), int(y), int(w), int(h),
                float((obs.x1 + obs.x2) / 2), float((obs.y1 + obs.y2) / 2),
                float(w * h), float(obs.confidence), label=obs.label))
        # Remove estimated global camera translation before associating visual tracks.
        compensated = [replace(d, center_x=d.center_x - motion.dx,
                                center_y=d.center_y - motion.dy)
                       if motion.reliable else d for d in accepted]
        tracks = self.tracker.update(compensated, frame_index)
        assessments = []
        for track in tracks:
            if track.missed:
                continue
            vx, vy = track.velocity
            speed = float((vx * vx + vy * vy) ** 0.5)
            confidence = track.detection.confidence
            centrality = 1.0 - min(1.0, (((track.position[0] - width/2)**2 +
                                          (track.position[1] - height/2)**2)**0.5) /
                                       max((width**2 + height**2)**0.5, 1.0))
            score = 0.40 * confidence + 0.25 * min(1.0, speed/8.0) + 0.20 * centrality + 0.15
            label = ("moving_visual_candidate" if motion.reliable and speed >= 1.5
                     else "stationary_or_unconfirmed")
            assessments.append(ThreatAssessment(track.track_id, round(score, 4), round(speed, 3),
                                                confidence, label))
        assessments.sort(key=lambda a: a.score, reverse=True)
        decision: AgentDecision = choose_action(assessments)
        result = PipelineResult(
            frame_index=frame_index,
            detection_count=len(detections),
            accepted_candidate_count=len(accepted),
            camera_motion=asdict(motion),
            tracks=[{"track_id": t.track_id, "position": [round(v, 2) for v in t.position],
                     "velocity": [round(v, 2) for v in t.velocity], "missed": t.missed,
                     "hits": t.hits} for t in tracks],
            assessments=[asdict(a) for a in assessments],
            decision=asdict(decision),
            yolo_observation_count=len(yolo_observations))
        if self.telemetry:
            self.telemetry.record("frame_processed", **asdict(result))
        return result
