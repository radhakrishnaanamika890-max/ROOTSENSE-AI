from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.domains.registry import domain_registry
from app.models.db_models import (
    DataSource,
    DependencyRelationship,
    Domain,
    HistoricalIncident,
    Notification,
    Role,
    SimulationConfiguration,
    User,
)
from app.security.auth import hash_password


def seed_database(db: Session) -> None:
    # 1. Roles
    roles_data = [
        ("Administrator", "Full read-only platform administration, user management, and configuration", ["read", "investigate", "simulate", "feedback", "admin"]),
        ("Investigator", "Run investigations, trigger simulations, submit feedback, and export reports", ["read", "investigate", "simulate", "feedback"]),
        ("Viewer", "Read-only access to dashboards, incidents, and reports", ["read"]),
    ]
    role_map = {}
    for name, desc, perms in roles_data:
        r = db.query(Role).filter(Role.name == name).first()
        if not r:
            r = Role(name=name, description=desc, permissions=perms)
            db.add(r)
            db.flush()
        role_map[name] = r

    # 2. Demo Users
    demo_users = [
        ("admin", "admin@rootsense.ai", "Alex Mercer (Admin)", "Admin@123", "Administrator"),
        ("investigator", "investigator@rootsense.ai", "Priya Nair (Lead Investigator)", "Investigate@123", "Investigator"),
        ("viewer", "viewer@rootsense.ai", "Jordan Lee (Ops Viewer)", "Viewer@123", "Viewer"),
    ]
    for uname, email, full_name, pwd, rname in demo_users:
        if not db.query(User).filter(User.username == uname).first():
            db.add(
                User(
                    username=uname,
                    email=email,
                    full_name=full_name,
                    password_hash=hash_password(pwd),
                    role_id=role_map[rname].id,
                    is_active=True,
                    email_verified=True,
                )
            )

    # 3. Domains, Data Sources, Dependencies, Simulation Configs
    for adapter in domain_registry.list_all():
        if not db.query(Domain).filter(Domain.key == adapter.key).first():
            db.add(
                Domain(
                    key=adapter.key,
                    name=adapter.name,
                    tier=adapter.tier,
                    description=adapter.description,
                    status="healthy",
                    config={"metrics_count": len(adapter.metrics_spec), "components_count": len(adapter.components)},
                )
            )
        if not db.query(SimulationConfiguration).filter(SimulationConfiguration.domain_key == adapter.key).first():
            db.add(SimulationConfiguration(domain_key=adapter.key, status="stopped", active_scenario="normal"))

        if db.query(DataSource).filter(DataSource.domain_key == adapter.key).count() == 0:
            for stype, trust in [("metrics", 0.96), ("logs", 0.93), ("events", 0.95)]:
                db.add(
                    DataSource(
                        domain_key=adapter.key,
                        name=f"{adapter.key}-{stype}-stream",
                        source_type=stype,
                        trust_score=trust,
                        status="active",
                    )
                )

        if db.query(DependencyRelationship).filter(DependencyRelationship.domain_key == adapter.key).count() == 0:
            for edge in adapter.dependencies:
                db.add(
                    DependencyRelationship(
                        domain_key=adapter.key,
                        source_component=edge.source,
                        target_component=edge.target,
                        relationship_type=edge.relationship_type,
                        criticality=edge.criticality,
                    )
                )

    # 4. Historical Incident Memory
    now = datetime.now(timezone.utc)
    hist_samples = [
        (
            "HIST-901",
            "banking",
            "Acquiring Gateway Timeout Spike",
            ["gateway_latency_ms", "transaction_failure_rate_pct", "payment_queue_length"],
            "Payment gateway connection timeout",
            ["Gateway P95 latency > 1400ms", "GW_CONN_TIMEOUT in payment-gateway logs"],
            ["payment-gateway", "transaction-processor", "payment-api"],
            "Verified external gateway TLS handshake degradation; traffic rerouted manually by ops.",
            now - timedelta(days=14),
        ),
        (
            "HIST-902",
            "it_operations",
            "Order Service DB Connection Exhaustion",
            ["db_query_latency_ms", "db_connection_pool_pct", "api_response_latency_ms"],
            "Database connection pool exhaustion and slow query lock contention",
            ["PG_POOL_EXHAUSTED errors", "DB pool at 98%"],
            ["postgres-primary", "order-service", "api-gateway"],
            "Long-running reporting query held row locks; terminated manually by DBA.",
            now - timedelta(days=9),
        ),
        (
            "HIST-903",
            "manufacturing",
            "CNC Line A Spindle Thermal Runaway",
            ["machine_temperature_c", "equipment_vibration_mms", "production_output_uph"],
            "CNC spindle bearing wear causing friction overheating and output drop",
            ["Spindle temp 95°C", "RMS vibration 8.8 mm/s"],
            ["cnc-spindle-01", "conveyor-line-a"],
            "Maintenance replaced worn front spindle bearing during scheduled window.",
            now - timedelta(days=5),
        ),
    ]
    for code, dkey, title, syms, rc, evs, comps, notes, ts in hist_samples:
        if not db.query(HistoricalIncident).filter(HistoricalIncident.incident_code == code).first():
            db.add(
                HistoricalIncident(
                    incident_code=code,
                    domain_key=dkey,
                    title=title,
                    symptoms=syms,
                    root_cause=rc,
                    evidence_summary=evs,
                    affected_components=comps,
                    resolution_notes=notes,
                    human_verified=True,
                    occurred_at=ts,
                )
            )

    if db.query(Notification).count() == 0:
        db.add(
            Notification(
                title="ROOTSENSE AI Ready (Level 1 Read-Only)",
                message="All 13 domain adapters and 13 investigation agents initialized with Read-Only Enforcement active.",
                severity="info",
            )
        )

    db.commit()
