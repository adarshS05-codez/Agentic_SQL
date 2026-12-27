from pathlib import Path
from typing import Any

from src.models.anomaly import Anomaly
from src.models.import_batch import ImportBatch
from src.services import anomaly_service
from src.services.file_service import parse_file_to_dataframe


def extract_csv_row_context(
    batch: ImportBatch,
    anomaly: Anomaly,
    meta: dict[str, Any],
) -> tuple[int | None, dict[str, Any], dict[str, Any]]:
    """Load the original CSV/Excel row for an anomaly without mutating the source file."""
    row_index = meta.get("row_index")
    record_summary: dict[str, Any] = {}
    record_data: dict[str, Any] = {}

    file_path = Path(batch.file_path)
    if not file_path.exists():
        return row_index, record_summary, record_data

    df = parse_file_to_dataframe(file_path)
    col_map = anomaly_service.detect_column_mapping([str(c) for c in df.columns])
    target_idx = row_index if isinstance(row_index, int) and 1 <= row_index <= len(df) else None

    if target_idx is None and anomaly.metric_name in df.columns:
        try:
            tval = float(anomaly.observed_value)
            matches = df[(df[anomaly.metric_name].astype(float) - tval).abs() <= max(0.05, abs(tval) * 1e-4)]
            if not matches.empty:
                target_idx = int(matches.index[0]) + 1
        except Exception:
            target_idx = None

    if target_idx is not None:
        details = anomaly_service.extract_row_details(df.iloc[target_idx - 1], target_idx, col_map)
        record_summary = details["summary"]
        record_data = details["raw_fields"]
        row_index = target_idx

    return row_index, record_summary, record_data


def build_anomaly_context(anomaly: Anomaly, batch: ImportBatch) -> dict[str, Any]:
    """Build structured anomaly + original record context for LangGraph investigation."""
    meta = anomaly_service.parse_anomaly_metadata(anomaly.description)
    row_index, record_summary, record_data = extract_csv_row_context(batch, anomaly, meta)

    sev_map = {"High": "Critical", "Medium": "Warning", "Low": "Info"}
    record_key = (
        meta.get("record_key")
        or record_summary.get("record_id")
        or (f"Row #{row_index}" if row_index else anomaly.metric_name)
    )
    issues = meta.get("issues") or []
    primary_issue = issues[0] if issues else {}

    return {
        "id": anomaly.id,
        "dataset_id": batch.id,
        "dataset_name": batch.file_name,
        "row_index": row_index,
        "record_key": record_key,
        "metric_name": anomaly.metric_name,
        "observed_value": (
            primary_issue.get("actual_value")
            if primary_issue.get("actual_value") is not None
            else float(anomaly.observed_value)
        ),
        "expected_value": primary_issue.get("expected_value"),
        "difference": primary_issue.get("difference"),
        "severity": sev_map.get(anomaly.severity, anomaly.severity),
        "issue_type": meta.get("issue_type") or "Business Rule Violation",
        "issue_title": meta.get("issue_title") or "Validation Issue",
        "description": meta.get("summary") or anomaly.description,
        "issues": issues,
        "calculation_breakdown": meta.get("calculation_breakdown"),
        "record_summary": record_summary,
        "record_data": record_data,
    }


def build_evidence_payload(graph_state: dict[str, Any], anomaly_ctx: dict[str, Any]) -> dict[str, Any]:
    """Combine LangGraph findings with the original CSV record and calculation breakdown."""
    return {
        "selected_agents": graph_state.get("selected_agents", []),
        "sql": (graph_state.get("sql_result") or {}).get("sql"),
        "anomaly_summary": graph_state.get("anomaly_result") or {},
        "anomaly_context": anomaly_ctx,
        "record_summary": anomaly_ctx.get("record_summary", {}),
        "record_data": anomaly_ctx.get("record_data", {}),
        "issues": anomaly_ctx.get("issues", []),
        "calculation_breakdown": anomaly_ctx.get("calculation_breakdown"),
    }


def extract_recommendations(state: dict[str, Any], issues: list[dict] | None = None) -> list[str]:
    """Generate issue-specific or analysis-specific recommended actions."""
    if issues:
        issue_types = {i.get("issue_type") for i in issues}
        recs: list[str] = []
        if "Order Total Mismatch" in issue_types or "Calculation Mismatch" in issue_types:
            recs.append("Verify the pricing, discount, tax, and shipping calculation rules for this order and correct any billing discrepancy.")
        if "Invalid Quantity" in issue_types or "Invalid Amount" in issue_types or "Invalid Value" in issue_types:
            recs.append("Check whether this record is a cancelled/refunded entry or a data-entry error before including it in revenue totals.")
        if "Duplicate Order" in issue_types or "Duplicate Order ID" in issue_types:
            recs.append("Confirm whether this record was imported twice and deduplicate if needed.")
        if "Discount Outside Limit" in issue_types:
            recs.append("Audit discount approval for this order against company promotional limits.")
        if "Missing Required Field" in issue_types:
            recs.append("Complete the missing required fields in the source system so downstream reporting remains accurate.")
        if "Invalid Date Sequence" in issue_types:
            recs.append("Verify the order, shipping, and delivery timestamps in the fulfillment system.")
        if not recs:
            recs.append("Verify this record against source invoices/orders to confirm it is accurate.")
        return recs

    selected = set(state.get("selected_agents") or [])
    anom_res = state.get("anomaly_result") or {}
    anoms = anom_res.get("anomalies") if isinstance(anom_res, dict) else None
    if anoms:
        return [
            "Audit the flagged outlier rows to verify whether they are valid high-value events or entry errors.",
            "Compare outlier metrics against category/segment medians before updating reporting benchmarks.",
        ]
    if "anomaly_analysis" in selected:
        return [
            "Review the metric distribution and segment breakdown to confirm whether this shift is seasonal or an anomaly.",
        ]
    return []
