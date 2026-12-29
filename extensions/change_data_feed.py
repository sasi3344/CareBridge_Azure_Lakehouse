"""Extension C: Real Delta Lake Change Data Feed (CDF)."""
from __future__ import annotations

from typing import Any, Dict

from deltalake import DeltaTable
import pyarrow as pa

from utils.config_loader import get_project_config, resolve_path


def run_cdf_extension() -> Dict[str, Any]:
    """Read native Delta Lake Change Data Feed from `silver_billing` (shows inserts/updates)."""
    bil_path = resolve_path(get_project_config()["paths"]["silver"]) / "silver_billing"
    if not DeltaTable.is_deltatable(str(bil_path)):
        return {"extension": "C - Delta CDF", "available": False, "reason": "silver_billing missing"}

    dt = DeltaTable(str(bil_path))
    curr_ver = dt.version()
    cdf_enabled = str(dt.metadata().configuration.get("delta.enableChangeDataFeed", "false")).lower() == "true"

    change_summary: Dict[str, int] = {}
    sample_changes = []
    if cdf_enabled and curr_ver >= 0:
        try:
            cdf_table = dt.load_cdf(starting_version=0, ending_version=curr_ver).read_all()
            cdf_df = pa.table(cdf_table).to_pandas()
            if "_change_type" in cdf_df.columns:
                change_summary = {str(k): int(v) for k, v in cdf_df["_change_type"].value_counts().to_dict().items()}
                # Show late billing correction updates if present
                upd = cdf_df[cdf_df["_change_type"].isin(["update_preimage", "update_postimage"])]
                if not upd.empty:
                    sample_changes = upd[["bill_id", "net_amount", "_change_type", "_commit_version"]].head(6).to_dict(orient="records")
                else:
                    sample_changes = cdf_df[["bill_id", "net_amount", "_change_type", "_commit_version"]].head(5).to_dict(orient="records")
            return {
                "extension": "C - Delta Change Data Feed",
                "mode": "NATIVE_DELTA_RS_CDF",
                "table": "silver_billing",
                "cdf_enabled": True,
                "versions_inspected": f"0..{curr_ver}",
                "change_type_counts": change_summary,
                "sample_changes": sample_changes,
            }
        except Exception as exc:
            return {
                "extension": "C - Delta Change Data Feed",
                "mode": "SIMULATED_FALLBACK",
                "cdf_enabled": cdf_enabled,
                "error_detail": str(exc)[:300],
            }

    return {"extension": "C - Delta Change Data Feed", "cdf_enabled": False}
