"""Rule-based red-marker candidate classifier; not semantic enemy recognition."""
from __future__ import annotations
from dataclasses import dataclass
from .vision import VisualDetection


@dataclass(frozen=True)
class CandidateClassification:
    accepted: bool
    score: float
    reasons: tuple[str, ...]


def classify_red_candidate(d: VisualDetection, frame_width: int, frame_height: int) -> CandidateClassification:
    if frame_width <= 0 or frame_height <= 0:
        raise ValueError("frame dimensions must be positive")
    ratio = d.width / max(d.height, 1)
    area_fraction = d.area / float(frame_width * frame_height)
    reasons: list[str] = []
    score = 0.0
    if 1.2 <= ratio <= 8.0:
        score += 0.30; reasons.append("marker_like_aspect")
    else:
        reasons.append("aspect_not_marker_like")
    if 12 <= d.area <= 2500 and area_fraction < 0.025:
        score += 0.25; reasons.append("compact_region")
    else:
        reasons.append("region_size_suspicious")
    # Hard reject the lower HUD band; other features cannot outvote this exclusion.
    if d.center_y >= frame_height * 0.82:
        reasons.append("rejected_bottom_ui_band")
        return CandidateClassification(False, 0.0, tuple(reasons))
    score += 0.15; reasons.append("not_at_bottom_ui_band")
    if d.confidence >= 0.35:
        score += 0.30; reasons.append("strong_red_shape")
    else:
        reasons.append("weak_red_shape")
    return CandidateClassification(score >= 0.60, round(score, 3), tuple(reasons))
