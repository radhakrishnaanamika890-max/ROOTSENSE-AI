# ROOTSENSE AI — Security & Read-Only Guarantee

ROOTSENSE AI is strictly **Level 1 – Read-Only Diagnosis**:
- **No Remediation APIs**: Zero endpoints exist to restart services, modify infrastructure, alter machine settings, execute shell commands, initiate financial transfers, or make clinical/patient diagnoses.
- **Read-Only Tool Registry**: `AgentToolRegistry` (`backend/app/security/read_only.py`) enforces `read_only=True` and blocks any tool name containing mutating prefixes (`exec`, `restart`, `modify`, `delete`, `remediate`, `pay`, `prescribe`, etc.).
- **Authentication & RBAC**: JWT bearer tokens + bcrypt password hashing; mutating/simulation endpoints require `Administrator` or `Investigator` roles.
- **Rate Limiting & Audit Trail**: `RateLimitMiddleware` protects endpoints against abuse, and `AuditLog` records every login, simulation, investigation, threshold update, and feedback submission.
