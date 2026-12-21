from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.detection.detector import detect_anomalies_for_metrics
from app.domains.registry import domain_registry
from app.models.db_models import (
    Anomaly,
    EventRecord,
    LogEntry,
    Metric,
    Signal,
    SimulationConfiguration,
)


class SimulationEngine:
    """
    In-process lightweight simulation engine for all 13 domains.
    Generates synthetic time-series metrics, logs, events, and anomaly signals.
    """

    def __init__(self) -> None:
        self._tick_counters: Dict[str, int] = {}

    def get_or_create_config(self, db: Session, domain_key: str) -> SimulationConfiguration:
        cfg = (
            db.query(SimulationConfiguration)
            .filter(SimulationConfiguration.domain_key == domain_key)
            .first()
        )
        if not cfg:
            cfg = SimulationConfiguration(
                domain_key=domain_key,
                status="stopped",
                speed_multiplier=1.0,
                active_scenario="normal",
            )
            db.add(cfg)
            db.commit()
            db.refresh(cfg)
        return cfg

    def step_domain(
        self,
        db: Session,
        domain_key: str,
        scenario_override: Optional[str] = None,
        ticks: int = 1,
        inject_missing: bool = False,
        inject_conflicting: bool = False,
    ) -> Dict[str, Any]:
        adapter = domain_registry.get(domain_key)
        if not adapter:
            raise ValueError(f"Unknown domain: {domain_key}")

        cfg = self.get_or_create_config(db, domain_key)
        scenario_key = scenario_override or cfg.active_scenario or "normal"
        use_missing = inject_missing or cfg.inject_missing_data
        use_conflict = inject_conflicting or cfg.inject_conflicting_signals

        base_idx = self._tick_counters.get(domain_key, 0)
        now = datetime.now(timezone.utc)

        all_metrics: List[Dict[str, Any]] = []
        all_logs: List[Dict[str, Any]] = []
        all_events: List[Dict[str, Any]] = []
        all_anomalies: List[Dict[str, Any]] = []

        # Fetch recent metric history for Isolation Forest / Z-score
        recent_rows = (
            db.query(Metric)
            .filter(Metric.domain_key == domain_key)
            .order_by(Metric.timestamp.desc())
            .limit(120)
            .all()
        )
        history_map: Dict[str, List[float]] = {}
        for r in reversed(recent_rows):
            history_map.setdefault(r.name, []).append(r.value)

        for t in range(ticks):
            tick_ts = now - timedelta(seconds=(ticks - 1 - t) * 15)
            tick_data = adapter.generate_tick(
                scenario_key=scenario_key,
                tick_index=base_idx + t,
                inject_missing=use_missing,
                inject_conflicting=use_conflict,
                base_time=tick_ts,
            )

            for m in tick_data["metrics"]:
                db.add(Metric(**m))
                db.add(
                    Signal(
                        domain_key=domain_key,
                        component=m["component"],
                        signal_type="metric",
                        metric_name=m["name"],
                        value=m["value"],
                        unit=m["unit"],
                        severity="normal",
                        timestamp=m["timestamp"],
                        raw_payload={"baseline": m["baseline"]},
                    )
                )
                history_map.setdefault(m["name"], []).append(m["value"])
                all_metrics.append(m)

            for lg in tick_data["logs"]:
                db.add(LogEntry(**lg))
                all_logs.append(lg)

            for ev in tick_data["events"]:
                db.add(EventRecord(**ev))
                all_events.append(ev)

            detected = detect_anomalies_for_metrics(adapter, tick_data["metrics"], history_map)
            for an in detected:
                db.add(Anomaly(**an))
                all_anomalies.append(an)

        self._tick_counters[domain_key] = base_idx + ticks
        db.commit()

        return {
            "domain_key": domain_key,
            "scenario": scenario_key,
            "ticks_generated": ticks,
            "metrics": all_metrics,
            "logs": all_logs,
            "events": all_events,
            "anomalies": all_anomalies,
        }


simulation_engine = SimulationEngine()
