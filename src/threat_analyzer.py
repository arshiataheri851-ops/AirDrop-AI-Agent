"""Heuristic threat scoring for tracked visual candidates (not enemy identification)."""
from __future__ import annotations

from dataclasses import dataclass
from .tracker import Track


@dataclass(frozen=True)
class ThreatAssessment:
    track_id: int
    score: float
    motion_px_per_frame: float
    confidence: float
    label: str


def assess_tracks(tracks: list[Track], frame_width: int, frame_height: int) -> list[ThreatAssessment]:
    if frame_width <= 0 or frame_height <= 0:
        raise ValueError("frame dimensions must be positive")
    diagonal = (frame_width ** 2 + frame_height ** 2) ** 0.5
    results = []
    for track in tracks:
        vx, vy = track.velocity_px_per_frame
        speed = (vx * vx + vy * vy) ** 0.5
        d = track.detection
        center_distance = (((d.center_x - frame_width / 2) ** 2 +
                            (d.center_y - frame_height / 2) ** 2) ** 0.5) / diagonal
        recency = 1.0 / (1.0 + track.missed_frames)
        motion = min(1.0, speed / 8.0)
        centrality = 1.0 - min(1.0, center_distance)
        score = 0.40 * d.confidence + 0.25 * motion + 0.20 * centrality + 0.15 * recency
        label = "moving_visual_candidate" if speed >= 1.5 else "stationary_or_unconfirmed"
        results.append(ThreatAssessment(track.track_id, round(score, 4), round(speed, 3),
                                        d.confidence, label))
    return sorted(results, key=lambda item: item.score, reverse=True)
