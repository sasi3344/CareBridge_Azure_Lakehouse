"""Single-command runner executing the complete CareBridge Azure Lakehouse project."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from extensions.run_extensions import run_all_extensions
from failure_tests.run_failure_drills import run_all_failure_drills
from orchestration.master_pipeline import run_master_pipeline


def main() -> None:
    print("=" * 72)
    print("CAREBRIDGE AZURE LAKEHOUSE - FULL END-TO-END EXECUTION")
    print("=" * 72)

    master = run_master_pipeline()
    print(f"\n[MASTER PIPELINE] status={master['status']} | batch_id={master['batch_id']}")

    drills = run_all_failure_drills()
    print(f"[FAILURE DRILLS]  {drills['passed']}/{drills['total_scenarios']} PASSED")

    exts = run_all_extensions()
    print(f"[EXTENSIONS A-H]  {len(exts)} extensions completed")

    print("\nAll evidence saved to: reports/evidence/")


if __name__ == "__main__":
    main()
