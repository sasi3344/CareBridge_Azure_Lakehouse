"""Extension E: Executable End-to-End Data Lineage Tracer."""
from __future__ import annotations

from typing import Any, Dict

import pandas as pd

from pyspark.delta_merge import read_delta_table
from utils.config_loader import get_project_config, resolve_path


def run_lineage_extension() -> Dict[str, Any]:
    """Trace one Gold KPI (`total_net_revenue` for `CLN-001`) back to Silver -> Bronze -> Raw file -> Batch ID."""
    cfg = get_project_config()
    gold_root = resolve_path(cfg["paths"]["gold"])
    silver_root = resolve_path(cfg["paths"]["silver"])
    bronze_root = resolve_path(cfg["paths"]["raw"]) / "delta"

    scorecard = read_delta_table(gold_root / "gold_clinic_scorecard")
    cln_row = scorecard[scorecard["clinic_id"] == "CLN-001"].iloc[0]
    gold_net_rev = round(float(cln_row["net_revenue"]), 2)
    gold_batch_id = str(cln_row["_published_batch_id"])

    s_bil = read_delta_table(silver_root / "silver_billing")
    s_vst = read_delta_table(silver_root / "silver_visits")
    b_bil = read_delta_table(bronze_root / "bronze_billing")

    cln_visits = set(s_vst[s_vst["clinic_id"] == "CLN-001"]["visit_id"])
    cln_bills = s_bil[s_bil["visit_id"].isin(cln_visits)].copy()
    cln_bills["net_amount"] = pd.to_numeric(cln_bills["net_amount"], errors="coerce").fillna(0.0)
    silver_net_rev = round(float(cln_bills["net_amount"].sum()), 2)

    source_files = sorted(cln_bills["_source_file"].dropna().unique().tolist())
    batch_ids = sorted(cln_bills["_batch_id"].dropna().unique().tolist())
    bronze_batch_ids = sorted(b_bil["_batch_id"].dropna().unique().tolist())
    bronze_checksums = sorted(b_bil["_file_checksum"].dropna().unique().tolist())

    return {
        "extension": "E - End-to-End Data Lineage",
        "kpi_traced": "gold_clinic_scorecard.net_revenue (clinic_id=CLN-001)",
        "lineage_chain": [
            {"layer": "GOLD", "table": "gold_clinic_scorecard", "value": gold_net_rev, "batch_id": gold_batch_id},
            {"layer": "SILVER", "table": "silver_billing JOIN silver_visits", "value": silver_net_rev, "contributing_bills": len(cln_bills), "batch_ids": batch_ids},
            {"layer": "BRONZE", "table": "bronze_billing", "total_bronze_rows": len(b_bil), "batch_ids": bronze_batch_ids, "file_checksums": bronze_checksums},
            {"layer": "SOURCE", "files": source_files},
        ],
        "gold_equals_silver_verified": abs(gold_net_rev - silver_net_rev) <= 0.01,
    }
