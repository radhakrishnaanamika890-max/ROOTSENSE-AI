from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import random
from typing import Any, Dict, List, Optional


@dataclass
class MetricSpec:
    name: str
    component: str
    unit: str
    baseline: float
    std: float
    warn_threshold: float
    crit_threshold: float
    higher_is_worse: bool = True
    min_val: float = 0.0
    max_val: Optional[float] = None


@dataclass
class DependencyEdge:
    source: str
    target: str
    relationship_type: str = "depends_on"
    criticality: float = 0.85


@dataclass
class KnowledgePattern:
    pattern_id: str
    cause_name: str
    category: str
    symptoms: List[str]
    primary_components: List[str]
    log_keywords: List[str]
    explanation: str
    recommended_checks: List[str]


@dataclass
class ScenarioSpec:
    key: str
    name: str
    description: str
    severity: str
    root_cause_hint: str
    metric_shifts: Dict[str, Dict[str, float]]  # metric_name -> {"offset": x, "mult": y, "drift": z}
    log_templates: List[Dict[str, str]]  # {"component": ..., "level": ..., "message": ..., "error_code": ...}
    event_templates: List[Dict[str, str]]  # {"component": ..., "event_type": ..., "title": ...}
    first_abnormal_component: str


@dataclass
class DomainAdapter:
    key: str
    name: str
    tier: str  # primary | secondary
    description: str
    overview: str
    metrics_spec: List[MetricSpec]
    components: List[str]
    dependencies: List[DependencyEdge]
    scenarios: Dict[str, ScenarioSpec]
    knowledge_base: List[KnowledgePattern]
    read_only_notice: str = "Level 1 Read-Only Diagnosis: Monitoring & analysis only."
    data_sources: List[Dict[str, Any]] = field(default_factory=list)

    def generate_tick(
        self,
        scenario_key: str = "normal",
        tick_index: int = 0,
        inject_missing: bool = False,
        inject_conflicting: bool = False,
        base_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        ts = base_time or datetime.now(timezone.utc)
        scenario = self.scenarios.get(scenario_key)
        metrics_out: List[Dict[str, Any]] = []
        logs_out: List[Dict[str, Any]] = []
        events_out: List[Dict[str, Any]] = []

        for idx, spec in enumerate(self.metrics_spec):
            # Simulate optional missing data on one sensor
            if inject_missing and idx == 1:
                continue

            noise = random.gauss(0, spec.std)
            val = spec.baseline + noise

            if scenario and spec.name in scenario.metric_shifts:
                shift = scenario.metric_shifts[spec.name]
                mult = shift.get("mult", 1.0)
                offset = shift.get("offset", 0.0)
                drift = shift.get("drift", 0.0) * max(1, tick_index)
                val = (spec.baseline * mult) + offset + drift + noise

            # Optional conflicting signal injection (e.g. a downstream metric appears unusually healthy or spikes oppositely)
            if inject_conflicting and idx == len(self.metrics_spec) - 1:
                val = spec.baseline * (0.85 if spec.higher_is_worse else 1.15)

            val = max(spec.min_val, val)
            if spec.max_val is not None:
                val = min(spec.max_val, val)

            metrics_out.append(
                {
                    "domain_key": self.key,
                    "component": spec.component,
                    "name": spec.name,
                    "value": round(val, 3),
                    "baseline": spec.baseline,
                    "unit": spec.unit,
                    "timestamp": ts + timedelta(seconds=idx * 2),
                }
            )

        if scenario:
            for i, lt in enumerate(scenario.log_templates):
                logs_out.append(
                    {
                        "domain_key": self.key,
                        "component": lt["component"],
                        "level": lt.get("level", "ERROR"),
                        "message": lt["message"],
                        "error_code": lt.get("error_code", "ERR_ANOMALY"),
                        "timestamp": ts + timedelta(seconds=i * 3),
                        "context": {"scenario": scenario_key, "tick": tick_index},
                    }
                )
            if tick_index == 0 or tick_index % 3 == 0:
                for i, et in enumerate(scenario.event_templates):
                    events_out.append(
                        {
                            "domain_key": self.key,
                            "component": et["component"],
                            "event_type": et.get("event_type", "alert"),
                            "title": et["title"],
                            "details": {"scenario": scenario_key, "tick": tick_index},
                            "timestamp": ts + timedelta(seconds=i),
                        }
                    )
        else:
            # Normal baseline log
            logs_out.append(
                {
                    "domain_key": self.key,
                    "component": self.components[0] if self.components else self.key,
                    "level": "INFO",
                    "message": f"Routine telemetry heartbeat nominal for {self.name}",
                    "error_code": None,
                    "timestamp": ts,
                    "context": {"scenario": "normal", "tick": tick_index},
                }
            )

        return {"metrics": metrics_out, "logs": logs_out, "events": events_out}

    def to_summary(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "name": self.name,
            "tier": self.tier,
            "description": self.description,
            "overview": self.overview,
            "read_only_notice": self.read_only_notice,
            "components": self.components,
            "metrics_count": len(self.metrics_spec),
            "metrics": [
                {
                    "name": m.name,
                    "component": m.component,
                    "unit": m.unit,
                    "baseline": m.baseline,
                    "warn_threshold": m.warn_threshold,
                    "crit_threshold": m.crit_threshold,
                    "higher_is_worse": m.higher_is_worse,
                }
                for m in self.metrics_spec
            ],
            "scenarios": [
                {
                    "key": s.key,
                    "name": s.name,
                    "description": s.description,
                    "severity": s.severity,
                }
                for s in self.scenarios.values()
            ],
            "knowledge_base": [
                {
                    "pattern_id": k.pattern_id,
                    "cause_name": k.cause_name,
                    "category": k.category,
                    "symptoms": k.symptoms,
                    "primary_components": k.primary_components,
                    "explanation": k.explanation,
                    "recommended_checks": k.recommended_checks,
                }
                for k in self.knowledge_base
            ],
        }
