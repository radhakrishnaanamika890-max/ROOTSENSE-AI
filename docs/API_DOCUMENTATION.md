# ROOTSENSE AI — API Documentation

All private endpoints require a `Bearer <JWT>` token obtained via `POST /api/auth/login`.

## Health & Security
- `GET /api/health` — API health and `read_only_mode` status.
- `GET /api/health/db` — Database connectivity check.
- `GET /api/security/status` — Level 1 Read-Only enforcement summary.
- `GET /api/security/tools` — Lists registered read-only agent tools.

## Authentication
- `POST /api/auth/login` — Authenticate with username & password.
- `POST /api/auth/register` — Register a new `Viewer` user.
- `GET /api/auth/me` — Current authenticated user profile.

## Domains, Simulation & Monitoring
- `GET /api/domains` — List all 13 domain adapters and status.
- `GET /api/domains/{domain_key}` — Domain metrics, scenarios, and knowledge base.
- `POST /api/domains/{domain_key}/thresholds` — Update metric warn/crit thresholds.
- `GET /api/monitoring/{domain_key}` — Metrics, logs, anomalies, early warnings, data reliability, silent failures.
- `POST /api/simulation/control` — Start, pause, stop, reset, step, or configure scenario & fault injection.

## Investigations & Intelligence
- `POST /api/investigations/run` — Launch the 13-agent LangGraph investigation pipeline.
- `GET /api/investigations` — Search & filter incidents.
- `GET /api/investigations/{incident_id}` — Full session, 13-agent trace, hypotheses, evidence, timeline, blast radius, 10-Q matrix.
- `POST /api/investigations/{incident_id}/what-if` — Counterfactual scenario comparison.
- `POST /api/investigations/{incident_id}/chat` — Natural language Q&A grounded in incident evidence.
- `GET /api/investigations/compare` — Side-by-side incident comparison.
- `GET /api/cross-domain` — Cross-domain anomaly correlation.
- `GET /api/analytics` — Domain comparison, root cause distribution, agent performance.

## Reports, Feedback & Audit
- `GET /api/reports/{incident_id}/json` | `/pdf` | `/csv`
- `POST /api/feedback`, `GET /api/feedback`
- `GET /api/history`, `GET /api/notifications`, `GET /api/audit-logs`
- `WS /ws/live` — Real-time telemetry & agent execution stream.
