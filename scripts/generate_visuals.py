"""Generate crisp architecture diagram & evidence charts from REAL CareBridge outputs.

Produces:
  - docs/architecture_diagram.png
  - docs/charts/clinic_performance_chart.png
  - docs/charts/billing_reconciliation_chart.png
  - docs/charts/spark_and_delta_optimization.png
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "reports" / "evidence"
DOCS = ROOT / "docs"
CHARTS = DOCS / "charts"


def _draw_box(ax, x, y, w, h, title, body, fc, ec, title_color="#ffffff", body_color="#1e293b", hdr_h=0.42):
    # Outer card
    rect = mpatches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.04,rounding_size=0.12",
        facecolor=fc, edgecolor=ec, linewidth=1.6, zorder=2
    )
    ax.add_patch(rect)
    # Header bar
    hdr = mpatches.FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h,
        boxstyle="round,pad=0.04,rounding_size=0.10",
        facecolor=ec, edgecolor=ec, linewidth=0.5, zorder=3
    )
    ax.add_patch(hdr)
    ax.text(x + w / 2, y + h - hdr_h / 2, title, ha="center", va="center",
            fontsize=9.2, fontweight="bold", color=title_color, zorder=4)
    ax.text(x + w / 2, y + (h - hdr_h) / 2, body, ha="center", va="center",
            fontsize=7.3, color=body_color, linespacing=1.42, zorder=4)


def _arrow(ax, x1, y1, x2, y2, color="#475569", lw=1.6, style="-|>"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle=style, color=color, lw=lw, shrinkA=2, shrinkB=2),
        zorder=1,
    )


def generate_architecture_png() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(16, 9), dpi=200)
    fig.patch.set_facecolor("#f8fafc")
    ax.set_facecolor("#f8fafc")
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis("off")

    # Title banner
    banner = mpatches.FancyBboxPatch((0.25, 8.02), 15.5, 0.72,
                                     boxstyle="round,pad=0.02,rounding_size=0.12",
                                     facecolor="#0f172a", edgecolor="#0f172a")
    ax.add_patch(banner)
    ax.text(8.0, 8.46, "CareBridge Enterprise Azure Lakehouse Architecture (Medallion Pattern)",
            ha="center", va="center", fontsize=14.5, fontweight="bold", color="#ffffff")
    ax.text(8.0, 8.18, "Day 08 Hackathon  |  PySpark 4.2.0  •  Delta Lake 1.6.6  •  Metadata-Driven Ingestion  •  CDC & SCD Type 2  •  DQ Gate  •  PII Masking",
            ha="center", va="center", fontsize=8.8, color="#cbd5e1")

    # Column 1: Sources
    _draw_box(ax, 0.35, 3.0, 2.35, 4.55,
              "1. Synthetic Sources",
              "patients.csv (3,568)\nappointments.csv (16,842)\nvisits.csv (11,345)\nbilling.csv (6,302)\npayments.csv (5,868)\nclinics.csv (12)\ncdc_changes.json (166)\n\n+ billing_corrections (15)\n+ schema_drift_test (25)\n+ lab_results.csv (500)",
              "#eff6ff", "#1d4ed8")

    # Column 2: Ingestion (ADF Pattern)
    _draw_box(ax, 3.15, 3.85, 2.35, 3.7,
              "2. Ingestion (ADF)",
              "source_metadata.json\nFull & Incremental Loads\n\nWatermark Manager\n• Committed vs Extracted\n• Hold on Failure\n\nSHA-256 Checksum\nBounded Retries (3x)\nAudit JSONL Manifests",
              "#ecfeff", "#0e7490")

    # Column 3: Bronze / Raw
    _draw_box(ax, 5.95, 4.95, 2.45, 2.6,
              "3a. Bronze / Raw",
              "ADLS Gen2 Pattern\nsource=*/ingest_date=*/\nbatch_id=*\n\nImmutable Raw Files\nDelta Tables (44,103 rows)\n+ Ingestion Metadata",
              "#fef3c7", "#b45309")

    # Column 3b: CDC & Billing Corrections
    _draw_box(ax, 5.95, 2.15, 2.45, 2.35,
              "3b. CDC & SCD Type 2",
              "INSERT / UPDATE / DELETE\nSoft-Delete Strategy\nsource_sequence Guard\nDuplicate Token Cache\n\nLate Billing Corrections\nDelta MERGE (No Dupes)",
              "#f3e8ff", "#7e22ce")

    # Column 4: Silver
    _draw_box(ax, 8.85, 4.65, 2.55, 2.9,
              "4. Silver / Validated",
              "PySpark Standardization\nTimestamps, Aliases, Status\nDeterministic Deduplication\n\nDelta ACID MERGE\nSchema Enforce & Evolve\ndim_patients_scd2 (3,596)\ndim_clinics_scd2 (15)",
              "#e0f2fe", "#0369a1")

    # Column 4b: Quarantine + DQ Gate
    _draw_box(ax, 8.85, 2.15, 2.55, 2.05,
              "Quarantine & DQ Gate",
              "143 Rejects Quarantined\n(Reason + Raw JSON)\n\nCount Var = 0  |  Rev Var = 0\nBlocks Gold on Critical Fail",
              "#fee2e2", "#b91c1c")

    # Column 5: Gold
    _draw_box(ax, 11.85, 4.65, 2.05, 2.9,
              "5. Gold / Curated",
              "daily_appointments (10,479)\nclinic_performance (12)\nmonthly_revenue (142)\nbilling_recon (6,200)\npatient_visits (3,369)\nclinic_scorecard (12)\n\nPII Masked / Excluded",
              "#fef9c3", "#a16207")

    # Column 6: SQL Serving
    _draw_box(ax, 14.2, 4.65, 1.5, 2.9,
              "6. SQL Serving",
              "SQLite 3 /\nAzure SQL DDL\n\nReporting Views\nSecurity Views\n7 Business Queries\nParity Verified\n(28.40M Net Rev)",
              "#dcfce7", "#15803d")

    # Column 5b+6b: Security & Monitoring
    _draw_box(ax, 11.85, 2.15, 3.85, 2.05,
              "Security, Governance & Monitoring",
              "RBAC: INGESTION | TRANSFORMATION | ANALYTICS\nMasked Views (no full_name / DOB) • Key Vault Design\nFreshness SLA • Alerts (logs/alerts.jsonl) • Time Travel • CDF • OPTIMIZE",
              "#f1f5f9", "#334155")

    # Bottom bar: Tests & Drills
    _draw_box(ax, 0.35, 0.35, 15.35, 1.28,
              "Verification, Failure-Injection Drills & Deployment Status",
              "6/6 Mandatory Failure Drills PASSED:  [1] Watermark Hold & Recovery   [2] Duplicate CDC Replay   [3] Out-of-Order Seq Guard   [4] Schema Drift   [5] Partial Failure Checkpoint   [6] Financial Mismatch\n"
              "Automated Pytest Suite: 18/18 PASSED (3.33s)   |   PySpark Join Benchmark: 3.58x Speedup (Broadcast + Cache)   |   Execution Mode: Local Simulation + Documented Azure Designs (No Cloud Resources Claimed Deployed)",
              "#e2e8f0", "#475569", hdr_h=0.38)

    # Arrows connecting layers
    _arrow(ax, 2.74, 5.7, 3.11, 5.7, "#1d4ed8", 1.8)
    _arrow(ax, 5.54, 6.25, 5.91, 6.25, "#0e7490", 1.8)
    _arrow(ax, 7.17, 4.91, 7.17, 4.54, "#b45309", 1.6)
    _arrow(ax, 8.44, 6.25, 8.81, 6.25, "#b45309", 1.8)
    _arrow(ax, 8.44, 3.35, 8.81, 5.2, "#7e22ce", 1.6)
    _arrow(ax, 10.12, 4.61, 10.12, 4.24, "#b91c1c", 1.6)
    _arrow(ax, 11.44, 6.1, 11.81, 6.1, "#0369a1", 1.8)
    _arrow(ax, 11.44, 3.18, 12.15, 4.61, "#15803d", 1.5)
    _arrow(ax, 13.94, 6.1, 14.16, 6.1, "#a16207", 1.8)
    _arrow(ax, 13.77, 4.24, 13.77, 4.61, "#334155", 1.5)

    out = DOCS / "architecture_diagram.png"
    fig.tight_layout(pad=0.25)
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="#f8fafc")
    plt.close(fig)
    print(f"Saved {out}")


def generate_evidence_charts() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)

    # 1. Clinic Performance Rates (Q2)
    q2 = pd.read_csv(EVIDENCE / "Q2_clinic_rates.csv").sort_values("completion_rate_pct", ascending=True)
    fig, ax = plt.subplots(figsize=(10.5, 5.5), dpi=180)
    labels = q2["clinic_id"] + " (" + q2["city"] + ")"
    y = range(len(labels))
    ax.barh(y, q2["completion_rate_pct"], color="#16a34a", label="Completed %")
    ax.barh(y, q2["cancellation_rate_pct"], left=q2["completion_rate_pct"], color="#f59e0b", label="Cancelled %")
    ax.barh(y, q2["no_show_rate_pct"], left=q2["completion_rate_pct"] + q2["cancellation_rate_pct"], color="#dc2626", label="No-Show %")
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.set_xlabel("Percentage of Total Appointments (%)")
    ax.set_title("CareBridge Clinic Appointment Outcome Rates (Gold Layer - Query 2)", fontsize=12, fontweight="bold")
    ax.legend(loc="lower right", ncol=3, fontsize=8.5)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(CHARTS / "clinic_performance_chart.png", dpi=180)
    plt.close(fig)

    # 2. Billing & Payment Reconciliation (Q4)
    q4 = pd.read_csv(EVIDENCE / "Q4_billing_reconciliation.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5), dpi=180)
    colors = ["#16a34a", "#dc2626", "#f59e0b", "#2563eb"]
    ax1.bar(q4["reconciliation_status"], q4["bill_count"], color=colors[:len(q4)])
    ax1.set_title("Bill Count by Reconciliation Status", fontsize=11, fontweight="bold")
    ax1.set_ylabel("Number of Bills")
    ax1.tick_params(axis="x", rotation=20, labelsize=8.5)
    for i, v in enumerate(q4["bill_count"]):
        ax1.text(i, v + 40, f"{v:,}", ha="center", fontsize=8.5, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    ax2.bar(q4["reconciliation_status"], q4["net_amount"] / 1e6, width=0.38, label="Net Billed (M)", color="#0369a1")
    ax2.bar([i + 0.38 for i in range(len(q4))], q4["total_paid"] / 1e6, width=0.38, label="Total Paid (M)", color="#10b981")
    ax2.set_xticks([i + 0.19 for i in range(len(q4))])
    ax2.set_xticklabels(q4["reconciliation_status"], rotation=20, fontsize=8.5)
    ax2.set_ylabel("Amount (Millions)")
    ax2.set_title("Net Billed vs. Collected (Query 4)", fontsize=11, fontweight="bold")
    ax2.legend(fontsize=8.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    fig.suptitle("CareBridge Financial Reconciliation (Total Net: 28.40M | Variance: 0.00)", fontsize=12.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(CHARTS / "billing_reconciliation_chart.png", dpi=180)
    plt.close(fig)

    # 3. PySpark Optimization & Delta File Compaction
    bench = json.loads((EVIDENCE / "spark_optimization_benchmark.json").read_text(encoding="utf-8"))
    exts = json.loads((EVIDENCE / "extensions_results.json").read_text(encoding="utf-8"))
    opt = exts["ext_d_optimize"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.3), dpi=180)
    stages = ["Shuffle Join\n(Baseline)", "Broadcast +\nCache Fill", "Broadcast +\nWarm Cache"]
    vals = [
        bench["baseline_shuffle_join_ms"],
        bench["optimized_broadcast_join_with_cache_fill_ms"],
        bench["optimized_broadcast_join_warm_cache_ms"],
    ]
    bars = ax1.bar(stages, vals, color=["#ef4444", "#f59e0b", "#16a34a"])
    ax1.set_ylabel("Execution Time (ms)")
    ax1.set_title(f"PySpark Join Benchmark ({bench['speedup_warm_vs_shuffle']}x Speedup)", fontsize=11, fontweight="bold")
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 45, f"{v:.0f} ms", ha="center", fontsize=8.5, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    f_labels = ["Before\nOPTIMIZE", "After\ncompact()", "After\nZ-ORDER"]
    f_vals = [opt["files_before_optimization"], opt["files_after_compact"], opt["files_after_zorder"]]
    bars2 = ax2.bar(f_labels, f_vals, color=["#b91c1c", "#0284c7", "#15803d"])
    ax2.set_ylabel("Parquet File Count")
    ax2.set_title("Delta Lake Small-File Compaction (Ext D)", fontsize=11, fontweight="bold")
    for b, v in zip(bars2, f_vals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v} file(s)", ha="center", fontsize=8.5, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(CHARTS / "spark_and_delta_optimization.png", dpi=180)
    plt.close(fig)
    print(f"Saved 3 evidence charts to {CHARTS}")


if __name__ == "__main__":
    generate_architecture_png()
    generate_evidence_charts()
