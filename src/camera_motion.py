"""Estimate global camera motion so apparent target motion is not confused with camera motion."""
from __future__ import annotations

from dataclasses import dataclass
import cv2
import numpy as np


@dataclass(frozen=True)
class CameraMotion:
    dx: float
    dy: float
    rotation_rad: float
    scale: float
    inlier_ratio: float
    reliable: bool


class CameraMotionEstimator:
    """Robust sparse optical-flow + partial-affine camera motion estimator."""
    def __init__(self, min_features: int = 12, min_inlier_ratio: float = 0.45) -> None:
        self.min_features = min_features
        self.min_inlier_ratio = min_inlier_ratio
        self._previous_gray: np.ndarray | None = None

    def reset(self) -> None:
        self._previous_gray = None

    def update(self, frame_bgr: np.ndarray) -> CameraMotion:
        if not isinstance(frame_bgr, np.ndarray) or frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
            raise ValueError("frame_bgr must have shape (height, width, 3)")
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        previous = self._previous_gray
        self._previous_gray = gray
        if previous is None or previous.shape != gray.shape:
            return CameraMotion(0.0, 0.0, 0.0, 1.0, 0.0, False)
        points = cv2.goodFeaturesToTrack(previous, maxCorners=300, qualityLevel=0.01,
                                         minDistance=8, blockSize=7)
        if points is None or len(points) < self.min_features:
            return CameraMotion(0.0, 0.0, 0.0, 1.0, 0.0, False)
        moved, status, _ = cv2.calcOpticalFlowPyrLK(previous, gray, points, None)
        if moved is None or status is None:
            return CameraMotion(0.0, 0.0, 0.0, 1.0, 0.0, False)
        good_old = points[status.ravel() == 1].reshape(-1, 2)
        good_new = moved[status.ravel() == 1].reshape(-1, 2)
        if len(good_old) < self.min_features:
            return CameraMotion(0.0, 0.0, 0.0, 1.0, 0.0, False)
        matrix, inliers = cv2.estimateAffinePartial2D(good_old, good_new, method=cv2.RANSAC,
                                                       ransacReprojThreshold=3.0)
        if matrix is None or inliers is None:
            return CameraMotion(0.0, 0.0, 0.0, 1.0, 0.0, False)
        ratio = float(inliers.mean())
        a, b = float(matrix[0, 0]), float(matrix[1, 0])
        scale = (a * a + b * b) ** 0.5
        reliable = ratio >= self.min_inlier_ratio and 0.75 <= scale <= 1.35
        return CameraMotion(float(matrix[0, 2]), float(matrix[1, 2]),
                            float(np.arctan2(b, a)), scale, ratio, reliable)
