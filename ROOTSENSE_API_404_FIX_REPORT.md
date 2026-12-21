# ROOTSENSE AI — Registration API 404 Fix Report

**Date:** 2026-12-20  
**Frontend URL:** `http://localhost:5180`  
**Backend URL:** `http://127.0.0.1:8010`  

---

## 1. Actual Root Cause

- FastAPI registers authentication endpoints under `router = APIRouter(prefix="/api")` in `backend/app/api/routes.py` (`POST /api/auth/register`, `POST /api/auth/login`, etc.), included in `backend/app/main.py` via `app.include_router(router)`.
- On this host, port `8000` was occupied by another local application, while **ROOTSENSE AI** backend ran on port `8010` (`127.0.0.1:8010/api/health` -> `{"app": "ROOTSENSE AI", "status": "healthy"}`).
- `frontend/vite.config.ts` previously defaulted `apiTarget = process.env.VITE_API_TARGET || 'http://127.0.0.1:8000'` and `server.port = 5173`. When Vite ran on port `5180` without `VITE_API_TARGET` explicitly set, relative requests like `POST /api/auth/register` were proxied to the unrelated application on port `8000`, which returned `404 Not Found`.

---

## 2. Files Modified

1. `frontend/vite.config.ts`
   - Updated default `apiTarget` to `process.env.VITE_API_TARGET || 'http://127.0.0.1:8010'`.
   - Updated default `server.port` to `5180`.
   - Preserved `/api` and `/ws` proxy rules without duplicating `/api`.
2. `backend/app/core/config.py`
   - Updated `APP_BASE_URL` default from `http://localhost:5173` to `http://localhost:5180`.

---

## 3. Exact API Route & Proxy Configuration

- **Frontend Call (`frontend/src/services/api.ts`)**: `fetch('/api/auth/register', { method: 'POST', ... })`
- **Vite Proxy (`frontend/vite.config.ts`)**:
  - `server.port`: `5180`
  - `'/api'` -> `http://127.0.0.1:8010` (`changeOrigin: true`)
  - `'/ws'` -> `ws://127.0.0.1:8010` (`ws: true`)
- **Backend Route (`backend/app/api/routes.py`)**: `POST /api/auth/register`

---

## 4. Test Results

### Direct Auth Endpoint Verification (`http://127.0.0.1:8010`)
All 12 endpoints verified with expected HTTP status codes:
- `POST /api/auth/register` (fresh email) -> `200`
- `POST /api/auth/register` (duplicate email) -> `400`
- `POST /api/auth/register` (invalid email) -> `422`
- `POST /api/auth/login` -> `200`
- `GET /api/auth/me` -> `200` (`email_verified: false`)
- `GET /api/investigations` (unauthenticated) -> `401`
- `GET /api/investigations` (authenticated) -> `200`
- `GET /api/investigations/9999999` (non-existent) -> `404`
- `POST /api/auth/resend-verification` -> `200`
- `POST /api/auth/verify-email` (invalid token) -> `400`
- `POST /api/auth/forgot-password` -> `200`
- `POST /api/auth/reset-password` (invalid token) -> `400`
- `POST /api/auth/refresh` -> `200`
- `POST /api/auth/logout` -> `200`

### Browser Validation (`http://localhost:5180` -> proxied to `8010`)
- Registered fresh user `fresh.qa.user2026.1797748786270@example.com` (`Full Name: Fresh QA User`): `POST http://localhost:5180/api/auth/register` returned **200 OK** (no 404).
- Signed in with the newly registered credentials: `POST http://localhost:5180/api/auth/login` returned **200 OK**, Overview dashboard loaded.
- Opened **User Profile & Preferences**: verified `Fresh QA User`, `fresh.qa.user2026.1797748786270@example.com`, `Unverified` badge, and `Investigator` role.
- Clicked **Sign Out**: `POST http://localhost:5180/api/auth/logout` returned **200 OK**, returned to Login screen.
- Browser console errors: **0**.

### Regression Suite
- **Backend `pytest -v`**: **29 passed in 22.40s** (0 failed, existing database preserved).
- **Frontend `npm run build` (`tsc -b && vite build`)**: **0 TypeScript errors**, built in **5.09s**.

---

## 5. Startup Commands

### Backend (Port 8010)
```powershell
cd C:\Users\ADMIN\.gemini\antigravity\scratch\rootsense-ai\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8010
```

### Frontend (Port 5180)
```powershell
cd C:\Users\ADMIN\.gemini\antigravity\scratch\rootsense-ai\frontend
npm run dev
```
Open `http://localhost:5180`.
