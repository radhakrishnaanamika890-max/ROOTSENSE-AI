import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional
from sqlalchemy.orm import Session

from app.agents.workflow import MultiAgentInvestigator
from app.core.ai_provider import get_ai_client
from app.domains.registry import domain_registry
from app.models.db_models import (
    AgentExecution,
    AgentFinding,
    Domain,
    EvidenceRecord,
    HistoricalIncident,
    Incident,
    InvestigationSession,
    LogEntry,
    Metric,
    Notification,
    RootCauseHypothesis,
)
from app.root_cause.engine import evaluate_root_cause_hypotheses
from app.simulation.engine import simulation_engine


def _next_incident_code(db: Session) -> str:
    count = db.query(Incident).count()
    return f"RS-{1042 + count}"


def _compute_fingerprint(domain_key: str, scenario_key: str, metric_names: List[str]) -> str:
    raw = f"{domain_key}:{scenario_key}:{','.join(sorted(set(metric_names)))}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def run_full_investigation(
    db: Session,
    domain_key: str,
    scenario_key: Optional[str] = None,
    title: Optional[str] = None,
    inject_missing: bool = False,
    inject_conflicting: bool = False,
    user_id: Optional[int] = None,
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> Dict[str, Any]:
    adapter = domain_registry.get(domain_key)
    if not adapter:
        raise ValueError(f"Unknown domain: {domain_key}")

    # Generate 4 ticks of telemetry for the scenario (or normal if none)
    chosen_scenario = scenario_key or (next(iter(adapter.scenarios.keys())) if adapter.scenarios else "normal")
    sim_result = simulation_engine.step_domain(
        db=db,
        domain_key=domain_key,
        scenario_override=chosen_scenario,
        ticks=4,
        inject_missing=inject_missing,
        inject_conflicting=inject_conflicting,
    )

    scenario_obj = adapter.scenarios.get(chosen_scenario)
    inc_title = title or (scenario_obj.name if scenario_obj else f"Operational Investigation in {adapter.name}")
    severity = scenario_obj.severity if scenario_obj else "medium"
    anom_metrics = [a["metric_name"] for a in sim_result["anomalies"]]
    fp = _compute_fingerprint(domain_key, chosen_scenario, anom_metrics)

    # Duplicate incident detection
    existing_dup = (
        db.query(Incident)
        .filter(Incident.domain_key == domain_key, Incident.fingerprint == fp, Incident.status != "resolved")
        .first()
    )

    incident = Incident(
        incident_code=_next_incident_code(db),
        user_id=user_id,
        domain_key=domain_key,
        title=inc_title,
        description=scenario_obj.description if scenario_obj else f"Automated investigation for {domain_key}",
        severity=severity,
        status="investigating",
        fingerprint=fp,
        tags=[domain_key, chosen_scenario] + (["duplicate-pattern"] if existing_dup else []),
        scenario_key=chosen_scenario,
        detected_at=datetime.now(timezone.utc),
    )
    db.add(incident)
    db.flush()

    session = InvestigationSession(
        session_code=f"INV-{uuid.uuid4().hex[:8].upper()}",
        incident_id=incident.id,
        domain_key=domain_key,
        status="running",
    )
    db.add(session)
    db.commit()
    db.refresh(incident)
    db.refresh(session)

    # Update domain status
    dom_row = db.query(Domain).filter(Domain.key == domain_key).first()
    if dom_row:
        dom_row.status = "critical" if severity == "critical" else "degraded"
        db.commit()

    investigator = MultiAgentInvestigator(db=db, adapter=adapter, progress_cb=progress_cb)
    investigator.run(
        incident=incident,
        session=session,
        metrics=sim_result["metrics"],
        logs=sim_result["logs"],
        events=sim_result["events"],
    )

    # Store in historical memory if high confidence
    if session.confidence_score >= 0.55 and incident.probable_root_cause:
        hist_code = f"HIST-{incident.incident_code}"
        if not db.query(HistoricalIncident).filter(HistoricalIncident.incident_code == hist_code).first():
            db.add(
                HistoricalIncident(
                    incident_code=hist_code,
                    domain_key=domain_key,
                    title=incident.title,
                    symptoms=sorted(set(anom_metrics)),
                    root_cause=incident.probable_root_cause,
                    evidence_summary=[e["explanation"] for e in sim_result["anomalies"][:4]],
                    affected_components=incident.affected_components or [],
                    resolution_notes="Recorded automatically from completed Level-1 Read-Only investigation.",
                    human_verified=False,
                )
            )

    db.add(
        Notification(
            title=f"Investigation Complete: {incident.incident_code}",
            message=f"{incident.title} — Probable cause: {incident.probable_root_cause} ({round(session.confidence_score * 100, 1)}% confidence)",
            severity="critical" if severity == "critical" else "warning",
            domain_key=domain_key,
        )
    )
    db.commit()

    return get_investigation_detail(db, incident.id)


def get_investigation_detail(db: Session, incident_id: int) -> Dict[str, Any]:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise ValueError("Incident not found")
    adapter = domain_registry.get(incident.domain_key)
    session = (
        db.query(InvestigationSession)
        .filter(InvestigationSession.incident_id == incident.id)
        .order_by(InvestigationSession.id.desc())
        .first()
    )
    if not session:
        return {"incident": _serialize_incident(incident), "session": None}

    executions = (
        db.query(AgentExecution)
        .filter(AgentExecution.session_id == session.id)
        .order_by(AgentExecution.agent_order.asc())
        .all()
    )
    findings = db.query(AgentFinding).filter(AgentFinding.session_id == session.id).all()
    hypotheses = (
        db.query(RootCauseHypothesis)
        .filter(RootCauseHypothesis.session_id == session.id)
        .order_by(RootCauseHypothesis.rank.asc())
        .all()
    )
    evidence = db.query(EvidenceRecord).filter(EvidenceRecord.session_id == session.id).all()

    return {
        "incident": _serialize_incident(incident),
        "domain_name": adapter.name if adapter else incident.domain_key,
        "session": {
            "id": session.id,
            "session_code": session.session_code,
            "status": session.status,
            "completeness_score": session.completeness_score,
            "confidence_score": session.confidence_score,
            "uncertainty_level": session.uncertainty_level,
            "ai_provider": session.ai_provider,
            "total_duration_ms": session.total_duration_ms,
            "total_tokens": session.total_tokens,
            "timeline": session.timeline or [],
            "blast_radius": session.blast_radius or {},
            "confidence_breakdown": session.confidence_breakdown or {},
            "confidence_history": session.confidence_history or [],
            "conflicts": session.conflicts or [],
            "missing_evidence": session.missing_evidence or [],
            "reliability_warnings": session.reliability_warnings or [],
            "symptom_clusters": session.symptom_clusters or [],
            "silent_failures": session.silent_failures or [],
            "ten_questions": session.ten_questions or {},
            "limitations": session.limitations or [],
            "next_steps": session.next_steps or [],
            "executive_summary": session.executive_summary,
            "beginner_explanation": session.beginner_explanation,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
        },
        "agent_executions": [
            {
                "id": e.id,
                "agent_name": e.agent_name,
                "agent_order": e.agent_order,
                "task": e.task,
                "status": e.status,
                "input_summary": e.input_summary,
                "output_summary": e.output_summary,
                "duration_ms": e.duration_ms,
                "tokens_used": e.tokens_used,
            }
            for e in executions
        ],
        "findings": [
            {
                "id": f.id,
                "agent_name": f.agent_name,
                "category": f.category,
                "title": f.title,
                "details": f.details,
                "confidence": f.confidence,
                "evidence_refs": f.evidence_refs or [],
            }
            for f in findings
        ],
        "hypotheses": [
            {
                "id": h.id,
                "rank": h.rank,
                "cause_name": h.cause_name,
                "score": h.score,
                "severity": h.severity,
                "supporting_evidence": h.supporting_evidence or [],
                "contradicting_evidence": h.contradicting_evidence or [],
                "missing_evidence": h.missing_evidence or [],
                "explanation": h.explanation,
                "ranking_rationale": h.ranking_rationale,
            }
            for h in hypotheses
        ],
        "evidence": [
            {
                "id": ev.id,
                "evidence_code": ev.evidence_code,
                "source_type": ev.source_type,
                "component": ev.component,
                "summary": ev.summary,
                "reliability_score": ev.reliability_score,
                "is_contradictory": ev.is_contradictory,
                "timestamp": ev.timestamp.isoformat() if ev.timestamp else None,
                "provenance": ev.provenance or {},
            }
            for ev in evidence
        ],
    }


def _serialize_incident(inc: Incident) -> Dict[str, Any]:
    return {
        "id": inc.id,
        "incident_code": inc.incident_code,
        "user_id": inc.user_id,
        "domain_key": inc.domain_key,
        "title": inc.title,
        "description": inc.description,
        "severity": inc.severity,
        "status": inc.status,
        "fingerprint": inc.fingerprint,
        "tags": inc.tags or [],
        "probable_root_cause": inc.probable_root_cause,
        "confidence_score": inc.confidence_score,
        "data_reliability_score": inc.data_reliability_score,
        "priority_score": inc.priority_score,
        "affected_components": inc.affected_components or [],
        "scenario_key": inc.scenario_key,
        "detected_at": inc.detected_at.isoformat() if inc.detected_at else None,
        "resolved_at": inc.resolved_at.isoformat() if inc.resolved_at else None,
    }


def run_what_if_analysis(db: Session, incident_id: int, excluded_metric: str) -> Dict[str, Any]:
    """
    Counterfactual scenario comparison: removes anomalies on `excluded_metric`
    and re-ranks root cause hypotheses to show how the diagnosis would shift.
    """
    detail = get_investigation_detail(db, incident_id)
    inc = detail["incident"]
    adapter = domain_registry.get(inc["domain_key"])
    if not adapter:
        raise ValueError("Unknown domain")

    ev_list = detail.get("evidence", [])
    remaining_anomalies = []
    for ev in ev_list:
        if ev["source_type"] == "metric":
            metric_name = ev["provenance"].get("metric")
            if metric_name != excluded_metric:
                remaining_anomalies.append(
                    {
                        "metric_name": metric_name,
                        "component": ev["component"],
                        "severity": "high",
                    }
                )

    logs = [
        {"component": ev["component"], "level": ev["provenance"].get("level", "ERROR"), "message": ev["summary"], "error_code": ev["provenance"].get("error_code", "")}
        for ev in ev_list
        if ev["source_type"] == "log"
    ]
    new_hyps = evaluate_root_cause_hypotheses(adapter, remaining_anomalies, logs, None)
    orig_top = detail["hypotheses"][0] if detail.get("hypotheses") else {}
    new_top = new_hyps[0] if new_hyps else {}

    return {
        "incident_code": inc["incident_code"],
        "counterfactual_assumption": f"What if '{excluded_metric}' had remained normal?",
        "is_hypothetical": True,
        "disclaimer": "Counterfactual simulation only — NOT a proven causal conclusion.",
        "original_top_cause": orig_top.get("cause_name"),
        "original_score": orig_top.get("score"),
        "counterfactual_top_cause": new_top.get("cause_name"),
        "counterfactual_score": new_top.get("score"),
        "cause_changed": orig_top.get("cause_name") != new_top.get("cause_name"),
        "counterfactual_hypotheses": new_hyps[:3],
    }


def answer_natural_language_question(db: Session, incident_id: int, question: str) -> Dict[str, Any]:
    """
    Conversational investigation Q&A grounded strictly in persisted incident evidence.
    """
    detail = get_investigation_detail(db, incident_id)
    inc = detail["incident"]
    sess = detail.get("session") or {}
    hyps = detail.get("hypotheses", [])
    ev = detail.get("evidence", [])
    br = sess.get("blast_radius", {})
    tl = sess.get("timeline", [])
    q_low = question.lower()

    def _det_answer() -> str:
        if "first" in q_low or "when" in q_low or "begin" in q_low:
            first = tl[0] if tl else None
            if first:
                return f"The first abnormal signal was detected on **{first['component']}** at {first['timestamp']}: {first['title']} — {first['details']}."
            return "No timeline events are recorded for this incident."
        if "blast" in q_low or "affect" in q_low or "impact" in q_low:
            return (
                f"Blast radius is **{br.get('blast_radius_pct', 0)}%** ({br.get('estimated_operational_impact', 'N/A')}). "
                f"Directly affected: {', '.join(br.get('directly_affected', [])) or 'none'}. "
                f"Indirectly affected: {', '.join(br.get('indirectly_affected', [])) or 'none'}."
            )
        if "confidence" in q_low or "reliable" in q_low or "low" in q_low:
            bd = sess.get("confidence_breakdown", {})
            return (
                f"Diagnosis confidence is **{round(sess.get('confidence_score', 0) * 100, 1)}%** "
                f"({sess.get('uncertainty_level', 'moderate')} uncertainty). "
                f"Reliability={bd.get('data_source_reliability')}, Completeness={bd.get('evidence_completeness')}, "
                f"Missing penalty={bd.get('missing_evidence_penalty')}, Conflict penalty={bd.get('contradictory_evidence_penalty')}."
            )
        if "evidence" in q_low or "support" in q_low:
            top_ev = [f"[{e['evidence_code']}] {e['summary']}" for e in ev[:5]]
            return "Supporting evidence from telemetry & logs:\n- " + ("\n- ".join(top_ev) if top_ev else "None recorded.")
        if "similar" in q_low or "history" in q_low or "previous" in q_low:
            hist = db.query(HistoricalIncident).filter(HistoricalIncident.domain_key == inc["domain_key"]).limit(3).all()
            if not hist:
                return "No similar historical incidents found in memory for this domain."
            return "Similar historical incidents:\n- " + "\n- ".join(f"{h.incident_code}: {h.title} (Cause: {h.root_cause})" for h in hist)
        if "missing" in q_low or "additional" in q_low or "next" in q_low:
            missing = sess.get("missing_evidence", [])
            steps = sess.get("next_steps", [])
            return f"Missing evidence: {', '.join(missing) or 'None'}. Recommended human checks: {'; '.join(steps)}."

        top = hyps[0] if hyps else {}
        return (
            f"For **{inc['incident_code']} ({inc['title']})**, the top probable root cause is "
            f"**{inc['probable_root_cause']}** (heuristic score {top.get('score', 'N/A')}, "
            f"confidence {round(sess.get('confidence_score', 0) * 100, 1)}%). "
            f"Summary: {sess.get('executive_summary', '')}"
        )

    ai_client = get_ai_client()
    context_str = (
        f"Incident: {inc['incident_code']} - {inc['title']}. Root cause: {inc['probable_root_cause']}. "
        f"Confidence: {sess.get('confidence_score')}. Blast radius: {br.get('directly_affected')}. "
        f"Evidence: {[e['summary'] for e in ev[:6]]}"
    )
    resp = ai_client.reason(
        system_prompt="You are ROOTSENSE AI. Answer the investigator's question using ONLY the provided evidence. Never fabricate data.",
        user_prompt=f"Context: {context_str}\nQuestion: {question}",
        deterministic_fallback_fn=_det_answer,
        expect_json=False,
    )

    return {
        "incident_code": inc["incident_code"],
        "question": question,
        "answer": resp.content,
        "provider_used": resp.provider_used,
        "evidence_citations": [e["evidence_code"] for e in ev[:5]],
    }
