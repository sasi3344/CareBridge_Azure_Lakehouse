"""Tests for Delta Lake ACID MERGE, schema enforcement, and controlled evolution."""
from __future__ import annotations

import pandas as pd
import pytest

from pyspark.delta_merge import merge_delta_table, read_delta_table, write_delta_table


def test_delta_merge_upsert_no_duplicates(tmp_path):
    tbl = tmp_path / "bills_delta"
    df1 = pd.DataFrame([
        {"bill_id": "B1", "net_amount": 500.0},
        {"bill_id": "B2", "net_amount": 800.0},
    ])
    write_delta_table(df1, tbl, mode="overwrite")

    df2 = pd.DataFrame([
        {"bill_id": "B1", "net_amount": 450.0},  # Update
        {"bill_id": "B3", "net_amount": 900.0},  # Insert
    ])
    merge_delta_table(df2, tbl, ["bill_id"])
    res = read_delta_table(tbl)
    assert len(res) == 3
    assert float(res[res["bill_id"] == "B1"]["net_amount"].iloc[0]) == 450.0
    assert float(res["net_amount"].sum()) == 2150.0


def test_delta_schema_enforcement_and_evolution(tmp_path):
    tbl = tmp_path / "schema_tbl"
    write_delta_table(pd.DataFrame([{"id": "1", "val": "a"}]), tbl, mode="overwrite")

    extra = pd.DataFrame([{"id": "2", "val": "b", "extra_col": "new"}])
    with pytest.raises(Exception):
        write_delta_table(extra, tbl, mode="append")

    res = write_delta_table(extra, tbl, mode="append", schema_mode="merge")
    assert res["row_count"] == 2
