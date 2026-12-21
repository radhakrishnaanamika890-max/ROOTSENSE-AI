from typing import Any, Dict, List


def evaluate_confidence(
    evidence_count: int,
    reliability_score: float,
    conflicts: List[Dict[str, Any]],
    missing_evidence: List[str],
    top_hypothesis_score: float,
    historical_matches_count: int,
) -> Dict[str, Any]:
    """
    Calculates explainable heuristic diagnosis confidence (NOT a calibrated statistical probability).
    Penalizes missing and contradictory evidence and distinguishes confidence from anomaly severity.
    """
    completeness = min(1.0, evidence_count / 6.0)
    temporal_consistency = 0.9 if evidence_count >= 2 else 0.55
    cross_agent_agreement = max(0.35, 1.0 - 0.2 * len(conflicts))
    historical_factor = min(1.0, 0.65 + 0.12 * historical_matches_count)

    missing_penalty = min(0.28, 0.07 * len(missing_evidence))
    conflict_penalty = min(0.25, 0.10 * len(conflicts))

    raw = (
        0.28 * completeness
        + 0.24 * reliability_score
        + 0.18 * temporal_consistency
        + 0.15 * cross_agent_agreement
        + 0.15 * max(top_hypothesis_score, historical_factor * 0.6)
        - missing_penalty
        - conflict_penalty
    )
    confidence = round(max(0.12, min(0.95, raw)), 3)

    if confidence >= 0.78:
        uncertainty = "low"
    elif confidence >= 0.55:
        uncertainty = "moderate"
    else:
        uncertainty = "high"

    explanation = (
        f"Heuristic diagnosis confidence is {round(confidence * 100, 1)}% ({uncertainty} uncertainty). "
        f"Computed from evidence completeness ({round(completeness * 100)}%), data reliability "
        f"({round(reliability_score * 100)}%), cross-agent agreement ({round(cross_agent_agreement * 100)}%), "
        f"minus penalties for {len(missing_evidence)} missing item(s) and {len(conflicts)} conflict(s). "
        "Note: This is a heuristic evidence-coverage score, not a calibrated statistical probability."
    )

    return {
        "confidence_score": confidence,
        "uncertainty_level": uncertainty,
        "breakdown": {
            "evidence_completeness": round(completeness, 3),
            "data_source_reliability": round(reliability_score, 3),
            "temporal_consistency": round(temporal_consistency, 3),
            "cross_agent_agreement": round(cross_agent_agreement, 3),
            "historical_validation": round(historical_factor, 3),
            "missing_evidence_penalty": round(missing_penalty, 3),
            "contradictory_evidence_penalty": round(conflict_penalty, 3),
        },
        "explanation": explanation,
    }
