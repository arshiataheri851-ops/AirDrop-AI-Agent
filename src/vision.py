"""Offline visual perception for saved screenshots/video frames.

Red detections are candidates only; this module never asserts that a region is an enemy.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import cv2
import numpy as np


@dataclass(frozen=True)
class VisualDetection:
    x: int
    y: int
    width: int
    height: int
    center_x: float
    center_y: float
    area: float
    confidence: float
    label: str = "red_visual_candidate"


def detect_candidates(frame_bgr: np.ndarray, min_area: int = 12,
                      max_area: int = 18000) -> list[VisualDetection]:
    """Detect compact red regions in a BGR frame."""
    if not isinstance(frame_bgr, np.ndarray) or frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
        raise ValueError("frame_bgr must have shape (height, width, 3)")
    if min_area <= 0 or max_area < min_area:
        raise ValueError("area thresholds must be positive and ordered")
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    mask1 = cv2.inRange(hsv, np.array([0, 75, 65], np.uint8), np.array([12, 255, 255], np.uint8))
    mask2 = cv2.inRange(hsv, np.array([168, 75, 65], np.uint8), np.array([180, 255, 255], np.uint8))
    mask = cv2.bitwise_or(mask1, mask2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, _, stats, centers = cv2.connectedComponentsWithStats(mask, 8)
    detections: list[VisualDetection] = []
    for i in range(1, count):
        x, y, w, h, area = (int(v) for v in stats[i])
        if area < min_area or area > max_area:
            continue
        cx, cy = centers[i]
        fill = min(1.0, area / max(float(w * h), 1.0))
        compactness = min(1.0, area / 120.0)
        confidence = round(0.65 * fill + 0.35 * compactness, 3)
        detections.append(VisualDetection(x, y, w, h, float(cx), float(cy), float(area), confidence))
    return sorted(detections, key=lambda d: (d.center_y, d.center_x))


def detections_as_dicts(detections: list[VisualDetection]) -> list[dict[str, Any]]:
    return [asdict(item) for item in detections]
