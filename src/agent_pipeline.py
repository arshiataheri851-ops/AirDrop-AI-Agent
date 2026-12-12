"""One-frame offline perception-to-decision pipeline."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .decision_engine import AgentDecision, choose_action
from .telemetry import Telemetry
from .threat_analyzer import assess_tracks
from .tracker import MultiObjectTracker
from .vision import detect_candidates


@dataclass
class PipelineResult:
    frame_index: int
    detection_count: int
    tracks: list[dict[str, Any]]
    assessments: list[dict[str, Any]]
    decision: dict[str, Any]


class OfflineAgentPipeline:
    """Connects vision, tracking, threat scoring, decision and telemetry.

    Input is a caller-supplied saved frame; this class does not capture a live screen
    or issue game controls.
    """

    def __init__(self, telemetry_path: Path | None = None) -> None:
        self.tracker = MultiObjectTracker()
        self.telemetry = Telemetry(telemetry_path) if telemetry_path else None

    def process(self, frame_bgr: np.ndarray, frame_index: int) -> PipelineResult:
        detections = detect_candidates(frame_bgr)
        tracks = self.tracker.update(detections, frame_index)
        height, width = frame_bgr.shape[:2]
        assessments = assess_tracks([t for t in tracks if t.missed_frames == 0], width, height)
        decision: AgentDecision = choose_action(assessments)
        result = PipelineResult(
            frame_index=frame_index,
            detection_count=len(detections),
            tracks=[{
                "track_id": t.track_id,
                "center": [round(t.detection.center_x, 2), round(t.detection.center_y, 2)],
                "displacement_px": round(t.displacement, 2),
                "missed_frames": t.missed_frames,
            } for t in tracks],
            assessments=[asdict(a) for a in assessments],
            decision=asdict(decision),
        )
        if self.telemetry:
            self.telemetry.record("frame_processed", **asdict(result))
        return result
