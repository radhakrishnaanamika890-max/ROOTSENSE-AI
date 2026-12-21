import csv
import io
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.ws_manager import ws_manager
from app.core.config import settings
from app.correlation.correlator import detect_cross_domain_correlations
from app.database.session import get_db
from app.detection.detector import compute_early_warnings, detect_silent_failures, evaluate_data_reliability
from app.domains.registry import domain_registry
from app.models.db_models import (
    AgentExecution,
    Anomaly,
    AuditLog,
    DataSource,
    Domain,
    EventRecord,
    GeneratedReport,
    HistoricalIncident,
    HumanFeedback,
    Incident,
    InvestigationSession,
    LogEntry,
    Metric,
    Notification,
    RefreshToken,
    Role,
    Signal,
    SimulationConfiguration,
    User,
)
from app.reporting.pdf_generator import generate_pdf_report
from app.security.audit import record_audit
from app.security.auth import (
    create_access_token,
    generate_secure_token,
    get_current_user,
    hash_password,
    hash_token,
    login_rate_limiter,
    require_roles,
    validate_email_format,
    validate_password_strength,
    verify_password,
)
from app.security.read_only import tool_registry
from app.services.investigation_service import (
    answer_natural_language_question,
    get_investigation_detail,
    run_full_investigation,
    run_what_if_analysis,
)
from app.simulation.engine import simulation_engine

router = APIRouter(prefix="/api")


# ---------- Schemas ----------
class LoginRequest(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None
    password: str
    remember_me: bool = False


class RegisterRequest(BaseModel):
    username: Optional[str] = Field(default=None, min_length=3, max_length=60)
    email: str
    full_name: str = Field(default="", min_length=1, max_length=150)
    password: str = Field(min_length=8)
    confirm_password: Optional[str] = None
    accept_terms: bool = True


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class AdminResetPasswordRequest(BaseModel):
    email: str
    new_password: str = Field(min_length=8)
    confirm_password: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)
    confirm_password: Optional[str] = None


class PreferencesRequest(BaseModel):
    theme: Optional[str] = None
    favorite_incidents: Optional[List[int]] = None
    dashboard_widgets: Optional[List[str]] = None


class SimControlRequest(BaseModel):
    domain_key: str
    action: str  # start | pause | stop | reset | step | configure
    scenario_key: Optional[str] = None
    speed_multiplier: Optional[float] = None
    ticks: int = 1
    inject_missing_data: Optional[bool] = None
    inject_conflicting_signals: Optional[bool] = None


class RunInvestigationRequest(BaseModel):
    domain_key: str
    scenario_key: Optional[str] = None
    title: Optional[str] = None
    inject_missing: bool = False
    inject_conflicting: bool = False


class WhatIfRequest(BaseModel):
    excluded_metric: str


class ChatRequest(BaseModel):
    question: str


class FeedbackRequest(BaseModel):
    incident_id: int
    verdict: str  # correct | incorrect | partially_correct
    corrected_root_cause: str = ""
    notes: str = ""


class AISettingsRequest(BaseModel):
    ai_provider: str


class ThresholdUpdateRequest(BaseModel):
    metric_name: str
    warn_threshold: float
    crit_threshold: float


# ---------- Health & Security (Public) ----------
@router.get("/health")
def api_health():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "read_only_mode": settings.READ_ONLY_MODE,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/db")
def db_health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "connected", "engine": "sqlite" if "sqlite" in settings.DATABASE_URL else "postgresql"}


@router.get("/security/status")
def security_status():
    return tool_registry.get_security_status()


@router.get("/security/tools")
def list_read_only_tools(_user: User = Depends(get_current_user)):
    return {"tools": tool_registry.list_tools()}


def _serialize_user(user: User) -> Dict[str, Any]:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.name if user.role else "Viewer",
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "last_login": user.last_login.isoformat() if user.last_login else None,
        "preferences": user.preferences or {"theme": "dark", "favorite_incidents": [], "dashboard_widgets": ["kpis", "severity", "recent", "domains"]},
    }


def _scope_incidents_query(q, user: User):
    role_name = user.role.name if user.role else "Viewer"
    if role_name == "Administrator":
        return q
    return q.filter((Incident.user_id == user.id) | (Incident.user_id.is_(None)))


# ---------- Auth ----------
@router.post("/auth/login")
def login(req: LoginRequest, request: Request, db: Session = Depends(get_db)):
    identifier = (req.email or req.username or "").strip().lower()
    if not identifier:
        raise HTTPException(status_code=422, detail="Email address is required.")

    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"login:{client_ip}:{identifier}"
    login_rate_limiter.check_and_record(rate_key)

    user = db.query(User).filter((User.email == identifier) | (User.username == identifier)).first()
    if not user or not user.is_active or not verify_password(req.password, user.password_hash):
        record_audit(db, "USER_LOGIN_FAILED", f"identifier:{identifier[:32]}", username="anonymous")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    login_rate_limiter.reset(rate_key)
    user.last_login = datetime.now(timezone.utc)

    raw_refresh = generate_secure_token()
    days = settings.REMEMBER_ME_DAYS if req.remember_me else settings.REFRESH_TOKEN_EXPIRE_DAYS
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=datetime.now(timezone.utc) + timedelta(days=days),
        )
    )
    db.commit()

    access_token = create_access_token({"sub": user.email, "role": user.role.name if user.role else "Viewer"})
    record_audit(db, "USER_LOGIN", f"user:{user.email}", username=user.username, user_id=user.id)
    return {
        "access_token": access_token,
        "refresh_token": raw_refresh,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@router.post("/auth/register")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    cleaned_email = validate_email_format(req.email)
    if req.confirm_password is not None and req.password != req.confirm_password:
        raise HTTPException(status_code=422, detail="Passwords do not match.")
    validate_password_strength(req.password)
    if not req.accept_terms:
        raise HTTPException(status_code=422, detail="You must accept the Terms of Service and Privacy Policy.")

    if db.query(User).filter(User.email == cleaned_email).first():
        raise HTTPException(status_code=400, detail="An account with this email address already exists.")

    base_uname = (req.username or cleaned_email.split("@")[0]).strip().lower()[:40]
    uname = base_uname
    suffix = 1
    while db.query(User).filter(User.username == uname).first():
        uname = f"{base_uname}_{suffix}"
        suffix += 1

    # Assign safe operational role (Investigator); never Administrator
    default_role = db.query(Role).filter(Role.name == "Investigator").first() or db.query(Role).filter(Role.name == "Viewer").first()
    user = User(
        username=uname,
        email=cleaned_email,
        full_name=(req.full_name or uname).strip(),
        password_hash=hash_password(req.password),
        role_id=default_role.id,
        terms_accepted_at=datetime.now(timezone.utc),
        last_login=datetime.now(timezone.utc),
        preferences={"theme": "dark", "favorite_incidents": [], "dashboard_widgets": ["kpis", "severity", "recent", "domains"]},
    )
    db.add(user)
    db.flush()

    raw_refresh = generate_secure_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.commit()
    db.refresh(user)

    access_token = create_access_token({"sub": user.email, "role": default_role.name})
    record_audit(db, "USER_REGISTER", f"user:{cleaned_email}", username=user.username, user_id=user.id)

    return {
        "message": "Account created successfully.",
        "access_token": access_token,
        "refresh_token": raw_refresh,
        "token_type": "bearer",
        "role": default_role.name,
        "user": _serialize_user(user),
    }


@router.post("/auth/refresh")
def refresh_access_token(req: RefreshRequest, db: Session = Depends(get_db)):
    th = hash_token(req.refresh_token)
    rt = db.query(RefreshToken).filter(RefreshToken.token_hash == th).first()
    now = datetime.now(timezone.utc)
    if not rt or rt.revoked or rt.expires_at.replace(tzinfo=timezone.utc) < now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is invalid or expired.")
    user = db.query(User).filter(User.id == rt.user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive.")

    rt.revoked = True
    new_raw = generate_secure_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(new_raw),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.commit()

    access_token = create_access_token({"sub": user.email, "role": user.role.name if user.role else "Viewer"})
    return {"access_token": access_token, "refresh_token": new_raw, "token_type": "bearer"}


@router.post("/auth/logout")
def logout(req: LogoutRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if req.refresh_token:
        th = hash_token(req.refresh_token)
        rt = db.query(RefreshToken).filter(RefreshToken.token_hash == th, RefreshToken.user_id == current_user.id).first()
        if rt:
            rt.revoked = True
            db.commit()
    record_audit(db, "USER_LOGOUT", f"user:{current_user.email}", username=current_user.username, user_id=current_user.id)
    return {"message": "Signed out successfully."}


@router.post("/auth/logout-all")
def logout_all_sessions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db.query(RefreshToken).filter(RefreshToken.user_id == current_user.id, RefreshToken.revoked == False).update({"revoked": True})
    db.commit()
    record_audit(db, "USER_LOGOUT_ALL", f"user:{current_user.email}", username=current_user.username, user_id=current_user.id)
    return {"message": "All active refresh sessions revoked."}


@router.post("/auth/admin-reset-password")
def admin_reset_password(
    req: AdminResetPasswordRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles(["Administrator"])),
):
    cleaned = validate_email_format(req.email)
    if req.confirm_password is not None and req.new_password != req.confirm_password:
        raise HTTPException(status_code=422, detail="Passwords do not match.")
    validate_password_strength(req.new_password)

    target = db.query(User).filter(User.email == cleaned).first()
    if not target:
        raise HTTPException(status_code=404, detail="User account not found.")

    target.password_hash = hash_password(req.new_password)
    db.query(RefreshToken).filter(RefreshToken.user_id == target.id, RefreshToken.revoked == False).update({"revoked": True})
    db.commit()
    record_audit(db, "ADMIN_PASSWORD_RESET", f"user:{cleaned}", username=admin_user.username, user_id=admin_user.id)
    return {"message": f"Password updated for {cleaned}. All active sessions revoked."}


@router.post("/auth/change-password")
def change_password(
    req: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if req.confirm_password is not None and req.new_password != req.confirm_password:
        raise HTTPException(status_code=422, detail="New passwords do not match.")
    if not verify_password(req.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    validate_password_strength(req.new_password)

    current_user.password_hash = hash_password(req.new_password)
    db.query(RefreshToken).filter(RefreshToken.user_id == current_user.id, RefreshToken.revoked == False).update({"revoked": True})
    db.commit()
    record_audit(db, "PASSWORD_CHANGED", f"user:{current_user.email}", username=current_user.username, user_id=current_user.id)
    return {"message": "Password updated successfully."}


@router.get("/auth/me")
def me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.put("/auth/preferences")
def update_preferences(
    req: PreferencesRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prefs = dict(current_user.preferences or {"theme": "dark", "favorite_incidents": [], "dashboard_widgets": ["kpis", "severity", "recent", "domains"]})
    if req.theme in ("dark", "light"):
        prefs["theme"] = req.theme
    if req.favorite_incidents is not None:
        prefs["favorite_incidents"] = req.favorite_incidents
    if req.dashboard_widgets is not None:
        prefs["dashboard_widgets"] = req.dashboard_widgets
    current_user.preferences = prefs
    db.commit()
    return {"preferences": prefs}


# ---------- Domains & Overview ----------
@router.get("/domains")
def list_domains(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    db_domains = {d.key: d for d in db.query(Domain).all()}
    result = []
    for adapter in domain_registry.list_all():
        s = adapter.to_summary()
        db_d = db_domains.get(adapter.key)
        s["status"] = db_d.status if db_d else "healthy"
        s["active_incidents"] = (
            db.query(Incident).filter(Incident.domain_key == adapter.key, Incident.status != "resolved").count()
        )
        result.append(s)
    return {"domains": result}


@router.get("/domains/{domain_key}")
def get_domain_detail(domain_key: str, _user: User = Depends(get_current_user)):
    adapter = domain_registry.get(domain_key)
    if not adapter:
        raise HTTPException(status_code=404, detail="Domain not found")
    return adapter.to_summary()


@router.get("/overview")
def get_overview(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    total_signals = db.query(Signal).count()
    inc_q = _scope_incidents_query(db.query(Incident), current_user)
    active_incidents = inc_q.filter(Incident.status != "resolved").count()
    resolved_incidents = inc_q.filter(Incident.status == "resolved").count()
    total_incidents = inc_q.count()
    critical_anomalies = db.query(Anomaly).filter(Anomaly.severity == "critical").count()
    in_progress = db.query(InvestigationSession).filter(InvestigationSession.status == "running").count()

    scoped_ids = [i.id for i in inc_q.all()]
    sessions = db.query(InvestigationSession).filter(InvestigationSession.incident_id.in_(scoped_ids)).all() if scoped_ids else []
    avg_conf = round(sum(s.confidence_score for s in sessions) / len(sessions), 3) if sessions else 0.0
    avg_dur = round(sum(s.total_duration_ms for s in sessions) / len(sessions), 2) if sessions else 0.0

    recent = inc_q.order_by(Incident.detected_at.desc()).limit(8).all()
    sev_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for inc in inc_q.all():
        sev_counts[inc.severity] = sev_counts.get(inc.severity, 0) + 1

    domains = db.query(Domain).all()
    return {
        "kpis": {
            "total_monitored_signals": total_signals,
            "active_incidents": active_incidents,
            "critical_anomalies": critical_anomalies,
            "investigations_in_progress": in_progress,
            "resolved_investigations": resolved_incidents,
            "total_incidents": total_incidents,
            "average_confidence": avg_conf,
            "mean_time_to_investigate_ms": avg_dur,
        },
        "severity_distribution": [{"name": k, "value": v} for k, v in sev_counts.items()],
        "domain_health": [{"key": d.key, "name": d.name, "tier": d.tier, "status": d.status} for d in domains],
        "recent_incidents": [
            {
                "id": i.id,
                "incident_code": i.incident_code,
                "domain_key": i.domain_key,
                "title": i.title,
                "severity": i.severity,
                "status": i.status,
                "probable_root_cause": i.probable_root_cause,
                "confidence_score": i.confidence_score,
                "detected_at": i.detected_at.isoformat() if i.detected_at else None,
            }
            for i in recent
        ],
    }


# ---------- Live Monitoring & Simulation ----------
@router.get("/monitoring/{domain_key}")
def get_monitoring_data(
    domain_key: str,
    limit: int = Query(default=60, ge=5, le=300),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    adapter = domain_registry.get(domain_key)
    if not adapter:
        raise HTTPException(status_code=404, detail="Domain not found")

    metrics = (
        db.query(Metric)
        .filter(Metric.domain_key == domain_key)
        .order_by(Metric.timestamp.desc())
        .limit(limit)
        .all()
    )
    logs = (
        db.query(LogEntry)
        .filter(LogEntry.domain_key == domain_key)
        .order_by(LogEntry.timestamp.desc())
        .limit(30)
        .all()
    )
    anomalies = (
        db.query(Anomaly)
        .filter(Anomaly.domain_key == domain_key)
        .order_by(Anomaly.timestamp.desc())
        .limit(30)
        .all()
    )
    sources = db.query(DataSource).filter(DataSource.domain_key == domain_key).all()
    sim_cfg = simulation_engine.get_or_create_config(db, domain_key)

    by_name: Dict[str, List[float]] = {}
    metric_dicts = []
    for m in reversed(metrics):
        by_name.setdefault(m.name, []).append(m.value)
        metric_dicts.append({"name": m.name, "value": m.value, "timestamp": m.timestamp})
    log_dicts = [{"component": l.component, "level": l.level, "message": l.message} for l in logs]
    early_warnings = compute_early_warnings(adapter, by_name)
    rel_score, rel_warnings = evaluate_data_reliability(adapter, metric_dicts, log_dicts) if metric_dicts else (1.0, [])
    silent_failures = detect_silent_failures(adapter, metric_dicts) if metric_dicts else []

    return {
        "domain_key": domain_key,
        "simulation": {
            "status": sim_cfg.status,
            "active_scenario": sim_cfg.active_scenario,
            "speed_multiplier": sim_cfg.speed_multiplier,
            "inject_missing_data": sim_cfg.inject_missing_data,
            "inject_conflicting_signals": sim_cfg.inject_conflicting_signals,
        },
        "data_reliability": {
            "score": rel_score,
            "warnings": rel_warnings,
            "silent_failures": silent_failures,
        },
        "metrics": [
            {
                "id": m.id,
                "name": m.name,
                "component": m.component,
                "value": m.value,
                "baseline": m.baseline,
                "unit": m.unit,
                "timestamp": m.timestamp.isoformat(),
            }
            for m in reversed(metrics)
        ],
        "logs": [
            {
                "id": l.id,
                "component": l.component,
                "level": l.level,
                "message": l.message,
                "error_code": l.error_code,
                "timestamp": l.timestamp.isoformat(),
            }
            for l in logs
        ],
        "anomalies": [
            {
                "id": a.id,
                "component": a.component,
                "metric_name": a.metric_name,
                "observed_value": a.observed_value,
                "expected_baseline": a.expected_baseline,
                "deviation_score": a.deviation_score,
                "severity": a.severity,
                "detection_method": a.detection_method,
                "explanation": a.explanation,
                "timestamp": a.timestamp.isoformat(),
            }
            for a in anomalies
        ],
        "early_warnings": early_warnings,
        "data_sources": [
            {
                "id": s.id,
                "name": s.name,
                "source_type": s.source_type,
                "trust_score": s.trust_score,
                "status": s.status,
            }
            for s in sources
        ],
    }


@router.post("/simulation/control")
async def control_simulation(
    req: SimControlRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(["Administrator", "Investigator"])),
):
    adapter = domain_registry.get(req.domain_key)
    if not adapter:
        raise HTTPException(status_code=404, detail="Domain not found")
    cfg = simulation_engine.get_or_create_config(db, req.domain_key)

    if req.action == "start":
        cfg.status = "running"
    elif req.action == "pause":
        cfg.status = "paused"
    elif req.action == "stop":
        cfg.status = "stopped"
    elif req.action == "reset":
        cfg.status = "stopped"
        cfg.active_scenario = "normal"
        db.query(Metric).filter(Metric.domain_key == req.domain_key).delete()
        db.query(LogEntry).filter(LogEntry.domain_key == req.domain_key).delete()
        db.query(Anomaly).filter(Anomaly.domain_key == req.domain_key).delete()
        dom = db.query(Domain).filter(Domain.key == req.domain_key).first()
        if dom:
            dom.status = "healthy"
    if req.scenario_key is not None:
        cfg.active_scenario = req.scenario_key
    if req.speed_multiplier is not None:
        cfg.speed_multiplier = max(0.25, min(10.0, req.speed_multiplier))
    if req.inject_missing_data is not None:
        cfg.inject_missing_data = req.inject_missing_data
    if req.inject_conflicting_signals is not None:
        cfg.inject_conflicting_signals = req.inject_conflicting_signals

    cfg.updated_at = datetime.now(timezone.utc)
    db.commit()

    step_out = None
    if req.action in ("start", "step"):
        step_out = simulation_engine.step_domain(db, req.domain_key, ticks=req.ticks)
        await ws_manager.broadcast(
            {
                "type": "telemetry_tick",
                "domain_key": req.domain_key,
                "scenario": cfg.active_scenario,
                "metrics_count": len(step_out["metrics"]),
                "anomalies_count": len(step_out["anomalies"]),
            }
        )

    record_audit(db, f"SIM_{req.action.upper()}", f"domain:{req.domain_key}", username=user.username, user_id=user.id)
    return {
        "domain_key": req.domain_key,
        "status": cfg.status,
        "active_scenario": cfg.active_scenario,
        "speed_multiplier": cfg.speed_multiplier,
        "step_result": step_out,
    }


# ---------- Investigations ----------
@router.post("/investigations/run")
async def trigger_investigation(
    req: RunInvestigationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(["Administrator", "Investigator"])),
):
    if not domain_registry.get(req.domain_key):
        raise HTTPException(status_code=404, detail="Domain not found")

    def _cb(event: Dict[str, Any]) -> None:
        ws_manager.broadcast_sync(event)

    detail = run_full_investigation(
        db=db,
        domain_key=req.domain_key,
        scenario_key=req.scenario_key,
        title=req.title,
        inject_missing=req.inject_missing,
        inject_conflicting=req.inject_conflicting,
        user_id=user.id,
        progress_cb=_cb,
    )
    await ws_manager.broadcast(
        {
            "type": "investigation_complete",
            "incident_id": detail["incident"]["id"],
            "incident_code": detail["incident"]["incident_code"],
            "domain_key": req.domain_key,
        }
    )
    record_audit(
        db,
        "RUN_INVESTIGATION",
        f"incident:{detail['incident']['incident_code']}",
        username=user.username,
        user_id=user.id,
        details={"domain": req.domain_key, "scenario": req.scenario_key},
    )
    return detail


@router.get("/investigations")
def list_investigations(
    domain_key: Optional[str] = None,
    severity: Optional[str] = None,
    search: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    favorites_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = _scope_incidents_query(db.query(Incident), current_user)
    if domain_key:
        q = q.filter(Incident.domain_key == domain_key)
    if severity:
        q = q.filter(Incident.severity == severity)
    if start_date:
        try:
            q = q.filter(Incident.detected_at >= datetime.fromisoformat(start_date))
        except ValueError:
            pass
    if end_date:
        try:
            q = q.filter(Incident.detected_at <= datetime.fromisoformat(end_date + "T23:59:59"))
        except ValueError:
            pass
    if favorites_only:
        favs = (current_user.preferences or {}).get("favorite_incidents", [])
        q = q.filter(Incident.id.in_(favs or [-1]))
    if search:
        like = f"%{search}%"
        q = q.filter(
            (Incident.title.ilike(like))
            | (Incident.incident_code.ilike(like))
            | (Incident.probable_root_cause.ilike(like))
        )
    incidents = q.order_by(Incident.detected_at.desc()).all()
    return {
        "incidents": [
            {
                "id": i.id,
                "incident_code": i.incident_code,
                "domain_key": i.domain_key,
                "title": i.title,
                "severity": i.severity,
                "status": i.status,
                "fingerprint": i.fingerprint,
                "tags": i.tags or [],
                "probable_root_cause": i.probable_root_cause,
                "confidence_score": i.confidence_score,
                "data_reliability_score": i.data_reliability_score,
                "priority_score": i.priority_score,
                "affected_components": i.affected_components or [],
                "detected_at": i.detected_at.isoformat() if i.detected_at else None,
            }
            for i in incidents
        ]
    }


@router.get("/investigations/compare")
def compare_investigations(
    left_id: int,
    right_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    try:
        return {
            "left": get_investigation_detail(db, left_id),
            "right": get_investigation_detail(db, right_id),
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/investigations/{incident_id}")
def get_investigation(incident_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    role_name = current_user.role.name if current_user.role else "Viewer"
    if role_name != "Administrator" and inc.user_id is not None and inc.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied to another user's private investigation.")
    return get_investigation_detail(db, incident_id)


@router.post("/investigations/{incident_id}/favorite")
def toggle_favorite(incident_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    prefs = dict(current_user.preferences or {"theme": "dark", "favorite_incidents": [], "dashboard_widgets": ["kpis", "severity", "recent", "domains"]})
    favs = list(prefs.get("favorite_incidents", []))
    if incident_id in favs:
        favs.remove(incident_id)
        is_fav = False
    else:
        favs.append(incident_id)
        is_fav = True
    prefs["favorite_incidents"] = favs
    current_user.preferences = prefs
    db.commit()
    return {"incident_id": incident_id, "is_favorite": is_fav, "favorite_incidents": favs}


@router.post("/investigations/{incident_id}/what-if")
def what_if(
    incident_id: int,
    req: WhatIfRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    try:
        return run_what_if_analysis(db, incident_id, req.excluded_metric)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/investigations/{incident_id}/chat")
def nl_chat(
    incident_id: int,
    req: ChatRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    try:
        return answer_natural_language_question(db, incident_id, req.question)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ---------- Cross-Domain, History, Feedback, Reports ----------
@router.get("/cross-domain")
def cross_domain_intelligence(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    recent = db.query(Anomaly).order_by(Anomaly.timestamp.desc()).limit(100).all()
    by_domain: Dict[str, List[Dict[str, Any]]] = {}
    for a in recent:
        by_domain.setdefault(a.domain_key, []).append(
            {"metric_name": a.metric_name, "component": a.component, "severity": a.severity}
        )
    correlations = detect_cross_domain_correlations(by_domain)
    return {"active_domains": list(by_domain.keys()), "correlations": correlations}


@router.get("/history")
def historical_incidents(
    domain_key: Optional[str] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    q = db.query(HistoricalIncident)
    if domain_key:
        q = q.filter(HistoricalIncident.domain_key == domain_key)
    rows = q.order_by(HistoricalIncident.occurred_at.desc()).all()
    return {
        "historical_incidents": [
            {
                "id": h.id,
                "incident_code": h.incident_code,
                "domain_key": h.domain_key,
                "title": h.title,
                "symptoms": h.symptoms or [],
                "root_cause": h.root_cause,
                "evidence_summary": h.evidence_summary or [],
                "affected_components": h.affected_components or [],
                "resolution_notes": h.resolution_notes,
                "human_verified": h.human_verified,
                "occurred_at": h.occurred_at.isoformat() if h.occurred_at else None,
            }
            for h in rows
        ]
    }


@router.post("/feedback")
def submit_feedback(
    req: FeedbackRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(["Administrator", "Investigator"])),
):
    inc = db.query(Incident).filter(Incident.id == req.incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    fb = HumanFeedback(
        incident_id=req.incident_id,
        user_id=user.id,
        verdict=req.verdict,
        corrected_root_cause=req.corrected_root_cause,
        notes=req.notes,
    )
    db.add(fb)
    db.commit()
    record_audit(db, "SUBMIT_FEEDBACK", f"incident:{inc.incident_code}", username=user.username, user_id=user.id)
    return {"message": "Human feedback recorded (read-only diagnosis memory updated; no auto-retraining)."}


@router.get("/feedback")
def list_feedback(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(HumanFeedback).order_by(HumanFeedback.created_at.desc()).all()
    return {
        "feedback": [
            {
                "id": f.id,
                "incident_id": f.incident_id,
                "verdict": f.verdict,
                "corrected_root_cause": f.corrected_root_cause,
                "notes": f.notes,
                "created_at": f.created_at.isoformat() if f.created_at else None,
            }
            for f in rows
        ]
    }


@router.get("/reports/{incident_id}/json")
def export_report_json(
    incident_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    detail = get_investigation_detail(db, incident_id)
    sess = detail.get("session") or {}
    payload = {
        "report_id": f"REP-{detail['incident']['incident_code']}",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "read_only_guarantee": "Level 1 Read-Only Diagnosis",
        "incident_code": detail["incident"]["incident_code"],
        "domain_name": detail["domain_name"],
        "title": detail["incident"]["title"],
        "severity": detail["incident"]["severity"],
        "status": detail["incident"]["status"],
        "probable_root_cause": detail["incident"]["probable_root_cause"],
        "confidence_score": sess.get("confidence_score", 0.0),
        "data_reliability_score": detail["incident"]["data_reliability_score"],
        "executive_summary": sess.get("executive_summary", ""),
        "beginner_explanation": sess.get("beginner_explanation", ""),
        "ten_questions": sess.get("ten_questions", {}),
        "symptom_clusters": sess.get("symptom_clusters", []),
        "silent_failures": sess.get("silent_failures", []),
        "hypotheses": detail.get("hypotheses", []),
        "evidence": detail.get("evidence", []),
        "timeline": sess.get("timeline", []),
        "blast_radius": sess.get("blast_radius", {}),
        "conflicts": sess.get("conflicts", []),
        "missing_evidence": sess.get("missing_evidence", []),
        "limitations": sess.get("limitations", []),
        "next_steps": sess.get("next_steps", []),
    }
    if sess.get("id"):
        db.add(
            GeneratedReport(
                report_code=f"RPT-{uuid.uuid4().hex[:8].upper()}",
                incident_id=incident_id,
                session_id=sess["id"],
                format="json",
                report_payload=payload,
                created_by=user.username,
            )
        )
        db.commit()
    return payload


@router.get("/reports/{incident_id}/pdf")
def export_report_pdf(
    incident_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    payload = export_report_json(incident_id, db, user)
    pdf_bytes = generate_pdf_report(payload)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={payload['incident_code']}_report.pdf"},
    )


@router.get("/reports/{incident_id}/csv")
def export_report_csv(
    incident_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    detail = get_investigation_detail(db, incident_id)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Evidence Code", "Source Type", "Component", "Summary", "Reliability", "Timestamp"])
    for ev in detail.get("evidence", []):
        writer.writerow([ev["evidence_code"], ev["source_type"], ev["component"], ev["summary"], ev["reliability_score"], ev["timestamp"]])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={detail['incident']['incident_code']}_evidence.csv"},
    )


# ---------- Notifications, Audit, Settings ----------
@router.get("/notifications")
def list_notifications(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(Notification).order_by(Notification.created_at.desc()).limit(25).all()
    return {
        "notifications": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "severity": n.severity,
                "domain_key": n.domain_key,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ]
    }


@router.get("/audit-logs")
def list_audit_logs(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(50).all()
    return {
        "audit_logs": [
            {
                "id": a.id,
                "username": a.username,
                "action": a.action,
                "resource": a.resource,
                "read_only_enforced": a.read_only_enforced,
                "timestamp": a.timestamp.isoformat(),
            }
            for a in rows
        ]
    }


@router.get("/settings/ai")
def get_ai_settings(_user: User = Depends(get_current_user)):
    return {
        "ai_provider": settings.AI_PROVIDER,
        "ai_model": settings.AI_MODEL,
        "ollama_model": settings.OLLAMA_MODEL,
        "read_only_mode": settings.READ_ONLY_MODE,
        "available_providers": ["deterministic", "ollama", "gemini", "openai"],
    }


@router.post("/settings/ai")
def update_ai_settings(
    req: AISettingsRequest,
    user: User = Depends(require_roles(["Administrator"])),
    db: Session = Depends(get_db),
):
    if req.ai_provider not in ("deterministic", "ollama", "gemini", "openai"):
        raise HTTPException(status_code=400, detail="Unsupported AI provider")
    settings.AI_PROVIDER = req.ai_provider
    record_audit(db, "UPDATE_AI_PROVIDER", req.ai_provider, username=user.username, user_id=user.id)
    return {"ai_provider": settings.AI_PROVIDER}


@router.get("/analytics")
def get_analytics(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    incidents = db.query(Incident).all()
    by_domain: Dict[str, int] = {}
    by_cause: Dict[str, int] = {}
    for i in incidents:
        by_domain[i.domain_key] = by_domain.get(i.domain_key, 0) + 1
        if i.probable_root_cause:
            short = i.probable_root_cause[:42]
            by_cause[short] = by_cause.get(short, 0) + 1

    execs = db.query(AgentExecution).all()
    agent_stats: Dict[str, Dict[str, float]] = {}
    for e in execs:
        s = agent_stats.setdefault(e.agent_name, {"count": 0, "total_ms": 0.0, "total_tokens": 0})
        s["count"] += 1
        s["total_ms"] += e.duration_ms
        s["total_tokens"] += e.tokens_used

    agent_perf = [
        {
            "agent": name,
            "avg_duration_ms": round(v["total_ms"] / max(1, v["count"]), 2),
            "total_tokens": int(v["total_tokens"]),
        }
        for name, v in agent_stats.items()
    ]

    avg_rel = round(sum(i.data_reliability_score for i in incidents) / len(incidents), 3) if incidents else 1.0
    return {
        "domain_comparison": [{"domain": k, "incidents": v} for k, v in by_domain.items()],
        "root_cause_distribution": [{"cause": k, "count": v} for k, v in by_cause.items()],
        "agent_performance": agent_perf,
        "average_data_reliability": avg_rel,
        "total_incidents_analyzed": len(incidents),
    }


@router.post("/domains/{domain_key}/thresholds")
def update_domain_thresholds(
    domain_key: str,
    req: ThresholdUpdateRequest,
    user: User = Depends(require_roles(["Administrator", "Investigator"])),
    db: Session = Depends(get_db),
):
    adapter = domain_registry.get(domain_key)
    if not adapter:
        raise HTTPException(status_code=404, detail="Domain not found")
    for m in adapter.metrics_spec:
        if m.name == req.metric_name:
            m.warn_threshold = req.warn_threshold
            m.crit_threshold = req.crit_threshold
            record_audit(
                db,
                "UPDATE_THRESHOLD",
                f"{domain_key}:{req.metric_name}",
                username=user.username,
                user_id=user.id,
                details={"warn": req.warn_threshold, "crit": req.crit_threshold},
            )
            return {"message": "Thresholds updated", "metric": req.metric_name, "warn": m.warn_threshold, "crit": m.crit_threshold}
    raise HTTPException(status_code=404, detail="Metric not found in domain")
