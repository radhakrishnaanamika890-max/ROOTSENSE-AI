# ROOTSENSE AI
**One Intelligence Platform. Multiple Domains. Evidence-Driven Root Cause Discovery.**

ROOTSENSE AI is an enterprise-grade, **Level 1 – Read-Only Diagnosis** multi-agent AI platform that monitors operational signals across 13 domains, detects anomalies, orchestrates 13 specialized LangGraph agents, correlates evidence, ranks probable root causes, evaluates explainable confidence, computes blast radius, and generates downloadable PDF/JSON/CSV investigation reports.

## Security Guarantee (Level 1 – Read-Only Diagnosis)
- **Zero Auto-Remediation**: No repair APIs, no infrastructure mutation, no command execution, no financial transactions, no clinical/patient diagnosis.
- **Read-Only Tool Registry**: Agents only access read-only observation and analytical tools.
- **Authentication & RBAC**: JWT + bcrypt with `Administrator`, `Investigator`, and `Viewer` roles.

## Seeded Demo Credentials
| Role | Username | Password |
|---|---|---|
| Administrator | `admin` | `Admin@123` |
| Investigator | `investigator` | `Investigate@123` |
| Viewer | `viewer` | `Viewer@123` |

## Local Installation & Execution

### 1. Backend (FastAPI + LangGraph + SQLite)
```powershell
cd backend
.\.venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + TypeScript + Vite + Tailwind)
```powershell
cd frontend
npm run dev
```
Open `http://localhost:5173` in your browser.

### 3. Run Tests & Production Build
```powershell
# Backend tests
cd backend
.\.venv\Scripts\pytest.exe -v

# Frontend TypeScript & production build
cd frontend
npm run build
```
