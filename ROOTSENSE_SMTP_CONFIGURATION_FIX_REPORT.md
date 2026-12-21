# ROOTSENSE AI — SMTP Configuration Detection Fix Report

**Date:** 2026-12-21  
**Project Root:** `C:\Users\ADMIN\.gemini\antigravity\scratch\rootsense-ai`  

---

## 1. Actual Root Cause

1. **`backend/.env` Did Not Exist on Disk**: Inspection confirmed `backend/.env` (`False`) and root `.env` (`False`) were not created yet, and no `SMTP_*` environment variables were set in the shell.
2. **Relative `env_file=".env"` Path in `backend/app/core/config.py`**: `SettingsConfigDict(env_file=".env")` used a relative path, so launching `uvicorn` from any working directory other than `backend/` would fail to locate `backend/.env` even once created.
3. **Missing Field Diagnostics & Duplicate UI Alert Boxes**:
   - `GET /api/health/smtp` did not list `missing_fields` to show which specific variables were unset.
   - `frontend/src/components/LoginPage.tsx` displayed both a green `info` box and an amber `smtpNotice` box simultaneously when SMTP was unconfigured.

---

## 2. Files Modified

1. `backend/app/core/config.py`
   - Resolved `ENV_FILE_PATH = Path(__file__).resolve().parents[2] / ".env"` explicitly so `backend/.env` is always loaded regardless of the terminal's current working directory.
2. `backend/app/security/email_service.py`
   - Added `get_missing_smtp_fields()` and included `"missing_fields"` in `get_smtp_health()` (never exposing `SMTP_PASSWORD` or `SMTP_USERNAME`).
3. `frontend/src/components/LoginPage.tsx`
   - Updated `handleRegister` and `handleResend` to show **one** clear alert: green `info` only when `email_delivery.sent === true`, or a single amber `smtpNotice` when SMTP is unconfigured or delivery fails.
4. `backend/tests/test_smtp_verification.py`
   - Added assertions verifying `ENV_FILE_PATH` resolves to `backend/.env` and `GET /api/health/smtp` accurately reports `missing_fields` without exposing secrets.

---

## 3. `GET /api/health/smtp` Response

### Current Unconfigured Response (`backend/.env` absent)
```json
{
  "smtp_configured": false,
  "missing_fields": ["SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM_EMAIL"],
  "smtp_host": null,
  "smtp_port": 587,
  "smtp_use_tls": true,
  "smtp_from_name": "ROOTSENSE AI",
  "has_username": false,
  "has_password": false
}
```
*(When `backend/.env` is populated with valid `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, and `SMTP_FROM_EMAIL`, `smtp_configured` becomes `true` and `missing_fields` becomes `[]`.)*

---

## 4. Test & Build Results

- **Backend `pytest -v`**: **33 passed in 32.21s** (0 failed; existing database and accounts preserved).
- **Frontend `npm run build` (`tsc -b && vite build`)**: **0 TypeScript errors**, built in **10.38s**.
- **Real Gmail Delivery Status**: **Not executed in this environment** because `backend/.env` containing your Gmail address and 16-character App Password does not exist on disk yet.

---

## 5. Next Step to Enable Real Gmail Delivery

1. Create `C:\Users\ADMIN\.gemini\antigravity\scratch\rootsense-ai\backend\.env` (copy from `backend/.env.example`) with your Gmail address and 16-character Google App Password (no spaces):
   ```env
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USERNAME=your_gmail_address@gmail.com
   SMTP_PASSWORD=your16charapppwd
   SMTP_FROM_EMAIL=your_gmail_address@gmail.com
   SMTP_FROM_NAME=ROOTSENSE AI
   SMTP_USE_TLS=true
   APP_BASE_URL=http://localhost:5180
   ```
2. Restart the backend on port `8010`:
   ```powershell
   cd C:\Users\ADMIN\.gemini\antigravity\scratch\rootsense-ai\backend
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8010
   ```
3. Confirm `http://127.0.0.1:8010/api/health/smtp` shows `"smtp_configured": true, "missing_fields": []`, then register a fresh user at `http://localhost:5180`.
