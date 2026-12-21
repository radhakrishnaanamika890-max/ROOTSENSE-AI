from typing import Any, Dict, List


def validate_evidence_and_conflicts(
    anomalies: List[Dict[str, Any]],
    logs: List[Dict[str, Any]],
    events: List[Dict[str, Any]],
    reliability_score: float,
    reliability_warnings: List[str],
    hypotheses: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Verifies supporting evidence, detects conflicting agent/source observations,
    identifies missing data, and assigns evidence quality.
    """
    evidence_records: List[Dict[str, Any]] = []
    conflicts: List[Dict[str, Any]] = []

    for idx, a in enumerate(anomalies):
        evidence_records.append(
            {
                "evidence_code": f"EV-M-{idx + 1:03d}",
                "source_type": "metric",
                "component": a["component"],
                "summary": a["explanation"],
                "reliability_score": reliability_score,
                "is_contradictory": False,
                "timestamp": str(a["timestamp"]),
                "provenance": {"metric": a["metric_name"], "z_score": a["deviation_score"], "method": a["detection_method"]},
            }
        )

    for idx, lg in enumerate([l for l in logs if l.get("level") in ("WARN", "ERROR", "CRITICAL")]):
        evidence_records.append(
            {
                "evidence_code": f"EV-L-{idx + 1:03d}",
                "source_type": "log",
                "component": lg["component"],
                "summary": f"[{lg['level']}] {lg.get('error_code') or 'LOG'}: {lg['message']}",
                "reliability_score": 0.92,
                "is_contradictory": False,
                "timestamp": str(lg["timestamp"]),
                "provenance": {"error_code": lg.get("error_code"), "level": lg["level"]},
            }
        )

    for idx, ev in enumerate(events):
        evidence_records.append(
            {
                "evidence_code": f"EV-E-{idx + 1:03d}",
                "source_type": "event",
                "component": ev["component"],
                "summary": ev["title"],
                "reliability_score": 0.9,
                "is_contradictory": False,
                "timestamp": str(ev["timestamp"]),
                "provenance": {"event_type": ev.get("event_type")},
            }
        )

    # Conflict detection: check if logs point to one component while metric anomalies point to a disjoint component,
    # or if top two hypotheses have very close scores (< 0.12 gap)
    metric_comps = {a["component"] for a in anomalies}
    log_comps = {lg["component"] for lg in logs if lg.get("level") in ("ERROR", "CRITICAL")}
    if metric_comps and log_comps and not (metric_comps & log_comps):
        conflicts.append(
            {
                "type": "source_disagreement",
                "description": (
                    f"Metrics Agent flagged anomalies on {sorted(metric_comps)}, whereas Log Agent "
                    f"observed critical errors on disjoint components {sorted(log_comps)}."
                ),
                "severity": "medium",
            }
        )

    if len(hypotheses) >= 2 and abs(hypotheses[0]["score"] - hypotheses[1]["score"]) < 0.12:
        conflicts.append(
            {
                "type": "competing_hypotheses",
                "description": (
                    f"Top hypotheses '{hypotheses[0]['cause_name']}' ({hypotheses[0]['score']}) and "
                    f"'{hypotheses[1]['cause_name']}' ({hypotheses[1]['score']}) are closely ranked; "
                    "additional telemetry is needed to disambiguate."
                ),
                "severity": "medium",
            }
        )

    if reliability_warnings:
        conflicts.append(
            {
                "type": "data_reliability_warning",
                "description": "; ".join(reliability_warnings),
                "severity": "high" if reliability_score < 0.75 else "low",
            }
        )

    evidence_quality = (
        "high"
        if reliability_score >= 0.85 and len(evidence_records) >= 4 and not conflicts
        else ("moderate" if reliability_score >= 0.65 and len(evidence_records) >= 2 else "low")
    )

    missing_evidence = hypotheses[0].get("missing_evidence", []) if hypotheses else ["Insufficient telemetry"]

    return {
        "evidence_records": evidence_records,
        "conflicts": conflicts,
        "missing_evidence": missing_evidence,
        "evidence_quality": evidence_quality,
    }
