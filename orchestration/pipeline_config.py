"""Pipeline execution configuration constants & stage ordering."""
from __future__ import annotations

PIPELINE_STAGES = [
    "env_validation",
    "synthetic_data_generation",
    "metadata_driven_ingestion",
    "bronze_processing",
    "silver_transformations",
    "schema_enforcement_demo",
    "cdc_and_scd2_processing",
    "billing_corrections",
    "quality_and_reconciliation",
    "gold_publication",
    "sql_serving_and_analytics",
    "security_validation",
    "spark_optimization_benchmark",
    "extensions",
]
