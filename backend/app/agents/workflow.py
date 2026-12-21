import operator
import time
from datetime import datetime, timezone
from typing import Annotated, Any, Callable, Dict, List, Optional, TypedDict
from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agents.schemas import (
    AgentExecutionRecord,
    AnomalyDetectionOutput,
    DependencyAnalysisOutput,
    LogInvestigationOutput,
    MetricsInvestigationOutput,
    ObservationOutput,
    TemporalCorrelationOutput,
    TraceableFinding,
)
from app.confidence.evaluator import evaluate_confidence
from app.core.ai_provider import get_ai_client
from app.correlation.correlator import build_causal_timeline
from app.dependency.analyzer import analyze_dependencies_and_blast_radius
from app.detection.detector import detect_anomalies_for_metrics, detect_silent_failures, evaluate_data_reliability
from app.domains.base import DomainAdapter
from app.evidence.validator import validate_evidence_and_conflicts
from app.models.db_models import (
    AgentExecution,
    AgentFinding,
    EvidenceRecord,
    HistoricalIncident,
    HumanFeedback,
    Incident,
    InvestigationSession,
    RootCauseHypothesis,
)
from app.root_cause.engine import evaluate_root_cause_hypotheses


class InvestigationState(TypedDict, total=False):
    domain_key: str
    incident_id: int
    session_id: int
    metrics: List[Dict[str, Any]]
    logs: List[Dict[str, Any]]
    events: List[Dict[str, Any]]
    reliability_score: float
    reliability_warnings: List[str]
    silent_failures: List[Dict[str, Any]]
    anomalies: List[Dict[str, Any]]
    log_findings: Dict[str, Any]
    metric_findings: Dict[str, Any]
    dependency_findings: Dict[str, Any]
    timeline_data: Dict[str, Any]
    hypotheses: List[Dict[str, Any]]
    validation_data: Dict[str, Any]
    blast_radius: Dict[str, Any]
    confidence_data: Dict[str, Any]
    historical_matches: List[Dict[str, Any]]
    executive_summary: str
    beginner_explanation: str
    ten_questions: Dict[str, str]
    next_steps: List[str]
    limitations: List[str]
    completeness_score: float
    review_status: str
    review_retry_count: int
    # Parallel-safe reducer fields
    agent_executions: Annotated[List[Dict[str, Any]], operator.add]
    findings: Annotated[List[Dict[str, Any]], operator.add]
    confidence_history: Annotated[List[Dict[str, Any]], operator.add]
    agent_errors: Annotated[List[Dict[str, Any]], operator.add]
    total_tokens: Annotated[int, operator.add]


class MultiAgentInvestigator:
    """
    LangGraph state-machine orchestrating 13 specialized read-only investigation agents
    with parallel fan-out/fan-in branches, Pydantic-validated structured outputs,
    per-agent failure handling, and full evidence traceability.
    """

    def __init__(
        self,
        db: Session,
        adapter: DomainAdapter,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> None:
        self.db = db
        self.adapter = adapter
        self.progress_cb = progress_cb
        self.ai_client = get_ai_client()

    def _emit(self, event: Dict[str, Any]) -> None:
        if self.progress_cb:
            try:
                self.progress_cb(event)
            except Exception:
                pass

    def _execute_agent(
        self,
        state: InvestigationState,
        order: int,
        agent_name: str,
        task: str,
        input_summary: Dict[str, Any],
        fn: Callable[[], Dict[str, Any]],
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        try:
            res = fn()
            dur = round((time.perf_counter() - t0) * 1000, 2)
            tokens = int(res.pop("_tokens", 0))
            output_summary = res.pop("_summary", "")
            structured_output = res.pop("_structured", {})
            finding_spec = res.pop("_finding", None)

            rec = AgentExecutionRecord(
                agent_name=agent_name,
                agent_order=order,
                task=task,
                status="completed",
                input_summary=input_summary,
                structured_output=structured_output,
                output_summary=output_summary,
                duration_ms=dur,
                tokens_used=tokens,
            )

            updates: Dict[str, Any] = {
                **res,
                "agent_executions": [rec.model_dump(exclude={"structured_output", "error_message"})],
                "total_tokens": tokens,
            }
            if finding_spec:
                tf = TraceableFinding(agent_name=agent_name, **finding_spec)
                updates["findings"] = [tf.model_dump()]

            self._emit(
                {
                    "type": "agent_update",
                    "session_id": state.get("session_id"),
                    "domain_key": self.adapter.key,
                    "agent_order": order,
                    "agent_name": agent_name,
                    "status": "completed",
                    "task": task,
                    "output_summary": output_summary,
                    "duration_ms": dur,
                }
            )
            return updates
        except Exception as exc:
            dur = round((time.perf_counter() - t0) * 1000, 2)
            err_msg = str(exc)
            rec = AgentExecutionRecord(
                agent_name=agent_name,
                agent_order=order,
                task=task,
                status="failed",
                input_summary=input_summary,
                output_summary=f"Agent failed safely: {err_msg}",
                duration_ms=dur,
                tokens_used=0,
                error_message=err_msg,
            )
            self._emit(
                {
                    "type": "agent_update",
                    "session_id": state.get("session_id"),
                    "domain_key": self.adapter.key,
                    "agent_order": order,
                    "agent_name": agent_name,
                    "status": "failed",
                    "task": task,
                    "output_summary": rec.output_summary,
                    "duration_ms": dur,
                }
            )
            return {
                "agent_executions": [rec.model_dump(exclude={"structured_output", "error_message"})],
                "agent_errors": [{"agent_name": agent_name, "error": err_msg}],
            }

    # ---------- 13 Specialized Agents ----------
    def _node_observation(self, state: InvestigationState) -> Dict[str, Any]:
        metrics = state.get("metrics", [])
        logs = state.get("logs", [])
        events = state.get("events", [])

        def _run():
            rel_score, rel_warnings = evaluate_data_reliability(self.adapter, metrics, logs)
            silent = detect_silent_failures(self.adapter, metrics)
            out = ObservationOutput(
                metrics_count=len(metrics),
                logs_count=len(logs),
                events_count=len(events),
                reliability_score=rel_score,
                reliability_warnings=rel_warnings,
                silent_failures_count=len(silent),
            )
            summary = (
                f"Validated {out.metrics_count} metrics, {out.logs_count} logs, {out.events_count} events. "
                f"Reliability: {round(rel_score * 100, 1)}%. Silent failures: {out.silent_failures_count}."
            )
            refs = sorted({f"metric:{m['name']}" for m in metrics[:5]})
            return {
                "reliability_score": rel_score,
                "reliability_warnings": rel_warnings,
                "silent_failures": silent,
                "_structured": out.model_dump(),
                "_summary": summary,
                "_finding": {
                    "category": "observation",
                    "title": "Telemetry Ingestion & Reliability Check",
                    "details": summary,
                    "confidence": rel_score,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 1, "Observation Agent", "Ingest & validate multi-source telemetry",
            {"metrics": len(metrics), "logs": len(logs), "events": len(events)}, _run
        )

    def _node_anomaly_detection(self, state: InvestigationState) -> Dict[str, Any]:
        metrics = state.get("metrics", [])

        def _run():
            anomalies = detect_anomalies_for_metrics(self.adapter, metrics)
            crit = sum(1 for a in anomalies if a["severity"] == "critical")
            out = AnomalyDetectionOutput(
                anomalies_count=len(anomalies),
                critical_count=crit,
                affected_metrics=sorted({a["metric_name"] for a in anomalies}),
                methods_used=sorted({a["detection_method"] for a in anomalies}),
            )
            summary = f"Detected {len(anomalies)} anomalies ({crit} critical) via threshold + Z-score + Isolation Forest."
            refs = [f"anomaly:{a['metric_name']}@{a['component']}" for a in anomalies[:6]]
            return {
                "anomalies": anomalies,
                "_structured": out.model_dump(),
                "_summary": summary,
                "_finding": {
                    "category": "anomaly",
                    "title": "Anomaly Detection Summary",
                    "details": summary,
                    "confidence": 0.9 if anomalies else 0.6,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 2, "Anomaly Detection Agent", "Detect statistical & threshold deviations",
            {"metrics_evaluated": len(metrics)}, _run
        )

    # Parallel Branch 1A: Log Investigation
    def _node_log_investigation(self, state: InvestigationState) -> Dict[str, Any]:
        logs = state.get("logs", [])

        def _run():
            err_logs = [l for l in logs if l.get("level") in ("ERROR", "CRITICAL")]
            warn_logs = [l for l in logs if l.get("level") == "WARN"]
            error_codes = sorted({l.get("error_code") for l in err_logs + warn_logs if l.get("error_code")})
            affected = sorted({l["component"] for l in err_logs + warn_logs})
            out = LogInvestigationOutput(
                error_count=len(err_logs),
                warn_count=len(warn_logs),
                error_codes=error_codes,
                affected_components=affected,
            )
            summary = f"Found {len(err_logs)} ERROR/CRITICAL and {len(warn_logs)} WARN logs. Codes: {', '.join(error_codes) or 'none'}."
            refs = [f"log:{c}" for c in error_codes[:6]]
            return {
                "log_findings": out.model_dump(),
                "_structured": out.model_dump(),
                "_summary": summary,
                "_finding": {
                    "category": "logs",
                    "title": "Log Error Cluster Analysis",
                    "details": summary,
                    "confidence": 0.88 if err_logs else 0.55,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 3, "Log Investigation Agent", "Cluster error patterns & extract failure codes",
            {"logs_scanned": len(logs)}, _run
        )

    # Parallel Branch 1B: Metrics Investigation
    def _node_metrics_investigation(self, state: InvestigationState) -> Dict[str, Any]:
        anomalies = state.get("anomalies", [])

        def _run():
            sorted_a = sorted(anomalies, key=lambda x: x["deviation_score"], reverse=True)
            top_metrics = [f"{a['metric_name']} (z={a['deviation_score']})" for a in sorted_a[:4]]
            out = MetricsInvestigationOutput(deviations_count=len(anomalies), top_deviations=top_metrics)
            summary = f"Correlated {len(anomalies)} metric deviations. Top: {', '.join(top_metrics) or 'none'}."
            refs = [f"metric:{a['metric_name']}" for a in sorted_a[:4]]
            return {
                "metric_findings": {"top_deviations": top_metrics, "count": len(anomalies)},
                "_structured": out.model_dump(),
                "_summary": summary,
                "_finding": {
                    "category": "metrics",
                    "title": "Metric Baseline Deviation",
                    "details": summary,
                    "confidence": 0.87,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 4, "Metrics Investigation Agent", "Compare metrics against historical baselines",
            {"anomalies": len(anomalies)}, _run
        )

    # Parallel Branch 1C: Dependency Analysis
    def _node_dependency_analysis(self, state: InvestigationState) -> Dict[str, Any]:
        anomalies = state.get("anomalies", [])

        def _run():
            abnormal_comps = sorted({a["component"] for a in anomalies})
            origin = abnormal_comps[0] if abnormal_comps else (self.adapter.components[0] if self.adapter.components else "")
            dep_data = analyze_dependencies_and_blast_radius(self.adapter, abnormal_comps, origin)
            out = DependencyAnalysisOutput(
                nodes_count=len(dep_data["graph"]["nodes"]),
                edges_count=len(dep_data["graph"]["edges"]),
                cascading_paths_count=len(dep_data["cascading_paths"]),
                origin_component=origin,
            )
            summary = f"Mapped {out.nodes_count} components & {out.edges_count} dependencies. Cascading paths: {out.cascading_paths_count}."
            refs = [f"component:{c}" for c in abnormal_comps[:5]]
            return {
                "dependency_findings": dep_data,
                "_structured": out.model_dump(),
                "_summary": summary,
                "_finding": {
                    "category": "dependency",
                    "title": "Dependency Topology Mapping",
                    "details": summary,
                    "confidence": 0.9,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 5, "Dependency Analysis Agent", "Trace upstream/downstream dependency paths",
            {"abnormal_components": sorted({a["component"] for a in anomalies})}, _run
        )

    # Fan-in: Temporal Correlation
    def _node_temporal_correlation(self, state: InvestigationState) -> Dict[str, Any]:
        anomalies = state.get("anomalies", [])
        logs = state.get("logs", [])
        events = state.get("events", [])

        def _run():
            tl = build_causal_timeline(anomalies, logs, events)
            first = tl.get("first_abnormal_signal")
            first_comp = first["component"] if first else None
            first_desc = f"{first['component']} ({first['title']})" if first else "undetermined"
            out = TemporalCorrelationOutput(
                timeline_events_count=len(tl["timeline"]),
                first_abnormal_component=first_comp,
                symptom_clusters_count=len(tl["symptom_clusters"]),
            )
            summary = f"Constructed {out.timeline_events_count}-event timeline. First abnormal signal: {first_desc}."
            refs = [f"timeline:{t['component']}:{t['stage']}" for t in tl["timeline"][:4]]
            return {
                "timeline_data": tl,
                "_structured": out.model_dump(),
                "_summary": summary,
                "_finding": {
                    "category": "temporal",
                    "title": "First Abnormal Signal Identified",
                    "details": summary,
                    "confidence": 0.86,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 6, "Temporal Correlation Agent", "Order signals chronologically & find origin",
            {"anomalies": len(anomalies), "logs": len(logs), "events": len(events)}, _run
        )

    def _node_root_cause(self, state: InvestigationState) -> Dict[str, Any]:
        first = state.get("timeline_data", {}).get("first_abnormal_signal")
        first_comp = first["component"] if first else None
        anomalies = state.get("anomalies", [])
        logs = state.get("logs", [])

        def _run():
            feedback_boosts: Dict[str, float] = {}
            fb_rows = (
                self.db.query(HumanFeedback, Incident)
                .join(Incident, HumanFeedback.incident_id == Incident.id)
                .filter(Incident.domain_key == self.adapter.key)
                .all()
            )
            for fb, inc in fb_rows:
                if fb.verdict == "correct" and inc.probable_root_cause:
                    feedback_boosts[inc.probable_root_cause] = min(0.12, feedback_boosts.get(inc.probable_root_cause, 0.0) + 0.04)
                elif fb.verdict == "incorrect" and inc.probable_root_cause:
                    feedback_boosts[inc.probable_root_cause] = max(-0.15, feedback_boosts.get(inc.probable_root_cause, 0.0) - 0.05)

            hypotheses = evaluate_root_cause_hypotheses(self.adapter, anomalies, logs, first_comp, feedback_boosts)
            top = hypotheses[0] if hypotheses else {"cause_name": "Undetermined", "score": 0.0, "explanation": ""}
            summary = f"Ranked {len(hypotheses)} hypotheses. #1: {top['cause_name']} (score={top['score']})."
            refs = top.get("supporting_evidence", [])[:4]
            return {
                "hypotheses": hypotheses,
                "confidence_history": [{"stage": "Root Cause Ranking", "score": top["score"]}],
                "_structured": {"top_cause": top["cause_name"], "top_score": top["score"], "count": len(hypotheses)},
                "_summary": summary,
                "_finding": {
                    "category": "root_cause",
                    "title": f"Primary Hypothesis: {top['cause_name']}",
                    "details": top.get("explanation", summary),
                    "confidence": top["score"],
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 7, "Root Cause Investigation Agent", "Generate & rank root cause hypotheses",
            {"kb_patterns": len(self.adapter.knowledge_base), "first_component": first_comp}, _run
        )

    def _node_evidence_validation(self, state: InvestigationState) -> Dict[str, Any]:
        anomalies = state.get("anomalies", [])
        logs = state.get("logs", [])
        events = state.get("events", [])
        hypotheses = state.get("hypotheses", [])

        def _run():
            val = validate_evidence_and_conflicts(
                anomalies, logs, events,
                state.get("reliability_score", 1.0),
                state.get("reliability_warnings", []),
                hypotheses,
            )
            summary = (
                f"Validated {len(val['evidence_records'])} evidence items (quality={val['evidence_quality']}). "
                f"Detected {len(val['conflicts'])} conflict(s)."
            )
            refs = [e["evidence_code"] for e in val["evidence_records"][:6]]
            return {
                "validation_data": val,
                "_structured": {"evidence_count": len(val["evidence_records"]), "quality": val["evidence_quality"], "conflicts": len(val["conflicts"])},
                "_summary": summary,
                "_finding": {
                    "category": "validation",
                    "title": "Evidence Quality & Conflict Check",
                    "details": summary,
                    "confidence": 0.9,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 8, "Evidence Validation Agent", "Verify provenance & detect conflicting evidence",
            {"hypotheses": len(hypotheses)}, _run
        )

    # Parallel Branch 2A: Impact Analysis
    def _node_impact_analysis(self, state: InvestigationState) -> Dict[str, Any]:
        anomalies = state.get("anomalies", [])
        first = state.get("timeline_data", {}).get("first_abnormal_signal")

        def _run():
            abnormal_comps = sorted({a["component"] for a in anomalies})
            origin = first["component"] if first else (abnormal_comps[0] if abnormal_comps else self.adapter.components[0])
            blast = analyze_dependencies_and_blast_radius(self.adapter, abnormal_comps, origin)
            summary = (
                f"Blast radius: {blast['blast_radius_pct']}% of components "
                f"({len(blast['directly_affected'])} direct, {len(blast['indirectly_affected'])} indirect). "
                f"Impact: {blast['estimated_operational_impact']}."
            )
            refs = [f"component:{c}" for c in blast["directly_affected"][:5]]
            return {
                "blast_radius": blast,
                "_structured": {"blast_radius_pct": blast["blast_radius_pct"], "direct": len(blast["directly_affected"])},
                "_summary": summary,
                "_finding": {
                    "category": "impact",
                    "title": "Blast Radius Assessment",
                    "details": summary,
                    "confidence": 0.89,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 9, "Impact Analysis Agent", "Calculate blast radius & operational impact",
            {"anomalies": len(anomalies)}, _run
        )

    # Parallel Branch 2B: Historical Memory
    def _node_historical_memory(self, state: InvestigationState) -> Dict[str, Any]:
        obs_metrics = {a["metric_name"] for a in state.get("anomalies", [])}

        def _run():
            past = (
                self.db.query(HistoricalIncident)
                .filter(HistoricalIncident.domain_key == self.adapter.key)
                .all()
            )
            matches: List[Dict[str, Any]] = []
            for h in past:
                sym_set = set(h.symptoms or [])
                overlap = len(obs_metrics & sym_set)
                sim = round(overlap / max(1, len(obs_metrics | sym_set)), 2) if (obs_metrics or sym_set) else 0.0
                if sim > 0.0:
                    matches.append(
                        {
                            "incident_code": h.incident_code,
                            "title": h.title,
                            "root_cause": h.root_cause,
                            "similarity": sim,
                            "resolution_notes": h.resolution_notes,
                        }
                    )
            matches.sort(key=lambda x: x["similarity"], reverse=True)
            top_m = matches[:3]
            summary = f"Retrieved {len(top_m)} similar historical incident(s) from memory."
            refs = [f"history:{m['incident_code']}" for m in top_m]
            return {
                "historical_matches": top_m,
                "_structured": {"matches_found": len(top_m)},
                "_summary": summary,
                "_finding": {
                    "category": "memory",
                    "title": "Historical Incident Similarity",
                    "details": summary,
                    "confidence": 0.85,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 10, "Historical Memory Agent", "Match symptoms against past incident memory",
            {"observed_metrics": sorted(obs_metrics)}, _run
        )

    # Fan-in: Confidence Evaluation
    def _node_confidence_evaluation(self, state: InvestigationState) -> Dict[str, Any]:
        val = state.get("validation_data", {})
        hyps = state.get("hypotheses", [])
        hist = state.get("historical_matches", [])

        def _run():
            top_score = hyps[0]["score"] if hyps else 0.3
            conf = evaluate_confidence(
                evidence_count=len(val.get("evidence_records", [])),
                reliability_score=state.get("reliability_score", 1.0),
                conflicts=val.get("conflicts", []),
                missing_evidence=val.get("missing_evidence", []),
                top_hypothesis_score=top_score,
                historical_matches_count=len(hist),
            )
            refs = [e["evidence_code"] for e in val.get("evidence_records", [])[:4]]
            return {
                "confidence_data": conf,
                "confidence_history": [{"stage": "Validated Confidence", "score": conf["confidence_score"]}],
                "_structured": conf["breakdown"],
                "_summary": conf["explanation"],
                "_finding": {
                    "category": "confidence",
                    "title": f"Diagnosis Confidence: {round(conf['confidence_score'] * 100, 1)}%",
                    "details": conf["explanation"],
                    "confidence": conf["confidence_score"],
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 11, "Confidence Evaluation Agent", "Calibrate explainable diagnosis confidence",
            {"evidence_count": len(val.get("evidence_records", []))}, _run
        )

    def _node_report_generation(self, state: InvestigationState) -> Dict[str, Any]:
        hyps = state.get("hypotheses", [])
        top = hyps[0] if hyps else {"cause_name": "Undetermined", "recommended_checks": [], "explanation": ""}
        blast = state.get("blast_radius", {})
        conf = state.get("confidence_data", {})
        val_ev = state.get("validation_data", {}).get("evidence_records", [])
        tl = state.get("timeline_data", {})

        def _run():
            def _det_summary():
                return {
                    "executive_summary": (
                        f"ROOTSENSE AI investigated {len(state.get('anomalies', []))} anomalies in {self.adapter.name}. "
                        f"The primary probable root cause is '{top['cause_name']}' originating near "
                        f"{blast.get('origin_component', 'unknown')}, impacting {blast.get('blast_radius_pct', 0)}% of domain components. "
                        f"Diagnosis confidence is {round(conf.get('confidence_score', 0.5) * 100, 1)}% ({conf.get('uncertainty_level', 'moderate')} uncertainty). "
                        "All findings are read-only; human verification is recommended before any operational change."
                    ),
                    "beginner_explanation": (
                        f"In simple terms: {top.get('explanation', '')} This affected {blast.get('origin_component', 'a core component')} "
                        f"and rippled to {len(blast.get('indirectly_affected', []))} connected components."
                    ),
                }

            ai_resp = self.ai_client.reason(
                system_prompt="You are ROOTSENSE AI. Summarize validated root-cause findings in JSON with keys executive_summary and beginner_explanation. Never invent evidence.",
                user_prompt=f"Domain: {self.adapter.name}. Top cause: {top['cause_name']}. Blast radius: {blast.get('blast_radius_pct', 0)}%. Confidence: {conf.get('confidence_score')}.",
                deterministic_fallback_fn=_det_summary,
                expect_json=True,
            )
            data = ai_resp.structured_data or _det_summary()
            next_steps = top.get("recommended_checks") or [
                "Inspect highlighted component logs and metrics (read-only).",
                "Confirm findings with domain operations lead before manual remediation.",
            ]
            first_sig = tl.get("first_abnormal_signal")
            alts = [h["cause_name"] for h in hyps[1:3]]
            affected_all = (blast.get("directly_affected", []) or []) + (blast.get("indirectly_affected", []) or [])
            ten_q = {
                "1_what_happened": f"{len(state.get('anomalies', []))} operational anomalies and {state.get('log_findings', {}).get('error_count', 0)} error logs occurred in {self.adapter.name}.",
                "2_when_did_it_begin": f"First abnormal signal recorded at {first_sig['timestamp']}." if first_sig else "Timestamp undetermined from current window.",
                "3_where_did_it_originate": f"Originated near component '{blast.get('origin_component', 'unknown')}'.",
                "4_why_did_it_happen": f"Probable primary cause: {top['cause_name']} — {top.get('explanation', '')}",
                "5_which_components_affected": ", ".join(affected_all) or "None identified",
                "6_supporting_evidence": "; ".join(f"[{e['evidence_code']}] {e['summary']}" for e in val_ev[:3]) or "No supporting evidence recorded.",
                "7_alternative_explanations": "; ".join(alts) or "No strong alternative hypotheses.",
                "8_diagnosis_reliability": conf.get("explanation", "Evaluated via heuristic evidence coverage."),
                "9_if_issue_continues": f"Continued degradation risks {blast.get('estimated_operational_impact', 'downstream service disruption')} across {len(blast.get('cascading_paths', []))} cascading dependency path(s).",
                "10_human_next_steps": "; ".join(next_steps),
            }
            return {
                "executive_summary": data.get("executive_summary", _det_summary()["executive_summary"]),
                "beginner_explanation": data.get("beginner_explanation", _det_summary()["beginner_explanation"]),
                "next_steps": next_steps,
                "ten_questions": ten_q,
                "_tokens": ai_resp.tokens_estimated,
                "_structured": {"ai_provider": ai_resp.provider_used, "questions_answered": 10},
                "_summary": f"Generated executive summary & 10-question diagnostic matrix via {ai_resp.provider_used}.",
            }

        return self._execute_agent(
            state, 12, "Investigation Report Agent", "Compile executive summary & 10-question report",
            {"ai_provider": self.ai_client.provider}, _run
        )

    def _node_review(self, state: InvestigationState) -> Dict[str, Any]:
        val = state.get("validation_data", {})
        ev_count = len(val.get("evidence_records", []))
        conflicts = val.get("conflicts", [])
        agent_errors = state.get("agent_errors", [])
        retry_count = state.get("review_retry_count", 0)

        def _run():
            limitations: List[str] = []
            if ev_count < 3:
                limitations.append("Limited telemetry volume reduced multi-source corroboration.")
            if conflicts:
                limitations.append(f"{len(conflicts)} evidence conflict(s) remain unresolved.")
            if state.get("reliability_score", 1.0) < 0.85:
                limitations.append("Telemetry reliability warnings (missing/stale signals) were detected.")
            if agent_errors:
                limitations.append(f"{len(agent_errors)} agent execution(s) encountered errors: {[e['agent_name'] for e in agent_errors]}.")
            if not limitations:
                limitations.append("Based on synthetic/observed telemetry window; verify in production observability before action.")

            completed_agents = sum(1 for e in state.get("agent_executions", []) if e["status"] == "completed")
            completeness = round(min(1.0, (completed_agents + 1) / 13.0 * (0.7 + 0.3 * min(1.0, ev_count / 4.0))), 3)
            review_status = "completed" if ev_count >= 2 and completeness >= 0.75 and not agent_errors else "incomplete"
            summary = f"Review status: {review_status}. Completeness: {round(completeness * 100, 1)}%."
            refs = [e["evidence_code"] for e in val.get("evidence_records", [])[:3]]
            return {
                "limitations": limitations,
                "completeness_score": completeness,
                "review_status": review_status,
                "review_retry_count": retry_count + (1 if review_status == "incomplete" else 0),
                "_structured": {"review_status": review_status, "completeness_score": completeness, "agent_errors": len(agent_errors)},
                "_summary": summary,
                "_finding": {
                    "category": "review",
                    "title": "Investigation Completeness Audit",
                    "details": summary,
                    "confidence": completeness,
                    "evidence_refs": refs,
                },
            }

        return self._execute_agent(
            state, 13, "Investigation Review Agent", "Audit completeness & flag unresolved conflicts",
            {"evidence_count": ev_count, "agent_errors": len(agent_errors)}, _run
        )

    @staticmethod
    def _route_after_review(state: InvestigationState) -> str:
        if state.get("review_status") == "incomplete" and state.get("review_retry_count", 0) <= 1:
            return "recheck"
        return "done"

    def run(
        self,
        incident: Incident,
        session: InvestigationSession,
        metrics: List[Dict[str, Any]],
        logs: List[Dict[str, Any]],
        events: List[Dict[str, Any]],
    ) -> InvestigationState:
        workflow = StateGraph(InvestigationState)
        workflow.add_node("observation", self._node_observation)
        workflow.add_node("anomaly_detection", self._node_anomaly_detection)
        workflow.add_node("log_investigation", self._node_log_investigation)
        workflow.add_node("metrics_investigation", self._node_metrics_investigation)
        workflow.add_node("dependency_analysis", self._node_dependency_analysis)
        workflow.add_node("temporal_correlation", self._node_temporal_correlation)
        workflow.add_node("root_cause", self._node_root_cause)
        workflow.add_node("evidence_validation", self._node_evidence_validation)
        workflow.add_node("impact_analysis", self._node_impact_analysis)
        workflow.add_node("historical_memory", self._node_historical_memory)
        workflow.add_node("confidence_evaluation", self._node_confidence_evaluation)
        workflow.add_node("report_generation", self._node_report_generation)
        workflow.add_node("review", self._node_review)

        workflow.set_entry_point("observation")
        workflow.add_edge("observation", "anomaly_detection")

        # Parallel Fan-out 1: Log, Metrics, Dependency run concurrently after Anomaly Detection
        workflow.add_edge("anomaly_detection", "log_investigation")
        workflow.add_edge("anomaly_detection", "metrics_investigation")
        workflow.add_edge("anomaly_detection", "dependency_analysis")
        workflow.add_edge(["log_investigation", "metrics_investigation", "dependency_analysis"], "temporal_correlation")

        workflow.add_edge("temporal_correlation", "root_cause")
        workflow.add_edge("root_cause", "evidence_validation")

        # Parallel Fan-out 2: Impact Analysis & Historical Memory run concurrently after Evidence Validation
        workflow.add_edge("evidence_validation", "impact_analysis")
        workflow.add_edge("evidence_validation", "historical_memory")
        workflow.add_edge(["impact_analysis", "historical_memory"], "confidence_evaluation")

        workflow.add_edge("confidence_evaluation", "report_generation")
        workflow.add_edge("report_generation", "review")
        workflow.add_conditional_edges(
            "review",
            self._route_after_review,
            {"recheck": "evidence_validation", "done": END},
        )

        app = workflow.compile()
        initial: InvestigationState = {
            "domain_key": self.adapter.key,
            "incident_id": incident.id,
            "session_id": session.id,
            "metrics": metrics,
            "logs": logs,
            "events": events,
            "agent_executions": [],
            "findings": [],
            "confidence_history": [],
            "agent_errors": [],
            "total_tokens": 0,
            "review_retry_count": 0,
        }
        final_state = app.invoke(initial)

        # Persist all outputs to DB
        for ex in final_state.get("agent_executions", []):
            self.db.add(AgentExecution(session_id=session.id, **ex))

        for fd in final_state.get("findings", []):
            self.db.add(AgentFinding(session_id=session.id, **fd))

        for hyp in final_state.get("hypotheses", []):
            self.db.add(
                RootCauseHypothesis(
                    session_id=session.id,
                    rank=hyp["rank"],
                    cause_name=hyp["cause_name"],
                    score=hyp["score"],
                    severity=hyp["severity"],
                    supporting_evidence=hyp["supporting_evidence"],
                    contradicting_evidence=hyp["contradicting_evidence"],
                    missing_evidence=hyp["missing_evidence"],
                    explanation=hyp["explanation"],
                    ranking_rationale=hyp["ranking_rationale"],
                )
            )

        for ev in final_state.get("validation_data", {}).get("evidence_records", []):
            self.db.add(
                EvidenceRecord(
                    session_id=session.id,
                    evidence_code=ev["evidence_code"],
                    source_type=ev["source_type"],
                    component=ev["component"],
                    summary=ev["summary"],
                    reliability_score=ev["reliability_score"],
                    is_contradictory=ev["is_contradictory"],
                    provenance=ev["provenance"],
                )
            )

        conf_data = final_state.get("confidence_data", {})
        top_hyp = (final_state.get("hypotheses") or [{}])[0]
        total_dur = sum(e["duration_ms"] for e in final_state.get("agent_executions", []))

        session.status = final_state.get("review_status", "completed")
        session.completeness_score = final_state.get("completeness_score", 0.9)
        session.confidence_score = conf_data.get("confidence_score", 0.5)
        session.uncertainty_level = conf_data.get("uncertainty_level", "moderate")
        session.ai_provider = self.ai_client.provider
        session.total_duration_ms = round(total_dur, 2)
        session.total_tokens = final_state.get("total_tokens", 0)
        session.timeline = final_state.get("timeline_data", {}).get("timeline", [])
        session.blast_radius = final_state.get("blast_radius", {})
        session.confidence_breakdown = conf_data.get("breakdown", {})
        session.confidence_history = final_state.get("confidence_history", [])
        session.conflicts = final_state.get("validation_data", {}).get("conflicts", [])
        session.missing_evidence = final_state.get("validation_data", {}).get("missing_evidence", [])
        session.reliability_warnings = final_state.get("reliability_warnings", [])
        session.symptom_clusters = final_state.get("timeline_data", {}).get("symptom_clusters", [])
        session.silent_failures = final_state.get("silent_failures", [])
        session.ten_questions = final_state.get("ten_questions", {})
        session.limitations = final_state.get("limitations", [])
        session.next_steps = final_state.get("next_steps", [])
        session.executive_summary = final_state.get("executive_summary", "")
        session.beginner_explanation = final_state.get("beginner_explanation", "")
        session.completed_at = datetime.now(timezone.utc)

        sev_weight = {"critical": 1.0, "high": 0.75, "medium": 0.5, "low": 0.25}.get(incident.severity, 0.5)
        blast_pct = (session.blast_radius or {}).get("blast_radius_pct", 0.0) / 100.0
        incident.status = "resolved" if session.status == "completed" else "needs_review"
        incident.probable_root_cause = top_hyp.get("cause_name", "Undetermined")
        incident.confidence_score = session.confidence_score
        incident.data_reliability_score = final_state.get("reliability_score", 1.0)
        incident.priority_score = round((0.5 * sev_weight + 0.3 * blast_pct + 0.2 * session.confidence_score) * 100, 1)
        incident.affected_components = final_state.get("blast_radius", {}).get("directly_affected", [])
        incident.resolved_at = datetime.now(timezone.utc)

        self.db.commit()
        return final_state
