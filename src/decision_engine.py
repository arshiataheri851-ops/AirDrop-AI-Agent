"""Deterministic decision policy for offline perception diagnostics."""
from __future__ import annotations

from dataclasses import dataclass
from .threat_analyzer import ThreatAssessment


@dataclass(frozen=True)
class AgentDecision:
    action: str
    selected_track_id: int | None
    reason: str


def choose_action(assessments: list[ThreatAssessment], min_confidence: float = 0.25,
                  min_threat_score: float = 0.30) -> AgentDecision:
    eligible = [a for a in assessments if a.label == "moving_visual_candidate"
                and a.confidence >= min_confidence and a.score >= min_threat_score]
    if not eligible:
        return AgentDecision("observe", None, "no candidate passed confidence and threat thresholds")
    best = max(eligible, key=lambda a: (a.score, a.confidence, -a.track_id))
    return AgentDecision("inspect_candidate", best.track_id,
                         f"highest heuristic score ({best.score:.3f}); visual candidate only, not a confirmed target")
