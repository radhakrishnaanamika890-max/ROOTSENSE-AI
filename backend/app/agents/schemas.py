from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AgentExecutionRecord(BaseModel):
    agent_name: str
    agent_order: int
    task: str
    status: str = "completed"  # completed | failed
    input_summary: Dict[str, Any] = Field(default_factory=dict)
    structured_output: Dict[str, Any] = Field(default_factory=dict)
    output_summary: str = ""
    duration_ms: float = 0.0
    tokens_used: int = 0
    error_message: Optional[str] = None


class TraceableFinding(BaseModel):
    agent_name: str
    category: str
    title: str
    details: str
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_refs: List[str] = Field(default_factory=list)


class ObservationOutput(BaseModel):
    metrics_count: int
    logs_count: int
    events_count: int
    reliability_score: float
    reliability_warnings: List[str]
    silent_failures_count: int


class AnomalyDetectionOutput(BaseModel):
    anomalies_count: int
    critical_count: int
    affected_metrics: List[str]
    methods_used: List[str]


class LogInvestigationOutput(BaseModel):
    error_count: int
    warn_count: int
    error_codes: List[str]
    affected_components: List[str]


class MetricsInvestigationOutput(BaseModel):
    deviations_count: int
    top_deviations: List[str]


class DependencyAnalysisOutput(BaseModel):
    nodes_count: int
    edges_count: int
    cascading_paths_count: int
    origin_component: str


class TemporalCorrelationOutput(BaseModel):
    timeline_events_count: int
    first_abnormal_component: Optional[str]
    symptom_clusters_count: int
