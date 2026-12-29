"""Automated Alerting Engine (Extension H — Azure Monitor / Action Groups equivalent)."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List

from utils.config_loader import get_project_config, resolve_path


def emit_alert(
    alert_type: str,
    severity: str,
    message: str,
    context: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    log_path = resolve_path(get_project_config()["monitoring"]["alert_log"])
    log_path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "timestamp_utc": datetime.utcnow().isoformat() + "Z",
        "alert_type": alert_type,
        "severity": severity.upper(),
        "message": message,
        "context": context or {},
        "routing_design": "Azure Monitor Action Group -> Logic App / Email / Teams",
    }
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event) + "\n")
    return event


def simulate_all_alert_scenarios() -> List[Dict[str, Any]]:
    return [
        emit_alert(
            "PIPELINE_FAILURE", "CRITICAL",
            "Simulated ADF/Orchestrator failure on silver_transformations.",
            {"stage": "silver_processing", "retry_exhausted": True},
        ),
        emit_alert(
            "STALE_DATA", "WARNING",
            "Simulated SLA breach: gold_daily_appointments age=29.4h exceeds 24h SLA.",
            {"table": "gold_daily_appointments", "age_hours": 29.4, "sla_hours": 24},
        ),
        emit_alert(
            "QUALITY_GATE_FAILURE", "CRITICAL",
            "Simulated Gold publication gate blocked due to CRIT_03_INVALID_FINANCIAL.",
            {"dataset": "billing", "violations": 3, "gate_decision": "BLOCKED"},
        ),
        emit_alert(
            "FINANCIAL_RECONCILIATION_MISMATCH", "CRITICAL",
            "Simulated variance of 250.00 detected between Silver and Gold net revenue.",
            {"variance": 250.00, "tolerance": 0.01},
        ),
    ]
