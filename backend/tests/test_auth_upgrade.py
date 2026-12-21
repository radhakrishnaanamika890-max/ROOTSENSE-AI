import uuid
import pytest
from fastapi.testclient import TestClient

from app.database.session import SessionLocal
from app.main import app
from app.models.db_models import User


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_instant_registration_validation_and_role_safety(client: TestClient):
    uid = uuid.uuid4().hex[:6]
    email = f"alice_{uid}@example.com"

    # Invalid email -> 422
    r_bad_email = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice",
            "email": "not-an-email",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "accept_terms": True,
        },
    )
    assert r_bad_email.status_code == 422

    # Weak password -> 422
    r_weak = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice",
            "email": email,
            "password": "short",
            "confirm_password": "short",
            "accept_terms": True,
        },
    )
    assert r_weak.status_code == 422

    # Mismatched password -> 422
    r_mismatch = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice",
            "email": email,
            "password": "Password123!",
            "confirm_password": "Password999!",
            "accept_terms": True,
        },
    )
    assert r_mismatch.status_code == 422

    # Valid registration -> Investigator (never Admin), immediately issues access + refresh tokens
    r_ok = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Researcher",
            "email": email,
            "password": "Password123!",
            "confirm_password": "Password123!",
            "accept_terms": True,
        },
    )
    assert r_ok.status_code == 200, r_ok.text
    data = r_ok.json()
    assert data["role"] == "Investigator"
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["user"]["email"] == email

    # Immediate access to /api/auth/me with issued JWT
    r_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert r_me.status_code == 200
    assert r_me.json()["email"] == email

    # Password stored as bcrypt hash, not plaintext
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.email == email).first()
        assert u is not None
        assert u.password_hash != "Password123!"
        assert u.password_hash.startswith("$2")
    finally:
        db.close()

    # Duplicate email -> 400
    r_dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Duplicate",
            "email": email,
            "password": "Password123!",
            "confirm_password": "Password123!",
            "accept_terms": True,
        },
    )
    assert r_dup.status_code == 400


def test_login_refresh_logout_password_change_and_admin_reset(client: TestClient):
    uid = uuid.uuid4().hex[:6]
    email = f"bob_{uid}@example.com"

    r_reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Bob Ops",
            "email": email,
            "password": "Password123!",
            "confirm_password": "Password123!",
            "accept_terms": True,
        },
    )
    assert r_reg.status_code == 200

    # Wrong password -> 401
    assert client.post("/api/auth/login", json={"email": email, "password": "WrongPassword!"}).status_code == 401

    # Immediate login with email + refresh token rotation + logout
    r_login = client.post("/api/auth/login", json={"email": email, "password": "Password123!", "remember_me": True})
    assert r_login.status_code == 200
    acc = r_login.json()["access_token"]
    ref = r_login.json()["refresh_token"]

    r_ref = client.post("/api/auth/refresh", json={"refresh_token": ref})
    assert r_ref.status_code == 200
    new_ref = r_ref.json()["refresh_token"]
    assert new_ref != ref
    assert client.post("/api/auth/refresh", json={"refresh_token": ref}).status_code == 401

    # Change password (authenticated)
    r_chg = client.post(
        "/api/auth/change-password",
        json={"current_password": "Password123!", "new_password": "ChangedPass456!", "confirm_password": "ChangedPass456!"},
        headers={"Authorization": f"Bearer {acc}"},
    )
    assert r_chg.status_code == 200
    assert client.post("/api/auth/login", json={"email": email, "password": "ChangedPass456!"}).status_code == 200

    # Logout revokes refresh token
    r_login2 = client.post("/api/auth/login", json={"email": email, "password": "ChangedPass456!"})
    acc2, ref2 = r_login2.json()["access_token"], r_login2.json()["refresh_token"]
    assert client.post("/api/auth/logout", json={"refresh_token": ref2}, headers={"Authorization": f"Bearer {acc2}"}).status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": ref2}).status_code == 401

    # Non-admin cannot call admin-reset-password (403)
    assert (
        client.post(
            "/api/auth/admin-reset-password",
            json={"email": email, "new_password": "AdminReset789!"},
            headers={"Authorization": f"Bearer {acc2}"},
        ).status_code
        == 403
    )

    # Admin can reset user password
    admin_tok = client.post("/api/auth/login", json={"email": "admin", "password": "Admin@123"}).json()["access_token"]
    r_adm = client.post(
        "/api/auth/admin-reset-password",
        json={"email": email, "new_password": "AdminReset789!"},
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert r_adm.status_code == 200
    assert client.post("/api/auth/login", json={"email": email, "password": "AdminReset789!"}).status_code == 200


def test_existing_unverified_and_verified_accounts_can_login(client: TestClient):
    # Existing seeded account
    r_seeded = client.post("/api/auth/login", json={"email": "investigator@rootsense.ai", "password": "Investigate@123"})
    assert r_seeded.status_code == 200

    # Existing previously-unverified account in rootsense.db (e.g. elena.vance.qa@example.com if present)
    db = SessionLocal()
    try:
        elena = db.query(User).filter(User.email == "elena.vance.qa@example.com").first()
    finally:
        db.close()
    if elena:
        r_el = client.post("/api/auth/login", json={"email": "elena.vance.qa@example.com", "password": "StrongPass123!"})
        assert r_el.status_code == 200


def test_user_data_isolation_and_login_rate_limit(client: TestClient):
    uid = uuid.uuid4().hex[:6]
    email_a = f"usera_{uid}@example.com"
    email_b = f"userb_{uid}@example.com"

    tok_a = client.post(
        "/api/auth/register",
        json={"full_name": email_a, "email": email_a, "password": "Password123!", "confirm_password": "Password123!", "accept_terms": True},
    ).json()["access_token"]
    tok_b = client.post(
        "/api/auth/register",
        json={"full_name": email_b, "email": email_b, "password": "Password123!", "confirm_password": "Password123!", "accept_terms": True},
    ).json()["access_token"]

    r_inv = client.post(
        "/api/investigations/run",
        json={"domain_key": "banking", "scenario_key": "payment_gateway_timeout"},
        headers={"Authorization": f"Bearer {tok_a}"},
    )
    assert r_inv.status_code == 200
    inc_id = r_inv.json()["incident"]["id"]

    assert client.get(f"/api/investigations/{inc_id}", headers={"Authorization": f"Bearer {tok_b}"}).status_code == 403
    b_ids = {i["id"] for i in client.get("/api/investigations", headers={"Authorization": f"Bearer {tok_b}"}).json()["incidents"]}
    assert inc_id not in b_ids

    rl_email = f"ratelimit_{uid}@example.com"
    for _ in range(10):
        r_fail = client.post("/api/auth/login", json={"email": rl_email, "password": "WrongPassword!"})
        assert r_fail.status_code == 401
        assert r_fail.json()["detail"] == "Invalid email or password"

    assert client.post("/api/auth/login", json={"email": rl_email, "password": "WrongPassword!"}).status_code == 429
