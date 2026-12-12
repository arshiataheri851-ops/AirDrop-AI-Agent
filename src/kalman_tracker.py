"""Constant-velocity Kalman tracking with gated Hungarian assignment (NumPy only)."""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np
from .vision import VisualDetection


def _hungarian(cost: np.ndarray) -> list[tuple[int, int]]:
    """Minimum-cost assignment for a rectangular matrix; O(n^3), no SciPy dependency."""
    if cost.size == 0:
        return []
    transposed = cost.shape[0] > cost.shape[1]
    a = cost.T if transposed else cost
    n, m = a.shape
    u = np.zeros(n + 1); v = np.zeros(m + 1)
    p = np.zeros(m + 1, dtype=int); way = np.zeros(m + 1, dtype=int)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = np.full(m + 1, np.inf)
        used = np.zeros(m + 1, dtype=bool)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = np.inf; j1 = 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = a[i0 - 1, j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur; way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]; j1 = j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta; v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]; p[j0] = p[j1]; j0 = j1
            if j0 == 0:
                break
    pairs = [(p[j] - 1, j - 1) for j in range(1, m + 1) if p[j] != 0]
    return [(j, i) for i, j in pairs] if transposed else pairs


@dataclass
class KalmanTrack:
    track_id: int
    state: np.ndarray
    covariance: np.ndarray
    detection: VisualDetection
    age: int = 1
    missed: int = 0
    hits: int = 1

    @property
    def position(self) -> tuple[float, float]:
        return float(self.state[0]), float(self.state[1])

    @property
    def velocity(self) -> tuple[float, float]:
        return float(self.state[2]), float(self.state[3])


class KalmanMultiObjectTracker:
    def __init__(self, gate_distance: float = 90.0, max_missed: int = 8,
                 process_noise: float = 2.0, measurement_noise: float = 8.0) -> None:
        if gate_distance <= 0 or max_missed < 0:
            raise ValueError("invalid tracker configuration")
        self.gate_distance = gate_distance
        self.max_missed = max_missed
        self.q = process_noise
        self.r = measurement_noise
        self.tracks: dict[int, KalmanTrack] = {}
        self.next_id = 1
        self.last_frame: int | None = None

    def update(self, detections: list[VisualDetection], frame_index: int) -> list[KalmanTrack]:
        if self.last_frame is not None and frame_index <= self.last_frame:
            raise ValueError("frame_index must increase monotonically")
        dt = 1.0 if self.last_frame is None else float(min(frame_index - self.last_frame, 5))
        self.last_frame = frame_index
        f = np.array([[1,0,dt,0],[0,1,0,dt],[0,0,1,0],[0,0,0,1]], dtype=float)
        h = np.array([[1,0,0,0],[0,1,0,0]], dtype=float)
        q = self.q * np.array([[dt**4/4,0,dt**3/2,0],[0,dt**4/4,0,dt**3/2],
                               [dt**3/2,0,dt**2,0],[0,dt**3/2,0,dt**2]], dtype=float)
        tracks = list(self.tracks.values())
        for t in tracks:
            t.state = f @ t.state
            t.covariance = f @ t.covariance @ f.T + q
            t.age += 1
        cost = np.full((len(tracks), len(detections)), 1e6, dtype=float)
        for i, t in enumerate(tracks):
            for j, d in enumerate(detections):
                delta = np.array([d.center_x, d.center_y]) - h @ t.state
                innovation = h @ t.covariance @ h.T + np.eye(2) * self.r
                distance = float(np.sqrt(max(0.0, delta @ np.linalg.solve(innovation, delta))))
                if distance <= self.gate_distance:
                    cost[i, j] = distance
        matched_t, matched_d = set(), set()
        for i, j in _hungarian(cost):
            if cost[i, j] >= 1e5:
                continue
            t, d = tracks[i], detections[j]
            z = np.array([d.center_x, d.center_y])
            innovation = z - h @ t.state
            s = h @ t.covariance @ h.T + np.eye(2) * self.r
            k = t.covariance @ h.T @ np.linalg.inv(s)
            t.state = t.state + k @ innovation
            t.covariance = (np.eye(4) - k @ h) @ t.covariance
            t.detection = d; t.missed = 0; t.hits += 1
            matched_t.add(t.track_id); matched_d.add(j)
        for t in tracks:
            if t.track_id not in matched_t:
                t.missed += 1
                if t.missed > self.max_missed:
                    self.tracks.pop(t.track_id, None)
        for j, d in enumerate(detections):
            if j in matched_d:
                continue
            state = np.array([d.center_x, d.center_y, 0.0, 0.0])
            self.tracks[self.next_id] = KalmanTrack(self.next_id, state, np.diag([25.,25.,100.,100.]), d)
            self.next_id += 1
        return sorted(self.tracks.values(), key=lambda t: t.track_id)
