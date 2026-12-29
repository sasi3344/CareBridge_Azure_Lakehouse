"""Runner executing all 8 Advanced Extensions (A-H) and writing evidence."""
from __future__ import annotations

import json
from typing import Any, Dict

from extensions.change_data_feed import run_cdf_extension
from extensions.cost_performance import run_cost_performance_extension
from extensions.lineage import run_lineage_extension
from extensions.metadata_onboarding import run_metadata_onboarding_extension
from extensions.optimization import run_optimization_extension
from extensions.time_travel import run_time_travel_extension
from monitoring.alerting import simulate_all_alert_scenarios
from utils.config_loader import get_project_config, resolve_path


def run_all_extensions() -> Dict[str, Any]:
    evidence_dir = resolve_path(get_project_config()["paths"]["evidence"])
    evidence_dir.mkdir(parents=True, exist_ok=True)

    results = {
        "ext_a_onboarding": run_metadata_onboarding_extension(),
        "ext_b_time_travel": run_time_travel_extension(),
        "ext_c_cdf": run_cdf_extension(),
        "ext_d_optimize": run_optimization_extension(),
        "ext_e_lineage": run_lineage_extension(),
        "ext_f_deployment": {
            "extension": "F - Automated Deployment",
            "configs_present": [
                "config/environment_dev.yaml",
                "config/environment_test.yaml",
                "config/environment_prod.yaml",
            ],
            "strategy_doc": "extensions/deployment_strategy.md",
            "status": "DOCUMENTED_AND_PARAMETERIZED",
        },
        "ext_g_cost_performance": run_cost_performance_extension(),
        "ext_h_alerting": {
            "extension": "H - Automated Alerting",
            "alerts_emitted": simulate_all_alert_scenarios(),
            "alert_log_path": "logs/alerts.jsonl",
        },
    }
    (evidence_dir / "extensions_results.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    return results


if __name__ == "__main__":
    out = run_all_extensions()
    for k in out:
        print(f"Completed {k}")
