"""Multi-object tracker for offline visual candidates."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import hypot
from .vision import VisualDetection


@dataclass
class Track:
    track_id: int
    detection: VisualDetection
    first_frame: int
    last_frame: int
    history: list[tuple[int, float, float]] = field(default_factory=list)
    missed_frames: int = 0

    @property
    def velocity_px_per_frame(self) -> tuple[float, float]:
        if len(self.history) < 2:
            return (0.0, 0.0)
        f0, x0, y0 = self.history[-2]
        f1, x1, y1 = self.history[-1]
        dt = max(1, f1 - f0)
        return ((x1 - x0) / dt, (y1 - y0) / dt)

    @property
    def displacement(self) -> float:
        if len(self.history) < 2:
            return 0.0
        _, x0, y0 = self.history[0]
        _, x1, y1 = self.history[-1]
        return hypot(x1 - x0, y1 - y0)


class MultiObjectTracker:
    """Greedy gated association; stable IDs survive brief detection dropouts."""

    def __init__(self, max_match_distance: float = 70.0, max_missed_frames: int = 5,
                 history_size: int = 12) -> None:
        if max_match_distance <= 0 or max_missed_frames < 0 or history_size < 2:
            raise ValueError("invalid tracker configuration")
        self.max_match_distance = max_match_distance
        self.max_missed_frames = max_missed_frames
        self.history_size = history_size
        self.tracks: dict[int, Track] = {}
        self._next_id = 1

    def update(self, detections: list[VisualDetection], frame_index: int) -> list[Track]:
        candidates = sorted(
            ((hypot(d.center_x - t.detection.center_x, d.center_y - t.detection.center_y), tid, idx)
             for tid, t in self.tracks.items() for idx, d in enumerate(detections)
             if t.missed_frames <= self.max_missed_frames),
            key=lambda row: row[0],
        )
        used_tracks: set[int] = set()
        used_detections: set[int] = set()
        for distance, tid, idx in candidates:
            if distance > self.max_match_distance:
                break
            if tid in used_tracks or idx in used_detections:
                continue
            track = self.tracks[tid]
            det = detections[idx]
            track.detection = det
            track.last_frame = frame_index
            track.missed_frames = 0
            track.history.append((frame_index, det.center_x, det.center_y))
            track.history = track.history[-self.history_size:]
            used_tracks.add(tid)
            used_detections.add(idx)

        for tid, track in list(self.tracks.items()):
            if tid not in used_tracks:
                track.missed_frames += 1
                if track.missed_frames > self.max_missed_frames:
                    del self.tracks[tid]

        for idx, det in enumerate(detections):
            if idx in used_detections:
                continue
            tid = self._next_id
            self._next_id += 1
            self.tracks[tid] = Track(tid, det, frame_index, frame_index,
                                     [(frame_index, det.center_x, det.center_y)])
        return sorted(self.tracks.values(), key=lambda t: t.track_id)
