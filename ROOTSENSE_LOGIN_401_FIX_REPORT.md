# ROOTSENSE AI — Login 401 Unauthorized Investigation & Fix Report

**Date:** 2026-12-21  
**Frontend URL:** `http://localhost:5180`  
**Backend URL:** `http://127.0.0.1:8010`  

---

## 1. Investigation Findings

1. **Audit Log & Database Inspection (`backend/rootsense.db`)**:
   - Inspected `users` and `audit_logs` tables (preserving all existing accounts).
   - Recent `USER_LOGIN_FAILED` entries (`akash@gmail.com` at `08:39:49`, `717824i340@kce.ac.in` at `08:35:27`) occurred **prior** to `USER_REGISTER` for those same emails (`08:40:06`, `08:35:48`), meaning login was attempted before account creation—correctly returning `401 Unauthorized` (`"Invalid email or password"`).
   - Registered accounts (e.g., `radhakrishnaanamika890@gmail.com`, `elena.vance.qa@example.com`) store valid `bcrypt` (`$2b$12$`) password hashes and authenticate with `200 OK` when given the matching password.
2. **Hardening & UX Gaps Identified**:
   - **Bcrypt 72-Byte Guard**: `bcrypt` raises `ValueError` on passwords > 72 UTF-8 bytes; added explicit `422` validation in `validate_password_strength()` (`backend/app/security/auth.py`).
   - **Unverified Account Resend Flow on Login**: Added an `"Unverified account? Verify / Resend email"` link directly on the Login view (`frontend/src/components/LoginPage.tsx`) so unverified users can immediately verify or resend their verification email without weakening authentication or auto-verifying accounts.

---

## 2. Files Modified

1. `backend/app/security/auth.py` — Added `len(password.encode("utf-8")) > 72` validation (`422`) in `validate_password_strength()`.
2. `frontend/src/components/LoginPage.tsx` — Added `"Unverified account? Verify / Resend email"` link on the Login card while preserving generic `"Invalid email or password"` messages to prevent account enumeration.

---

## 3. Verification Results

### All 10 Login & Auth Scenarios (`http://localhost:5180` -> `127.0.0.1:8010`)
- `1_register` (`POST /api/auth/register`): `200 OK`
- `2_login_unverified` (`POST /api/auth/login` with correct credentials): `200 OK` (`email_verified: False`)
- `3_wrong_password` (`POST /api/auth/login` with wrong password): `401 Unauthorized` (`"Invalid email or password"`)
- `4_unknown_email` (`POST /api/auth/login` with unknown email): `401 Unauthorized` (`"Invalid email or password"`)
- `5_unverified_handling`: Account remains `email_verified: False` until token validation.
- `6_verified_login` (after `POST /api/auth/verify-email`): `200 OK` (`email_verified: True`)
- `7_10_profile` (`GET /api/auth/me` authenticated / unauthenticated): `200 OK` / `401 Unauthorized`
- `8_refresh` (`POST /api/auth/refresh`): `200 OK`
- `9_logout` (`POST /api/auth/logout`): `200 OK`

### Live Browser Validation (`http://localhost:5180`)
- Verified `"Unverified account? Verify / Resend email"` link is visible on the Login screen.
- Tested invalid password (`WrongPass123!`) for `elena.vance.qa@example.com`: `POST /api/auth/login` returned `401` and displayed `"Invalid email or password"`.
- Tested valid existing registered account (`elena.vance.qa@example.com` / `StrongPass123!`): `POST /api/auth/login` returned **`200 OK`**, Overview loaded, **User Profile & Preferences** loaded cleanly (`Elena Vance`, `Investigator`, `Unverified` badge), and **Sign Out** (`POST /api/auth/logout` -> `200 OK`) returned to Login with **0 console errors**.

### Regression Suite
- **Backend `pytest -v`**: **33 passed in 27.54s** (existing database preserved).
- **Frontend `npm run build` (`tsc -b && vite build`)**: **0 TypeScript errors**, built in **6.94s**.
