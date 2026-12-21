# ROOTSENSE AI — 13-Agent LangGraph Workflow

Orchestrated via `langgraph.graph.StateGraph` in `backend/app/agents/workflow.py`:

1. **Observation Agent** — Validates telemetry, computes Data Reliability Score, and detects Silent Failures.
2. **Anomaly Detection Agent** — Threshold + Z-score + Isolation Forest anomaly detection.
3. **Log Investigation Agent** — Clusters ERROR/CRITICAL/WARN logs and extracts error codes.
4. **Metrics Investigation Agent** — Ranks top metric deviations against baselines.
5. **Dependency Analysis Agent** — Builds NetworkX directed graph & maps component topology.
6. **Temporal Correlation Agent** — Orders anomalies/logs/events chronologically, identifies first abnormal signal & symptom clusters.
7. **Root Cause Investigation Agent** — Scores domain KB patterns + human feedback boosts; flags unknown patterns if unmatched.
8. **Evidence Validation Agent** — Assigns provenance, checks conflicts/disagreements, and flags missing evidence.
9. **Impact Analysis Agent** — Computes blast radius (direct/indirect affected components & cascading paths).
10. **Historical Memory Agent** — Retrieves similar past incidents by symptom overlap.
11. **Confidence Evaluation Agent** — Calculates explainable heuristic confidence with missing/conflict penalties.
12. **Investigation Report Agent** — Generates executive summary, beginner explanation, and 10-question diagnostic matrix.
13. **Investigation Review Agent** — Audits completeness; conditionally routes incomplete investigations back to `evidence_validation` once for re-verification before completion.
