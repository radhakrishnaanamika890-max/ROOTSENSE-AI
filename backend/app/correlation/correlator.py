from typing import Any, Dict, List


def build_causal_timeline(
    anomalies: List[Dict[str, Any]],
    logs: List[Dict[str, Any]],
    events: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Orders abnormal signals, error logs, and operational events chronologically
    to identify the first abnormal signal and construct a causal timeline.
    """
    timeline: List[Dict[str, Any]] = []

    for a in anomalies:
        timeline.append(
            {
                "timestamp": str(a["timestamp"]),
                "stage": "anomaly",
                "component": a["component"],
                "title": f"Anomaly: {a['metric_name']} ({a['severity']})",
                "details": a["explanation"],
                "severity": a["severity"],
            }
        )

    for lg in logs:
        if lg.get("level") in ("WARN", "ERROR", "CRITICAL"):
            timeline.append(
                {
                    "timestamp": str(lg["timestamp"]),
                    "stage": "log_error",
                    "component": lg["component"],
                    "title": f"Log [{lg['level']}]: {lg.get('error_code') or 'ERR'}",
                    "details": lg["message"],
                    "severity": "high" if lg["level"] in ("ERROR", "CRITICAL") else "medium",
                }
            )

    for ev in events:
        timeline.append(
            {
                "timestamp": str(ev["timestamp"]),
                "stage": "event",
                "component": ev["component"],
                "title": ev["title"],
                "details": f"Event type: {ev.get('event_type', 'alert')}",
                "severity": "high",
            }
        )

    timeline.sort(key=lambda x: x["timestamp"])
    first_signal = timeline[0] if timeline else None

    # Symptom clustering by component
    clusters: Dict[str, List[str]] = {}
    for a in anomalies:
        clusters.setdefault(a["component"], []).append(a["metric_name"])

    symptom_clusters = [
        {"component": comp, "metrics": sorted(set(m_list)), "signal_count": len(m_list)}
        for comp, m_list in clusters.items()
    ]

    return {
        "first_abnormal_signal": first_signal,
        "timeline": timeline[:40],
        "symptom_clusters": symptom_clusters,
    }


def detect_cross_domain_correlations(
    active_anomalies_by_domain: Dict[str, List[Dict[str, Any]]],
) -> List[Dict[str, Any]]:
    """
    Identifies potential cross-domain relationships (e.g., Energy -> Manufacturing / IT).
    Explicitly states that simultaneous timestamps indicate correlation, NOT proven causation.
    """
    correlations: List[Dict[str, Any]] = []
    domains = set(active_anomalies_by_domain.keys())

    known_links = [
        (
            "energy",
            "manufacturing",
            "Power supply fluctuations or transformer thermal spikes in Energy & Utilities can precede equipment power anomalies or downtime in Manufacturing.",
        ),
        (
            "energy",
            "it_operations",
            "Substation voltage fluctuations or grid load imbalances may correlate with data center network/server degradation.",
        ),
        (
            "it_operations",
            "banking",
            "Core network packet loss or database saturation in IT Operations can degrade Banking payment gateway latency and transaction success rates.",
        ),
        (
            "telecom",
            "smart_cities",
            "Backhaul congestion in Telecom can disrupt Smart Cities traffic signal controller synchronization.",
        ),
        (
            "water",
            "manufacturing",
            "Pipeline pressure drops in Water Management may impact industrial cooling loops in Manufacturing.",
        ),
    ]

    for src, tgt, rationale in known_links:
        src_anoms = active_anomalies_by_domain.get(src, [])
        tgt_anoms = active_anomalies_by_domain.get(tgt, [])
        if src_anoms and tgt_anoms:
            correlations.append(
                {
                    "source_domain": src,
                    "target_domain": tgt,
                    "correlation_strength": round(min(0.92, 0.55 + 0.08 * (len(src_anoms) + len(tgt_anoms))), 2),
                    "source_signals": [a["metric_name"] for a in src_anoms[:3]],
                    "target_signals": [a["metric_name"] for a in tgt_anoms[:3]],
                    "rationale": rationale,
                    "causation_disclaimer": "Correlation observed across simultaneous/overlapping time windows; NOT proven causation without physical/topological verification.",
                }
            )

    return correlations
