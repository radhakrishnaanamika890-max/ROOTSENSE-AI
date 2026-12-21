from datetime import datetime, timedelta, timezone
import time
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient

from app.agents.workflow import MultiAgentInvestigator
from app.core.ai_provider import AIProviderClient
from app.core.config import settings
from app.database.session import SessionLocal
from app.domains.registry import domain_registry
from app.main import app
from app.models.db_models import Incident, InvestigationSession


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> str:
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200
    return r.json()["access_token"]


def test_ai_provider_fallback_and_secret_redaction():
    # 1. Deterministic mode
    det = AIProviderClient(provider="deterministic")
    r_det = det.reason("sys", "usr", lambda: {"executive_summary": "ok"}, expect_json=True)
    assert r_det.provider_used == "deterministic"
    assert r_det.fallback_used is False

    # 2. Unavailable Ollama (bad port) -> clean fallback
    orig_url = settings.OLLAMA_BASE_URL
    orig_retries = settings.AI_MAX_RETRIES
    settings.OLLAMA_BASE_URL = "http://127.0.0.1:19999"
    settings.AI_MAX_RETRIES = 0
    try:
        ol = AIProviderClient(provider="ollama")
        ol.timeout = 1
        r_ol = ol.reason("sys", "usr", lambda: {"executive_summary": "fallback"}, expect_json=True)
        assert r_ol.provider_used == "deterministic"
        assert r_ol.fallback_used is True
    finally:
        settings.OLLAMA_BASE_URL = orig_url
        settings.AI_MAX_RETRIES = orig_retries

    # 3. Gemini invalid key -> fallback & secret NEVER exposed in error
    fake_secret = "AIzaSyTEST_SECRET_DO_NOT_LEAK_12345"
    orig_gem = settings.GEMINI_API_KEY
    settings.GEMINI_API_KEY = fake_secret
    settings.AI_MAX_RETRIES = 0
    try:
        gem = AIProviderClient(provider="gemini")
        gem.timeout = 2
        r_gem = gem.reason("sys", "usr", lambda: {"executive_summary": "gem-fallback"}, expect_json=True)
        assert r_gem.provider_used == "deterministic"
        assert r_gem.fallback_used is True
        assert fake_secret not in (r_gem.error or "")
        assert fake_secret not in r_gem.content
    finally:
        settings.GEMINI_API_KEY = orig_gem
        settings.AI_MAX_RETRIES = orig_retries

    # 4. OpenAI missing key -> fallback
    orig_oai = settings.OPENAI_API_KEY
    settings.OPENAI_API_KEY = ""
    try:
        oai = AIProviderClient(provider="openai")
        r_oai = oai.reason("sys", "usr", lambda: {"executive_summary": "oai-fallback"}, expect_json=True)
        assert r_oai.provider_used == "deterministic"
        assert r_oai.fallback_used is True
    finally:
        settings.OPENAI_API_KEY = orig_oai


def test_unseen_synthetic_scenario_and_symptom_vs_root_cause():
    db = SessionLocal()
    try:
        adapter = domain_registry.get("it_operations")
        now = datetime.now(timezone.utc)
        # Unseen synthetic signal: postgres-primary degrades FIRST, api-gateway degrades 20s later (symptom)
        metrics = [
            {"domain_key": "it_operations", "component": "postgres-primary", "name": "db_query_latency_ms", "value": 480.0, "baseline": 25.0, "unit": "ms", "timestamp": now - timedelta(seconds=30)},
            {"domain_key": "it_operations", "component": "postgres-primary", "name": "db_connection_pool_pct", "value": 97.0, "baseline": 45.0, "unit": "%", "timestamp": now - timedelta(seconds=25)},
            {"domain_key": "it_operations", "component": "api-gateway", "name": "api_response_latency_ms", "value": 1100.0, "baseline": 120.0, "unit": "ms", "timestamp": now - timedelta(seconds=5)},
        ]
        logs = [
            {"domain_key": "it_operations", "component": "postgres-primary", "level": "ERROR", "error_code": "PG_POOL_EXHAUSTED", "message": "Connection pool full", "timestamp": now - timedelta(seconds=20)},
        ]
        events = []

        inc = Incident(incident_code=f"RS-UNSEEN-{int(time.time())}", domain_key="it_operations", title="Unseen DB Cascade", severity="critical", status="investigating")
        db.add(inc)
        db.flush()
        sess = InvestigationSession(session_code=f"INV-UNSEEN-{int(time.time())}", incident_id=inc.id, domain_key="it_operations", status="running")
        db.add(sess)
        db.commit()

        inv = MultiAgentInvestigator(db, adapter)
        state = inv.run(inc, sess, metrics, logs, events)

        first_sig = state["timeline_data"]["first_abnormal_signal"]
        assert first_sig["component"] == "postgres-primary"
        assert "Database" in state["hypotheses"][0]["cause_name"]
        assert state["confidence_data"]["uncertainty_level"] in ("low", "moderate", "high")
        # Every finding links to actual evidence
        for f in state["findings"]:
            assert len(f["evidence_refs"]) >= 1
    finally:
        db.close()


def test_incomplete_evidence_and_low_confidence():
    db = SessionLocal()
    try:
        adapter = domain_registry.get("banking")
        now = datetime.now(timezone.utc)
        # Only 1 anomalous metric, 0 logs, 7 missing metrics -> low confidence & explicit uncertainty
        metrics = [
            {"domain_key": "banking", "component": "atm-network", "name": "atm_availability_pct", "value": 89.0, "baseline": 99.2, "unit": "%", "timestamp": now},
        ]
        inc = Incident(incident_code=f"RS-LOW-{int(time.time())}", domain_key="banking", title="Sparse Telemetry Test", severity="medium", status="investigating")
        db.add(inc)
        db.flush()
        sess = InvestigationSession(session_code=f"INV-LOW-{int(time.time())}", incident_id=inc.id, domain_key="banking", status="running")
        db.add(sess)
        db.commit()

        inv = MultiAgentInvestigator(db, adapter)
        state = inv.run(inc, sess, metrics, [], [])
        assert state["reliability_score"] < 0.85
        assert state["confidence_data"]["confidence_score"] < 0.70
        assert state["confidence_data"]["uncertainty_level"] in ("moderate", "high")
        assert len(state["limitations"]) >= 1
    finally:
        db.close()


def test_cross_domain_energy_affecting_manufacturing_and_it(client: TestClient):
    token = _login(client, "investigator", "Investigate@123")
    headers = {"Authorization": f"Bearer {token}"}

    # Trigger Energy, Manufacturing, and IT Operations anomalies
    for dk, sc in [
        ("energy", "transformer_thermal_overload"),
        ("manufacturing", "power_sag_bottleneck"),
        ("it_operations", "network_packet_loss"),
    ]:
        r = client.post("/api/simulation/control", json={"domain_key": dk, "action": "step", "scenario_key": sc, "ticks": 2}, headers=headers)
        assert r.status_code == 200

    cd = client.get("/api/cross-domain", headers=headers)
    assert cd.status_code == 200
    corrs = cd.json()["correlations"]
    pairs = {(c["source_domain"], c["target_domain"]) for c in corrs}
    assert ("energy", "manufacturing") in pairs
    assert ("energy", "it_operations") in pairs
    for c in corrs:
        assert "NOT proven causation" in c["causation_disclaimer"]


def test_security_invalid_tokens_and_input_validation(client: TestClient):
    # Invalid bearer token -> 401
    r_bad = client.get("/api/domains", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert r_bad.status_code == 401

    # Invalid registration input (short password) -> 422
    r_val = client.post("/api/auth/register", json={"username": "ab", "email": "x@y.com", "password": "123"})
    assert r_val.status_code == 422

    # No secrets leaked in AI settings or security status
    token = _login(client, "admin", "Admin@123")
    r_ai = client.get("/api/settings/ai", headers={"Authorization": f"Bearer {token}"})
    assert r_ai.status_code == 200
    assert "GEMINI_API_KEY" not in r_ai.text and "OPENAI_API_KEY" not in r_ai.text


def test_performance_concurrent_investigations(client: TestClient):
    token = _login(client, "investigator", "Investigate@123")
    headers = {"Authorization": f"Bearer {token}"}

    t0 = time.perf_counter()
    domains = ["banking", "it_operations", "manufacturing", "energy", "telecom"]

    def _run_one(dk: str):
        return client.post("/api/investigations/run", json={"domain_key": dk}, headers=headers)

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(_run_one, domains))
    elapsed = time.perf_counter() - t0

    for r in results:
        assert r.status_code == 200
    # 5 full 13-agent investigations should complete well under 15 seconds on CPU
    assert elapsed < 15.0

    t_api = time.perf_counter()
    r_ov = client.get("/api/overview", headers=headers)
    api_ms = (time.perf_counter() - t_api) * 1000
    assert r_ov.status_code == 200
    assert api_ms < 1000.0
