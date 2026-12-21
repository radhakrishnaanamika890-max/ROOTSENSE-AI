from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    Index,
)
from sqlalchemy.orm import relationship
from app.database.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)  # Administrator, Investigator, Viewer
    description = Column(String(255), default="")
    permissions = Column(JSON, default=list)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, index=True, nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    full_name = Column(String(150), default="")
    password_hash = Column(String(255), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    is_active = Column(Boolean, default=True)
    email_verified = Column(Boolean, default=False)
    terms_accepted_at = Column(DateTime, nullable=True)
    preferences = Column(JSON, default=dict)  # theme, favorite_incidents, dashboard_widgets
    created_at = Column(DateTime, default=utcnow)
    last_login = Column(DateTime, nullable=True)

    role = relationship("Role")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    token_hash = Column(String(128), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)


class Domain(Base):
    __tablename__ = "domains"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(64), unique=True, index=True, nullable=False)
    name = Column(String(120), nullable=False)
    tier = Column(String(20), default="secondary")  # primary | secondary
    description = Column(Text, default="")
    status = Column(String(30), default="healthy")  # healthy | degraded | critical
    config = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utcnow)


class DataSource(Base):
    __tablename__ = "data_sources"
    id = Column(Integer, primary_key=True, index=True)
    domain_key = Column(String(64), index=True, nullable=False)
    name = Column(String(120), nullable=False)
    source_type = Column(String(50), nullable=False)  # metrics | logs | events | sensors
    trust_score = Column(Float, default=0.95)
    status = Column(String(30), default="active")  # active | stale | degraded | offline
    last_seen = Column(DateTime, default=utcnow)
    metadata_json = Column(JSON, default=dict)


class Signal(Base):
    __tablename__ = "signals"
    id = Column(Integer, primary_key=True, index=True)
    domain_key = Column(String(64), index=True, nullable=False)
    component = Column(String(120), index=True, nullable=False)
    signal_type = Column(String(40), nullable=False)  # metric | log | event | sensor
    metric_name = Column(String(120), index=True, nullable=False)
    value = Column(Float, nullable=True)
    unit = Column(String(30), default="")
    severity = Column(String(20), default="normal")
    timestamp = Column(DateTime, default=utcnow, index=True)
    raw_payload = Column(JSON, default=dict)


class Metric(Base):
    __tablename__ = "metrics"
    id = Column(Integer, primary_key=True, index=True)
    domain_key = Column(String(64), index=True, nullable=False)
    component = Column(String(120), index=True, nullable=False)
    name = Column(String(120), index=True, nullable=False)
    value = Column(Float, nullable=False)
    baseline = Column(Float, nullable=True)
    unit = Column(String(30), default="")
    timestamp = Column(DateTime, default=utcnow, index=True)

    __table_args__ = (Index("ix_metrics_domain_name_ts", "domain_key", "name", "timestamp"),)


class LogEntry(Base):
    __tablename__ = "logs"
    id = Column(Integer, primary_key=True, index=True)
    domain_key = Column(String(64), index=True, nullable=False)
    component = Column(String(120), index=True, nullable=False)
    level = Column(String(20), index=True, default="INFO")  # INFO | WARN | ERROR | CRITICAL
    message = Column(Text, nullable=False)
    error_code = Column(String(64), nullable=True)
    timestamp = Column(DateTime, default=utcnow, index=True)
    context = Column(JSON, default=dict)


class EventRecord(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, index=True)
    domain_key = Column(String(64), index=True, nullable=False)
    component = Column(String(120), index=True, nullable=False)
    event_type = Column(String(80), nullable=False)
    title = Column(String(255), nullable=False)
    details = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=utcnow, index=True)


class Anomaly(Base):
    __tablename__ = "anomalies"
    id = Column(Integer, primary_key=True, index=True)
    domain_key = Column(String(64), index=True, nullable=False)
    component = Column(String(120), index=True, nullable=False)
    metric_name = Column(String(120), nullable=False)
    observed_value = Column(Float, nullable=False)
    expected_baseline = Column(Float, nullable=False)
    deviation_score = Column(Float, nullable=False)
    severity = Column(String(20), default="medium")  # low | medium | high | critical
    detection_method = Column(String(64), default="zscore+threshold")
    explanation = Column(Text, default="")
    timestamp = Column(DateTime, default=utcnow, index=True)


class Incident(Base):
    __tablename__ = "incidents"
    id = Column(Integer, primary_key=True, index=True)
    incident_code = Column(String(32), unique=True, index=True, nullable=False)  # e.g., RS-1042
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    domain_key = Column(String(64), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    severity = Column(String(20), default="high")  # low | medium | high | critical
    status = Column(String(30), default="open")  # open | investigating | resolved | needs_review
    fingerprint = Column(String(128), index=True, default="")
    tags = Column(JSON, default=list)
    probable_root_cause = Column(String(255), default="")
    confidence_score = Column(Float, default=0.0)
    data_reliability_score = Column(Float, default=1.0)
    priority_score = Column(Float, default=0.0)
    affected_components = Column(JSON, default=list)
    scenario_key = Column(String(80), nullable=True)
    detected_at = Column(DateTime, default=utcnow, index=True)
    resolved_at = Column(DateTime, nullable=True)


class InvestigationSession(Base):
    __tablename__ = "investigation_sessions"
    id = Column(Integer, primary_key=True, index=True)
    session_code = Column(String(48), unique=True, index=True, nullable=False)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False, index=True)
    domain_key = Column(String(64), index=True, nullable=False)
    status = Column(String(30), default="running")  # running | completed | failed | incomplete
    completeness_score = Column(Float, default=0.0)
    confidence_score = Column(Float, default=0.0)
    uncertainty_level = Column(String(30), default="medium")
    ai_provider = Column(String(40), default="deterministic")
    total_duration_ms = Column(Float, default=0.0)
    total_tokens = Column(Integer, default=0)
    timeline = Column(JSON, default=list)
    blast_radius = Column(JSON, default=dict)
    confidence_breakdown = Column(JSON, default=dict)
    confidence_history = Column(JSON, default=list)
    conflicts = Column(JSON, default=list)
    missing_evidence = Column(JSON, default=list)
    reliability_warnings = Column(JSON, default=list)
    symptom_clusters = Column(JSON, default=list)
    silent_failures = Column(JSON, default=list)
    ten_questions = Column(JSON, default=dict)
    limitations = Column(JSON, default=list)
    next_steps = Column(JSON, default=list)
    executive_summary = Column(Text, default="")
    beginner_explanation = Column(Text, default="")
    started_at = Column(DateTime, default=utcnow)
    completed_at = Column(DateTime, nullable=True)

    incident = relationship("Incident")


class AgentExecution(Base):
    __tablename__ = "agent_executions"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("investigation_sessions.id"), nullable=False, index=True)
    agent_name = Column(String(80), nullable=False)
    agent_order = Column(Integer, default=1)
    task = Column(String(255), default="")
    status = Column(String(30), default="completed")  # pending | running | completed | failed
    input_summary = Column(JSON, default=dict)
    output_summary = Column(Text, default="")
    duration_ms = Column(Float, default=0.0)
    tokens_used = Column(Integer, default=0)
    executed_at = Column(DateTime, default=utcnow)


class AgentFinding(Base):
    __tablename__ = "agent_findings"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("investigation_sessions.id"), nullable=False, index=True)
    agent_name = Column(String(80), nullable=False)
    category = Column(String(60), default="observation")
    title = Column(String(255), nullable=False)
    details = Column(Text, default="")
    confidence = Column(Float, default=0.5)
    evidence_refs = Column(JSON, default=list)
    created_at = Column(DateTime, default=utcnow)


class RootCauseHypothesis(Base):
    __tablename__ = "root_cause_hypotheses"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("investigation_sessions.id"), nullable=False, index=True)
    rank = Column(Integer, default=1)
    cause_name = Column(String(255), nullable=False)
    score = Column(Float, default=0.0)
    severity = Column(String(20), default="high")
    supporting_evidence = Column(JSON, default=list)
    contradicting_evidence = Column(JSON, default=list)
    missing_evidence = Column(JSON, default=list)
    explanation = Column(Text, default="")
    ranking_rationale = Column(Text, default="")


class EvidenceRecord(Base):
    __tablename__ = "evidence_records"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("investigation_sessions.id"), nullable=False, index=True)
    evidence_code = Column(String(32), nullable=False)
    source_type = Column(String(40), nullable=False)  # metric | log | event | dependency | sensor
    component = Column(String(120), nullable=False)
    summary = Column(Text, nullable=False)
    reliability_score = Column(Float, default=0.9)
    is_contradictory = Column(Boolean, default=False)
    timestamp = Column(DateTime, default=utcnow)
    provenance = Column(JSON, default=dict)


class DependencyRelationship(Base):
    __tablename__ = "dependency_relationships"
    id = Column(Integer, primary_key=True, index=True)
    domain_key = Column(String(64), index=True, nullable=False)
    source_component = Column(String(120), nullable=False)
    target_component = Column(String(120), nullable=False)
    relationship_type = Column(String(60), default="depends_on")
    criticality = Column(Float, default=0.8)


class HistoricalIncident(Base):
    __tablename__ = "historical_incidents"
    id = Column(Integer, primary_key=True, index=True)
    incident_code = Column(String(32), unique=True, nullable=False)
    domain_key = Column(String(64), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    symptoms = Column(JSON, default=list)
    root_cause = Column(String(255), nullable=False)
    evidence_summary = Column(JSON, default=list)
    affected_components = Column(JSON, default=list)
    resolution_notes = Column(Text, default="")
    human_verified = Column(Boolean, default=True)
    occurred_at = Column(DateTime, default=utcnow)


class HumanFeedback(Base):
    __tablename__ = "human_feedback"
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    verdict = Column(String(40), nullable=False)  # correct | incorrect | partially_correct
    corrected_root_cause = Column(String(255), default="")
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    username = Column(String(80), default="system")
    action = Column(String(100), nullable=False)
    resource = Column(String(120), default="")
    details = Column(JSON, default=dict)
    read_only_enforced = Column(Boolean, default=True)
    timestamp = Column(DateTime, default=utcnow, index=True)


class SimulationConfiguration(Base):
    __tablename__ = "simulation_configurations"
    id = Column(Integer, primary_key=True, index=True)
    domain_key = Column(String(64), unique=True, nullable=False)
    status = Column(String(30), default="stopped")  # running | paused | stopped
    speed_multiplier = Column(Float, default=1.0)
    active_scenario = Column(String(80), default="normal")
    inject_missing_data = Column(Boolean, default=False)
    inject_conflicting_signals = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=utcnow)


class GeneratedReport(Base):
    __tablename__ = "generated_reports"
    id = Column(Integer, primary_key=True, index=True)
    report_code = Column(String(40), unique=True, nullable=False)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False)
    session_id = Column(Integer, ForeignKey("investigation_sessions.id"), nullable=False)
    format = Column(String(16), default="json")  # json | pdf
    report_payload = Column(JSON, default=dict)
    created_by = Column(String(80), default="system")
    created_at = Column(DateTime, default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(20), default="info")  # info | warning | critical
    domain_key = Column(String(64), nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow, index=True)
