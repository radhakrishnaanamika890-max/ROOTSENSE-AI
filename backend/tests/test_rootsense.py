import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security.read_only import ReadOnlyViolationError, tool_registry


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_health_and_security(client: TestClient):
    r1 = client.get("/api/health")
    assert r1.status_code == 200
    assert r1.json()["read_only_mode"] is True

    r2 = client.get("/api/health/db")
    assert r2.status_code == 200
    assert r2.json()["status"] == "connected"

    r3 = client.get("/api/security/status")
    assert r3.status_code == 200
    assert r3.json()["read_only_enforced"] is True
    assert r3.json()["remediation_apis_enabled"] is False


def test_read_only_tool_registry_blocks_mutations():
    with pytest.raises(ReadOnlyViolationError):
        tool_registry.register_tool("restart_server", "Mutating tool", read_only=False)
    with pytest.raises(ReadOnlyViolationError):
        tool_registry.register_tool("exec_shell_cmd", "Forbidden shell", read_only=True)


def test_auth_and_rbac(client: TestClient):
    # Unauthenticated request must fail
    assert client.get("/api/domains").status_code == 401

    viewer_token = _login(client, "viewer", "Viewer@123")
    # Viewer can read domains
    r_dom = client.get("/api/domains", headers={"Authorization": f"Bearer {viewer_token}"})
    assert r_dom.status_code == 200
    assert len(r_dom.json()["domains"]) == 13

    # Viewer cannot run investigations
    r_run = client.post(
        "/api/investigations/run",
        json={"domain_key": "banking", "scenario_key": "payment_gateway_timeout"},
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert r_run.status_code == 403


@pytest.mark.parametrize(
    "domain_key,scenario_key",
    [
        ("banking", "payment_gateway_timeout"),
        ("it_operations", "api_latency_db_bottleneck"),
        ("manufacturing", "spindle_overheating_wear"),
    ],
)
def test_primary_domain_end_to_end_investigations(client: TestClient, domain_key: str, scenario_key: str):
    token = _login(client, "investigator", "Investigate@123")
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post(
        "/api/investigations/run",
        json={"domain_key": domain_key, "scenario_key": scenario_key},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()

    assert data["incident"]["domain_key"] == domain_key
    assert len(data["agent_executions"]) == 13
    assert len(data["hypotheses"]) >= 1
    assert len(data["evidence"]) >= 2
    assert data["session"]["confidence_score"] > 0.0
    assert len(data["session"]["timeline"]) >= 1
    assert len(data["session"]["blast_radius"]["graph"]["nodes"]) >= 3

    inc_id = data["incident"]["id"]

    # What-if analysis
    first_metric = data["evidence"][0]["provenance"].get("metric", "gateway_latency_ms")
    wi = client.post(f"/api/investigations/{inc_id}/what-if", json={"excluded_metric": first_metric}, headers=headers)
    assert wi.status_code == 200
    assert wi.json()["is_hypothetical"] is True

    # Natural language chat
    chat = client.post(
        f"/api/investigations/{inc_id}/chat",
        json={"question": "What is the blast radius and first abnormal signal?"},
        headers=headers,
    )
    assert chat.status_code == 200
    assert len(chat.json()["answer"]) > 10

    # Reports (JSON, PDF, CSV)
    r_json = client.get(f"/api/reports/{inc_id}/json", headers=headers)
    assert r_json.status_code == 200
    r_pdf = client.get(f"/api/reports/{inc_id}/pdf", headers=headers)
    assert r_pdf.status_code == 200
    assert r_pdf.content.startswith(b"%PDF")
    r_csv = client.get(f"/api/reports/{inc_id}/csv", headers=headers)
    assert r_csv.status_code == 200


def test_missing_data_and_conflicting_evidence(client: TestClient):
    token = _login(client, "investigator", "Investigate@123")
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.post(
        "/api/investigations/run",
        json={
            "domain_key": "banking",
            "scenario_key": "payment_gateway_timeout",
            "inject_missing": True,
            "inject_conflicting": True,
        },
        headers=headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["incident"]["data_reliability_score"] < 1.0
    assert len(data["session"]["conflicts"]) >= 1
    assert len(data["session"]["silent_failures"]) >= 1
    assert len(data["session"]["ten_questions"]) == 10


@pytest.mark.parametrize(
    "domain_key",
    [
        "healthcare",
        "agriculture",
        "energy",
        "logistics",
        "telecom",
        "smart_cities",
        "water",
        "buildings",
        "education",
        "aviation",
    ],
)
def test_all_secondary_domains_investigations(client: TestClient, domain_key: str):
    token = _login(client, "investigator", "Investigate@123")
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.post("/api/investigations/run", json={"domain_key": domain_key}, headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["incident"]["domain_key"] == domain_key
    assert len(data["agent_executions"]) == 13
    assert data["incident"]["priority_score"] > 0


def test_analytics_thresholds_cross_domain_and_feedback(client: TestClient):
    token = _login(client, "investigator", "Investigate@123")
    headers = {"Authorization": f"Bearer {token}"}

    # Analytics
    an = client.get("/api/analytics", headers=headers)
    assert an.status_code == 200
    assert an.json()["total_incidents_analyzed"] >= 1

    # Cross-domain (energy + manufacturing already ran above)
    cd = client.get("/api/cross-domain", headers=headers)
    assert cd.status_code == 200
    assert len(cd.json()["correlations"]) >= 1

    # Configurable thresholds
    th = client.post(
        "/api/domains/banking/thresholds",
        json={"metric_name": "gateway_latency_ms", "warn_threshold": 420.0, "crit_threshold": 850.0},
        headers=headers,
    )
    assert th.status_code == 200

    # Human feedback
    invs = client.get("/api/investigations", headers=headers).json()["incidents"]
    fb = client.post(
        "/api/feedback",
        json={"incident_id": invs[0]["id"], "verdict": "correct", "notes": "Verified in test"},
        headers=headers,
    )
    assert fb.status_code == 200


def test_agent_traceability_and_failure_handling(client: TestClient):
    from app.agents.workflow import MultiAgentInvestigator
    from app.domains.registry import domain_registry
    from app.database.session import SessionLocal

    token = _login(client, "investigator", "Investigate@123")
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.post(
        "/api/investigations/run",
        json={"domain_key": "banking", "scenario_key": "payment_gateway_timeout"},
        headers=headers,
    )
    assert resp.status_code == 200
    data = resp.json()

    # All 13 unique agents executed
    agent_names = {e["agent_name"] for e in data["agent_executions"]}
    assert len(agent_names) == 13

    # Every finding has traceable evidence_refs
    assert len(data["findings"]) >= 10
    for f in data["findings"]:
        assert isinstance(f["evidence_refs"], list)
        assert len(f["evidence_refs"]) >= 1

    # Verify _execute_agent handles an agent exception gracefully without crashing
    db = SessionLocal()
    try:
        inv = MultiAgentInvestigator(db, domain_registry.get("banking"))
        def _boom():
            raise RuntimeError("Simulated sensor parser crash")
        out = inv._execute_agent({"session_id": 1}, 3, "Log Investigation Agent", "Test failure", {}, _boom)
        assert out["agent_executions"][0]["status"] == "failed"
        assert out["agent_errors"][0]["agent_name"] == "Log Investigation Agent"
        assert "Simulated sensor parser crash" in out["agent_errors"][0]["error"]
    finally:
        db.close()


def test_live_simulation_and_historical_memory(client: TestClient):
    token = _login(client, "investigator", "Investigate@123")
    headers = {"Authorization": f"Bearer {token}"}

    # Simulation lifecycle: start -> step -> pause -> stop -> reset
    r_start = client.post(
        "/api/simulation/control",
        json={"domain_key": "banking", "action": "start", "scenario_key": "payment_gateway_timeout", "ticks": 2},
        headers=headers,
    )
    assert r_start.status_code == 200
    assert r_start.json()["status"] == "running"
    assert len(r_start.json()["step_result"]["metrics"]) >= 2

    r_step = client.post(
        "/api/simulation/control",
        json={"domain_key": "banking", "action": "step", "ticks": 1},
        headers=headers,
    )
    assert r_step.status_code == 200
    assert len(r_step.json()["step_result"]["anomalies"]) >= 1

    r_mon = client.get("/api/monitoring/banking", headers=headers)
    assert r_mon.status_code == 200
    assert len(r_mon.json()["metrics"]) >= 3

    for action, expected in [("pause", "paused"), ("stop", "stopped"), ("reset", "stopped")]:
        r_act = client.post("/api/simulation/control", json={"domain_key": "banking", "action": action}, headers=headers)
        assert r_act.status_code == 200
        assert r_act.json()["status"] == expected

    # Historical memory retrieval
    r_hist = client.get("/api/history?domain_key=banking", headers=headers)
    assert r_hist.status_code == 200
    assert len(r_hist.json()["historical_incidents"]) >= 1
