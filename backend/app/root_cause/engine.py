from typing import Any, Dict, List
from app.domains.base import DomainAdapter


def evaluate_root_cause_hypotheses(
    adapter: DomainAdapter,
    anomalies: List[Dict[str, Any]],
    logs: List[Dict[str, Any]],
    first_abnormal_component: str | None,
    feedback_boosts: Dict[str, float] | None = None,
) -> List[Dict[str, Any]]:
    """
    Scores and ranks up to 5 probable root causes from the domain knowledge base
    using observed anomalies, log keywords, component origin, and human feedback history.
    Also detects unknown failure patterns when match scores are low.
    """
    observed_metrics = {a["metric_name"] for a in anomalies}
    observed_components = {a["component"] for a in anomalies} | {lg["component"] for lg in logs if lg.get("level") in ("ERROR", "CRITICAL")}
    log_text = " ".join((lg.get("message", "") + " " + (lg.get("error_code") or "")) for lg in logs).lower()
    feedback_boosts = feedback_boosts or {}

    hypotheses: List[Dict[str, Any]] = []

    for kb in adapter.knowledge_base:
        supporting: List[str] = []
        contradicting: List[str] = []
        missing: List[str] = []

        # 1. Symptom metric overlap
        matched_symptoms = [s for s in kb.symptoms if s in observed_metrics]
        unmatched_symptoms = [s for s in kb.symptoms if s not in observed_metrics]
        for s in matched_symptoms:
            supporting.append(f"Metric anomaly observed on '{s}'")
        for s in unmatched_symptoms:
            missing.append(f"Expected symptom metric '{s}' not anomalous or missing")

        # 2. Log keyword match
        matched_kw = [kw for kw in kb.log_keywords if kw.lower() in log_text]
        for kw in matched_kw:
            supporting.append(f"Log signature '{kw}' detected in error/warning logs")

        # 3. Component origin match
        comp_matches = [c for c in kb.primary_components if c in observed_components]
        for c in comp_matches:
            supporting.append(f"Affected component '{c}' matches pattern footprint")

        origin_bonus = 0.15 if first_abnormal_component in kb.primary_components else 0.0
        if first_abnormal_component and first_abnormal_component not in kb.primary_components and comp_matches:
            contradicting.append(
                f"First abnormal signal originated on '{first_abnormal_component}', whereas pattern centers on {kb.primary_components}"
            )

        symptom_ratio = len(matched_symptoms) / max(1, len(kb.symptoms))
        kw_ratio = len(matched_kw) / max(1, len(kb.log_keywords))
        comp_ratio = len(comp_matches) / max(1, len(kb.primary_components))

        raw_score = (0.45 * symptom_ratio) + (0.30 * kw_ratio) + (0.15 * comp_ratio) + origin_bonus
        raw_score += feedback_boosts.get(kb.cause_name, 0.0)
        score = round(max(0.05, min(0.96, raw_score)), 3)

        severity = "critical" if any(a["severity"] == "critical" for a in anomalies) else "high"
        hypotheses.append(
            {
                "cause_name": kb.cause_name,
                "category": kb.category,
                "score": score,
                "severity": severity,
                "supporting_evidence": supporting,
                "contradicting_evidence": contradicting,
                "missing_evidence": missing,
                "explanation": kb.explanation,
                "recommended_checks": kb.recommended_checks,
            }
        )

    hypotheses.sort(key=lambda h: h["score"], reverse=True)

    # Unknown failure discovery if top score is weak
    if not hypotheses or hypotheses[0]["score"] < 0.35:
        hypotheses.insert(
            0,
            {
                "cause_name": "Unknown / Novel Failure Pattern (Unmatched Signature)",
                "category": "Unknown Discovery",
                "score": 0.42 if anomalies else 0.2,
                "severity": "high",
                "supporting_evidence": [f"Anomalies detected on {sorted(observed_metrics)} without strong KB match"],
                "contradicting_evidence": [],
                "missing_evidence": ["No matching historical pattern in domain knowledge base"],
                "explanation": "Observed signal combination does not closely match known failure signatures; human triage recommended.",
                "recommended_checks": ["Review raw telemetry and recent configuration changes manually."],
            },
        )

    top_5 = hypotheses[:5]
    for idx, h in enumerate(top_5):
        h["rank"] = idx + 1
        if idx == 0:
            h["ranking_rationale"] = (
                f"Ranked #1 (heuristic score {h['score']}) with {len(h['supporting_evidence'])} supporting "
                f"and {len(h['contradicting_evidence'])} contradicting evidence items."
            )
        else:
            delta = round(top_5[0]["score"] - h["score"], 3)
            h["ranking_rationale"] = (
                f"Ranked #{idx + 1} (score {h['score']}, -{delta} below #1) due to fewer matched symptoms or log signatures."
            )

    return top_5
