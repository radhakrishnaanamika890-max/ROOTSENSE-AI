# ROOTSENSE AI — Public Email Authentication & Premium UI Upgrade Report

**Date:** 2026-12-20  
**Project Root:** `C:\Users\ADMIN\.gemini\antigravity\scratch\rootsense-ai`  
**Security Posture:** Level 1 – Read-Only Diagnosis Preserved  

---

## 1. Files Changed & Created

### Backend
- `backend/app/core/config.py`: Added `REFRESH_TOKEN_EXPIRE_DAYS`, `REMEMBER_ME_DAYS`, and `SMTP_*` / `APP_BASE_URL` settings.
- `backend/.env.example`: Documented optional SMTP environment variables.
- `backend/app/models/db_models.py`: Extended `User` (`email_verified`, `terms_accepted_at`, `preferences`), `Incident` (`user_id`), and added `RefreshToken`, `EmailVerificationToken`, and `PasswordResetToken`.
- `backend/app/database/migrations.py` *(new)*: Idempotent schema migration helper preserving existing SQLite/PostgreSQL data on startup.
- `backend/app/main.py`: Wired `run_schema_migrations(engine)` into FastAPI lifespan startup.
- `backend/app/security/email_service.py` *(new)*: Configurable SMTP email delivery with safe fallback notice when unconfigured and zero secret/token logging.
- `backend/app/security/auth.py`: Added email format validation, password strength validation, secure token generation/SHA-256 hashing, `AuthRateLimiter` (login & resend limits), and email-or-username JWT resolution.
- `backend/app/services/seed_service.py`: Marked seeded accounts `email_verified=True`.
- `backend/app/services/investigation_service.py`: Persisted `user_id` on new incidents for user isolation.
- `backend/app/api/routes.py`: Implemented `/api/auth/register`, `/api/auth/login`, `/api/auth/refresh`, `/api/auth/logout`, `/api/auth/logout-all`, `/api/auth/verify-email`, `/api/auth/resend-verification`, `/api/auth/forgot-password`, `/api/auth/reset-password`, `/api/auth/change-password`, `/api/auth/preferences`, `/api/investigations/{id}/favorite`, date-range/favorites filtering, and non-admin user isolation (`_scope_incidents_query`).
- `backend/tests/test_auth_upgrade.py` *(new)*: Added comprehensive auth, verification, refresh rotation, reset, user isolation, and rate-limit tests.

### Frontend
- `frontend/src/types/index.ts`: Added `email_verified`, `created_at`, `last_login`, and `preferences` on `User`.
- `frontend/src/services/api.ts`: Added access + refresh token management, automatic 401 refresh retry, auth/profile/preferences/favorite API methods, and date-range query params.
- `frontend/src/context/AuthContext.tsx`: Updated `login(email, password, rememberMe)`, `logout` (revoking refresh token), `logoutAll`, and `refreshUser`.
- `frontend/src/components/LoginPage.tsx`: Replaced demo-credential login with a split-screen enterprise auth experience (animated LangGraph network SVG + glassmorphic Login, Registration with password strength meter & terms acceptance, Email Verification, Forgot Password, and Reset Password views).
- `frontend/src/utils/domainThemes.ts` *(new)*: Defined domain-specific accent colors, badges, and ambient gradient auras for all 13 operational domains.
- `frontend/src/pages/ProfilePage.tsx` *(new)*: Added User Profile (avatar, full name, email, verification badge, created/last-login timestamps, role, change password, logout all sessions, theme toggle, and favorite incidents).
- `frontend/src/components/Sidebar.tsx`: Linked sidebar user card to `profile`.
- `frontend/src/pages/SecondaryPages.tsx`: Added date-range filtering (`startDate`, `endDate`) and favorites starring/filtering to `IncidentHistoryPage`.
- `frontend/src/index.css`: Added `html.light` theme overrides with readable surface/text contrast.
- `frontend/src/App.tsx`: Integrated active 13-domain visual themes, Dark/Light mode toggle, Global Search modal (`Escape` + click close), loading skeletons, and `ProfilePage`.

---

## 2. Database Migrations
Idempotent startup migrations in `backend/app/database/migrations.py` inspect existing tables and add:
- `users.email_verified` (`BOOLEAN DEFAULT 0`)
- `users.terms_accepted_at` (`DATETIME`)
- `users.preferences` (`JSON DEFAULT '{}'`)
- `incidents.user_id` (`INTEGER`)
New tables (`refresh_tokens`, `email_verification_tokens`, `password_reset_tokens`) are created via `Base.metadata.create_all(bind=engine)`.

---

## 3. Authentication & Security Workflow
1. **Public Registration**: Validates email format, password strength (8+ chars with letters + number/symbol), password confirmation, and terms acceptance; rejects duplicate emails (`400`); hashes password with `bcrypt`; assigns `Investigator` role (never `Administrator`); generates an expiring SHA-256-hashed verification token; sends via SMTP if configured or returns a clear unconfigured-SMTP notice without falsely marking `email_verified=True`.
2. **Login & Refresh Tokens**: Rate-limited (`10` attempts / `5m` -> `429`), returns generic `"Invalid email or password"` (`401`) to prevent enumeration, issues 30-minute JWT access tokens + rotating refresh tokens (`7d` or `30d` with Remember Me).
3. **Password Reset & Change Password**: Expiring reset tokens (`1h`) and password updates revoke all active refresh tokens for that user.
4. **User Isolation & RBAC**: Non-admin users can only access their own investigations (`user_id == current_user.id`) or shared baseline records (`user_id IS NULL`), receiving `403` on other users' private investigations.

---

## 4. Test Results

### Backend (`.\.venv\Scripts\pytest.exe -v`)
- **29 passed in 34.19s** (0 failed, 0 skipped) across `test_auth_upgrade.py`, `test_production_validation.py`, and `test_rootsense.py`.
- Verified: public registration validation, duplicate/invalid email rejection, bcrypt storage, non-admin default role, email verification & single-use token enforcement, refresh token rotation & logout revocation, password reset, user data isolation (`403`), login rate limiting (`429`), all 13 domains, 13-agent LangGraph pipeline, cross-domain correlation, read-only security, and PDF/JSON/CSV exports.

### Frontend (`npm run build` = `tsc -b && vite build`)
- **0 TypeScript errors**, **built in 9.24s** (`dist/index.html`, `dist/assets/index-F4EZj3Ub.css`, `dist/assets/index-C13_nO2z.js`).

### Real Browser Validation (`http://localhost:5180` -> backend `8010`)
- Verified split-screen Login with **no** default demo credential buttons, public registration of `elena.vance.qa@example.com` with `Strong` password meter, Verify Email screen with unverified state + SMTP notice, login into Overview, User Profile (`Unverified` badge, `Investigator` role), Global Search filtering, Dark/Light theme toggle (`PUT /api/auth/preferences`), **DEMO 1 • BANKING** (`RS-1171`), and Sign Out (`POST /api/auth/logout`), with **0 console errors** and **0 HTTP 4xx/5xx API failures**.
- Fixed two minor UX findings discovered during browser QA (`Escape` key closing Global Search modal in `App.tsx`, and Light Mode surface contrast in `index.css`), followed by a clean re-run of both `npm run build` and `pytest -v`.

---

## 5. Known Limitations
1. **Live SMTP Delivery**: Tested with unconfigured SMTP (verifying clear server notice and unverified state); live email delivery to an external inbox requires setting `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, and `SMTP_FROM` in `backend/.env`.
2. **External LLMs & PostgreSQL**: External Ollama/Gemini/OpenAI live API calls and PostgreSQL were not tested in this local environment.

---

## 6. Exact Local Startup Commands

### Backend
```powershell
cd C:\Users\ADMIN\.gemini\antigravity\scratch\rootsense-ai\backend
.\.venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

### Frontend
```powershell
cd C:\Users\ADMIN\.gemini\antigravity\scratch\rootsense-ai\frontend
npm run dev
```
Open `http://localhost:5173` and create an account via **Create account** (or sign in with an existing account).
