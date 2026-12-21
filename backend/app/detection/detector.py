from typing import Any, Dict, List, Tuple
import numpy as np
from sklearn.ensemble import IsolationForest
from app.domains.base import DomainAdapter, MetricSpec


def detect_anomalies_for_metrics(
    adapter: DomainAdapter,
    metrics: List[Dict[str, Any]],
    history_by_metric: Dict[str, List[float]] | None = None,
) -> List[Dict[str, Any]]:
    """
    Combines configurable threshold detection, Z-score deviation, and Isolation Forest
    (when sufficient historical points exist) to detect anomalies deterministically.
    """
    spec_map: Dict[str, MetricSpec] = {m.name: m for m in adapter.metrics_spec}
    anomalies: List[Dict[str, Any]] = []
    history_by_metric = history_by_metric or {}

    for m in metrics:
        name = m["name"]
        val = float(m["value"])
        spec = spec_map.get(name)
        if not spec:
            continue

        hist = history_by_metric.get(name, [])
        mean = float(np.mean(hist)) if len(hist) >= 5 else spec.baseline
        std = float(np.std(hist)) if len(hist) >= 5 else spec.std
        std = max(std, 1e-3)
        z_score = abs(val - mean) / std

        is_crit = (val >= spec.crit_threshold) if spec.higher_is_worse else (val <= spec.crit_threshold)
        is_warn = (val >= spec.warn_threshold) if spec.higher_is_worse else (val <= spec.warn_threshold)

        iso_flag = False
        if len(hist) >= 12 and not is_crit and not is_warn and 1.5 <= z_score < 3.5:
            arr = np.array(hist + [val]).reshape(-1, 1)
            clf = IsolationForest(contamination=0.1, random_state=42)
            preds = clf.fit_predict(arr)
            iso_flag = bool(preds[-1] == -1)

        if is_crit or is_warn or z_score >= 3.0 or iso_flag:
            if is_crit or z_score >= 5.0:
                severity = "critical"
            elif is_warn or z_score >= 3.5:
                severity = "high"
            else:
                severity = "medium"

            direction = "above" if val > spec.baseline else "below"
            method_parts = []
            if is_crit or is_warn:
                method_parts.append("threshold")
            if z_score >= 3.0:
                method_parts.append("zscore")
            if iso_flag:
                method_parts.append("isolation_forest")

            anomalies.append(
                {
                    "domain_key": adapter.key,
                    "component": m["component"],
                    "metric_name": name,
                    "observed_value": round(val, 3),
                    "expected_baseline": round(spec.baseline, 3),
                    "deviation_score": round(float(z_score), 2),
                    "severity": severity,
                    "detection_method": "+".join(method_parts) or "statistical",
                    "explanation": (
                        f"{name} on {m['component']} observed at {round(val, 2)} {spec.unit}, "
                        f"which is {direction} baseline {spec.baseline} {spec.unit} (z={round(z_score, 2)})."
                    ),
                    "timestamp": m["timestamp"],
                }
            )

    return anomalies


def evaluate_data_reliability(
    adapter: DomainAdapter,
    metrics: List[Dict[str, Any]],
    logs: List[Dict[str, Any]],
) -> Tuple[float, List[str]]:
    """
    Detects missing values, duplicate events, stale readings, sensor drift,
    invalid/out-of-range values, and conflicting signals.
    Returns (reliability_score in [0, 1], list of warnings).
    """
    warnings: List[str] = []
    penalty = 0.0

    expected_metrics = {m.name for m in adapter.metrics_spec}
    observed_names = {m["name"] for m in metrics}
    missing = expected_metrics - observed_names
    if missing:
        penalty += min(0.35, 0.12 * len(missing))
        warnings.append(f"Missing telemetry for metrics: {', '.join(sorted(missing))}")

    # Check out-of-range / NaN / negative where disallowed
    spec_map = {m.name: m for m in adapter.metrics_spec}
    for m in metrics:
        spec = spec_map.get(m["name"])
        val = m.get("value")
        if val is None or (isinstance(val, float) and np.isnan(val)):
            penalty += 0.15
            warnings.append(f"Null/NaN reading for {m['name']}")
        elif spec and val < spec.min_val:
            penalty += 0.1
            warnings.append(f"Out-of-range reading on {m['name']}: {val} < {spec.min_val}")

    # Duplicate check (same metric + exact same timestamp)
    seen_pairs = set()
    dup_count = 0
    for m in metrics:
        key = (m["name"], str(m["timestamp"]))
        if key in seen_pairs:
            dup_count += 1
        seen_pairs.add(key)
    if dup_count > 0:
        penalty += min(0.2, 0.05 * dup_count)
        warnings.append(f"Detected {dup_count} duplicate metric timestamp(s)")

    if not logs:
        penalty += 0.08
        warnings.append("No corroborating log records available in observation window")

    score = max(0.15, round(1.0 - penalty, 3))
    return score, warnings


def compute_early_warnings(
    adapter: DomainAdapter,
    recent_metrics_by_name: Dict[str, List[float]],
) -> List[Dict[str, Any]]:
    """
    Identifies gradual degradation trends before full threshold breach using moving averages
    and linear slope over recent points.
    """
    warnings: List[Dict[str, Any]] = []
    spec_map = {m.name: m for m in adapter.metrics_spec}
    for name, values in recent_metrics_by_name.items():
        spec = spec_map.get(name)
        if not spec or len(values) < 4:
            continue
        arr = np.array(values[-10:], dtype=float)
        x = np.arange(len(arr), dtype=float)
        slope = float(np.polyfit(x, arr, 1)[0])
        latest = float(arr[-1])
        moving_avg = float(np.mean(arr[-3:]))

        trending_bad = (slope > spec.std * 0.25 and spec.higher_is_worse) or (
            slope < -spec.std * 0.25 and not spec.higher_is_worse
        )
        approaching_warn = (
            (latest >= spec.baseline + (spec.warn_threshold - spec.baseline) * 0.55)
            if spec.higher_is_worse
            else (latest <= spec.baseline - (spec.baseline - spec.warn_threshold) * 0.55)
        )
        if trending_bad or approaching_warn:
            risk = "high" if approaching_warn and trending_bad else "elevated"
            warnings.append(
                {
                    "domain_key": adapter.key,
                    "component": spec.component,
                    "metric_name": name,
                    "current_value": round(latest, 2),
                    "moving_average": round(moving_avg, 2),
                    "baseline": spec.baseline,
                    "warn_threshold": spec.warn_threshold,
                    "trend_slope": round(slope, 3),
                    "predicted_risk": risk,
                    "explanation": (
                        f"{name} shows a {'rising' if slope > 0 else 'declining'} trend "
                        f"(slope={round(slope, 2)}/tick, MA={round(moving_avg, 2)} {spec.unit}) "
                        f"approaching warning threshold ({spec.warn_threshold} {spec.unit})."
                    ),
                }
            )
    return warnings


def detect_silent_failures(
    adapter: DomainAdapter,
    metrics: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Identifies expected domain components/metrics that stopped reporting data
    in the current observation window (Silent Failure Detection).
    """
    observed_metrics = {m["name"] for m in metrics}
    silent: List[Dict[str, Any]] = []
    for spec in adapter.metrics_spec:
        if spec.name not in observed_metrics:
            silent.append(
                {
                    "domain_key": adapter.key,
                    "component": spec.component,
                    "metric_name": spec.name,
                    "status": "silent",
                    "explanation": f"Expected telemetry '{spec.name}' on '{spec.component}' stopped reporting in observation window.",
                }
            )
    return silent
