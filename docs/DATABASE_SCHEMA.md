# ROOTSENSE AI — Database Schema

Default database: SQLite (`rootsense.db`) via SQLAlchemy ORM (PostgreSQL supported via `DATABASE_URL`).

## Tables
- `roles`, `users` — RBAC (`Administrator`, `Investigator`, `Viewer`) with bcrypt password hashes.
- `domains`, `data_sources`, `dependency_relationships` — 13 domain definitions, source trust scores, and component topology.
- `signals`, `metrics`, `logs`, `events`, `anomalies` — Time-series telemetry and detected anomalies.
- `incidents`, `investigation_sessions` — Incident metadata, fingerprint, priority score, confidence breakdown, timeline, blast radius, symptom clusters, silent failures, 10-question matrix.
- `agent_executions`, `agent_findings`, `root_cause_hypotheses`, `evidence_records` — Full 13-agent trace, ranked hypotheses, and evidence provenance.
- `historical_incidents`, `human_feedback` — Past incident memory and investigator feedback.
- `audit_logs`, `simulation_configurations`, `generated_reports`, `notifications` — Security audit trail, simulation state, report archive, and alerts.
