from pathlib import Path
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from pydantic import BaseModel

from src.models.user import User
from src.models.anomaly import Anomaly
from src.models.import_batch import ImportBatch
from src.models.investigation import Investigation
from src.orchestration.investigation_graph import run_investigation_graph
from src.services import investigation_service, anomaly_service
from src.services.file_service import parse_file_to_dataframe


class AskQuestionRequest(BaseModel):
    query: str
    dataset_id: int | None = None


def _extract_recommendations(state: dict, issues: list[dict] | None = None) -> list[str]:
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


def run_investigation(anomaly_id: int, current_user: User, db: Session) -> dict:
    anomaly = (
        db.query(Anomaly)
        .filter(Anomaly.id == anomaly_id, Anomaly.user_id == current_user.id)
        .first()
    )
    if not anomaly:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anomaly not found")

    batch = (
        db.query(ImportBatch)
        .filter(ImportBatch.id == anomaly.import_batch_id, ImportBatch.user_id == current_user.id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated dataset not found")

    meta = anomaly_service.parse_anomaly_metadata(anomaly.description)
    row_index = meta.get("row_index")
    record_summary = {}
    record_data = {}

    file_path = Path(batch.file_path)
    if file_path.exists():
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

    sev_map = {"High": "Critical", "Medium": "Warning", "Low": "Info"}
    record_key = meta.get("record_key") or record_summary.get("record_id") or (f"Row #{row_index}" if row_index else anomaly.metric_name)
    issues = meta.get("issues") or []
    primary_issue = issues[0] if issues else {}

    anomaly_ctx = {
        "id": anomaly.id,
        "dataset_id": batch.id,
        "dataset_name": batch.file_name,
        "row_index": row_index,
        "record_key": record_key,
        "metric_name": anomaly.metric_name,
        "observed_value": primary_issue.get("actual_value") if primary_issue.get("actual_value") is not None else float(anomaly.observed_value),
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

    graph_state = run_investigation_graph(
        user_query=(
            f"Investigate {record_key} ({anomaly_ctx['issue_title']}). "
            f"Issue details: {anomaly_ctx['description']}"
        ),
        user_id=current_user.id,
        dataset_id=batch.id,
        db=db,
        anomaly_context=anomaly_ctx,
    )

    evidence = {
        "selected_agents": graph_state.get("selected_agents", []),
        "sql": (graph_state.get("sql_result") or {}).get("sql"),
        "anomaly_summary": graph_state.get("anomaly_result") or {},
        "anomaly_context": anomaly_ctx,
        "record_summary": record_summary,
        "record_data": record_data,
        "issues": anomaly_ctx["issues"],
        "calculation_breakdown": anomaly_ctx["calculation_breakdown"],
    }
    explanation = graph_state.get("final_answer") or anomaly_ctx["description"] or "Investigation completed."
    recommendations = _extract_recommendations(graph_state, issues=anomaly_ctx["issues"])

    inv_record = investigation_service.create_investigation_report(
        db=db,
        user_id=current_user.id,
        anomaly_id=anomaly.id,
        evidence=evidence,
        explanation=explanation,
        recommendations=recommendations,
    )

    return {
        "id": inv_record.id,
        "anomaly_id": inv_record.anomaly_id,
        "investigation_status": inv_record.investigation_status,
        "explanation": inv_record.explanation,
        "recommendations": inv_record.recommendations,
        "collected_evidence": inv_record.collected_evidence,
        "created_at": inv_record.created_at.isoformat(),
    }


def ask_analytics_question(query: str, current_user: User, db: Session, dataset_id: int | None = None) -> dict:
    if dataset_id is not None:
        batch = (
            db.query(ImportBatch)
            .filter(ImportBatch.id == dataset_id, ImportBatch.user_id == current_user.id)
            .first()
        )
    else:
        batch = (
            db.query(ImportBatch)
            .filter(ImportBatch.user_id == current_user.id, ImportBatch.status == "completed")
            .order_by(ImportBatch.uploaded_at.desc())
            .first()
        )

    if not batch:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No authorized dataset available. Please upload a CSV/Excel file first.",
        )

    graph_state = run_investigation_graph(
        user_query=query,
        user_id=current_user.id,
        dataset_id=batch.id,
        db=db,
    )

    return {
        "query": query,
        "dataset_id": batch.id,
        "selected_agents": graph_state.get("selected_agents", []),
        "clarification_needed": graph_state.get("clarification_needed", False),
        "explanation": graph_state.get("final_answer", ""),
        "recommendations": _extract_recommendations(graph_state),
        "sql_result": graph_state.get("sql_result"),
        "chart": graph_state.get("visualization_result"),
        "evidence": {
            "selected_agents": graph_state.get("selected_agents", []),
            "sql": (graph_state.get("sql_result") or {}).get("sql"),
            "anomaly_result": graph_state.get("anomaly_result"),
            "profile_summary": graph_state.get("profile_summary"),
        },
    }


def get_investigation_detail(investigation_id: int, current_user: User, db: Session) -> dict:
    inv = investigation_service.get_investigation_by_id(db, current_user.id, investigation_id)
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation report not found")

    return {
        "id": inv.id,
        "anomaly_id": inv.anomaly_id,
        "investigation_status": inv.investigation_status,
        "explanation": inv.explanation,
        "recommendations": inv.recommendations,
        "collected_evidence": inv.collected_evidence,
        "created_at": inv.created_at.isoformat(),
    }


def list_investigations(current_user: User, db: Session) -> list[dict]:
    items = investigation_service.list_user_investigations(db, current_user.id)
    anomaly_ids = {inv.anomaly_id for inv in items if inv.anomaly_id is not None}
    anomalies_map = {
        a.id: a
        for a in db.query(Anomaly).filter(Anomaly.id.in_(anomaly_ids)).all()
    } if anomaly_ids else {}

    batch_ids = {a.import_batch_id for a in anomalies_map.values() if a.import_batch_id is not None}
    batches_map = {
        b.id: b
        for b in db.query(ImportBatch).filter(ImportBatch.id.in_(batch_ids)).all()
    } if batch_ids else {}

    result = []
    for inv in items:
        ev = inv.collected_evidence or {}
        ctx = ev.get("anomaly_context") or {}
        anom = anomalies_map.get(inv.anomaly_id)
        batch = batches_map.get(anom.import_batch_id) if anom else None
        meta = anomaly_service.parse_anomaly_metadata(anom.description) if anom else {}

        dataset_name = ctx.get("dataset_name") or (batch.file_name if batch else None)
        record_key = ctx.get("record_key") or meta.get("record_key")
        issue_title = ctx.get("issue_title") or meta.get("issue_title") or (anom.metric_name if anom else None)

        result.append({
            "id": inv.id,
            "anomaly_id": inv.anomaly_id,
            "dataset_name": dataset_name,
            "record_key": record_key,
            "issue_title": issue_title,
            "investigation_status": inv.investigation_status,
            "explanation": inv.explanation,
            "recommendations": inv.recommendations,
            "created_at": inv.created_at.isoformat(),
        })
    return result


def delete_investigation(investigation_id: int, current_user: User, db: Session) -> dict:
    deleted = investigation_service.delete_investigation_report(db, current_user.id, investigation_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation report not found")
    return {"ok": True, "deleted_id": investigation_id}
