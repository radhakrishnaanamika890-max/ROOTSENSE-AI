from typing import Callable, Dict, List, Optional
from app.core.config import settings


class ReadOnlyViolationError(PermissionError):
    """Raised if any component attempts to register or execute a mutating/remediation action."""


class AgentToolRegistry:
    """
    Level 1 Read-Only Diagnosis Tool Registry.
    Only permits read-only observation and analytical tools.
    Blocks any infrastructure modification, command execution, or remediation tool.
    """

    FORBIDDEN_PREFIXES = (
        "exec",
        "run_cmd",
        "shell",
        "restart",
        "modify",
        "patch",
        "delete",
        "update_infra",
        "remediate",
        "pay",
        "transfer",
        "prescribe",
        "diagnose_patient",
        "write_system",
    )

    def __init__(self) -> None:
        self._tools: Dict[str, dict] = {}
        self._register_default_read_only_tools()

    def _register_default_read_only_tools(self) -> None:
        defaults = [
            ("read_metrics", "Read time-series operational metrics from domain telemetry"),
            ("read_logs", "Read structured application and system logs"),
            ("read_events", "Read operational and deployment events"),
            ("query_dependencies", "Query component dependency graph (read-only)"),
            ("search_historical_incidents", "Retrieve similar past incidents from memory"),
            ("evaluate_evidence", "Validate supporting and contradicting evidence"),
            ("calculate_blast_radius", "Compute downstream impact paths using NetworkX"),
        ]
        for name, desc in defaults:
            self.register_tool(name, desc, read_only=True)

    def register_tool(self, name: str, description: str, read_only: bool = True, fn: Optional[Callable] = None) -> None:
        if not settings.READ_ONLY_MODE:
            raise ReadOnlyViolationError("ROOTSENSE AI requires READ_ONLY_MODE=True for Level 1 Diagnosis")
        lowered = name.lower()
        if not read_only or any(lowered.startswith(p) or p in lowered for p in self.FORBIDDEN_PREFIXES):
            raise ReadOnlyViolationError(f"Tool '{name}' violates Level 1 Read-Only Diagnosis policy")
        self._tools[name] = {"name": name, "description": description, "read_only": True, "fn": fn}

    def list_tools(self) -> List[dict]:
        return [
            {"name": t["name"], "description": t["description"], "read_only": t["read_only"]}
            for t in self._tools.values()
        ]

    def get_security_status(self) -> dict:
        return {
            "challenge_level": "Level 1 - Read-Only Diagnosis",
            "read_only_enforced": settings.READ_ONLY_MODE,
            "remediation_apis_enabled": False,
            "auto_remediation_blocked": True,
            "registered_tools_count": len(self._tools),
            "all_tools_read_only": all(t["read_only"] for t in self._tools.values()),
            "prohibited_actions": [
                "Infrastructure modification",
                "Arbitrary command execution",
                "Automated system restarts/repairs",
                "Financial transactions",
                "Clinical/medical patient decisions",
            ],
        }


tool_registry = AgentToolRegistry()
