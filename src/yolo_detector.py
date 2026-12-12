"""Optional YOLO pose adapter for offline person/head observations.

Install the optional dependency set in requirements-yolo.txt. This module returns
visual observations only; it never labels a person as an enemy.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


@dataclass(frozen=True)
class PersonObservation:
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    head_x: float | None
    head_y: float | None
    head_confidence: float | None
    label: str = "person_visual_observation"


class YoloPersonDetector:
    """Lazy-loaded Ultralytics pose detector; injectable model keeps tests lightweight."""

    def __init__(self, weights: str = "yolo26n-pose.pt", confidence: float = 0.45,
                 model: Any | None = None) -> None:
        if not 0.0 < confidence <= 1.0:
            raise ValueError("confidence must be in (0, 1]")
        self.weights = weights
        self.confidence = confidence
        self._model = model

    def _load(self) -> Any:
        if self._model is None:
            try:
                from ultralytics import YOLO
            except ImportError as exc:
                raise RuntimeError(
                    "YOLO is optional. Install it with: pip install -r requirements-yolo.txt"
                ) from exc
            self._model = YOLO(self.weights)
        return self._model

    def predict(self, frame_bgr: np.ndarray) -> list[PersonObservation]:
        if not isinstance(frame_bgr, np.ndarray) or frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
            raise ValueError("frame_bgr must have shape (height, width, 3)")
        results = self._load().predict(source=frame_bgr, conf=self.confidence, verbose=False)
        observations: list[PersonObservation] = []
        for result in results:
            boxes = getattr(result, "boxes", None)
            if boxes is None:
                continue
            xyxy = boxes.xyxy.cpu().numpy() if hasattr(boxes.xyxy, "cpu") else np.asarray(boxes.xyxy)
            confs = boxes.conf.cpu().numpy() if hasattr(boxes.conf, "cpu") else np.asarray(boxes.conf)
            classes = boxes.cls.cpu().numpy() if hasattr(boxes.cls, "cpu") else np.asarray(boxes.cls)
            keypoints = getattr(result, "keypoints", None)
            points = None
            if keypoints is not None:
                points = keypoints.data.cpu().numpy() if hasattr(keypoints.data, "cpu") else np.asarray(keypoints.data)
            names = getattr(result, "names", {})
            for index, (box, score, class_id) in enumerate(zip(xyxy, confs, classes)):
                class_name = names.get(int(class_id), str(int(class_id))) if isinstance(names, dict) else str(int(class_id))
                if class_name != "person" or float(score) < self.confidence:
                    continue
                head_x = head_y = head_conf = None
                if points is not None and index < len(points) and points.shape[1] >= 5:
                    # COCO pose indices 0..4: nose, eyes, ears. Average visible head keypoints.
                    head_points = points[index, :5, :]
                    visible = head_points[head_points[:, 2] >= 0.25]
                    if len(visible):
                        head_x = float(np.mean(visible[:, 0]))
                        head_y = float(np.mean(visible[:, 1]))
                        head_conf = float(np.mean(visible[:, 2]))
                observations.append(PersonObservation(
                    *(float(v) for v in box), float(score), head_x, head_y, head_conf
                ))
        return observations
