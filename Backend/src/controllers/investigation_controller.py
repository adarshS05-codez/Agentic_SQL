from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from pydantic import BaseModel

from src.models.user import User
from src.models.anomaly import Anomaly
from src.models.import_batch import ImportBatch
from src.models.investigation import Investigation
from src.orchestration.investigation_graph import run_investigation_graph
from src.services import investigation_service


class AskQuestionRequest(BaseModel):
    query: str
    dataset_id: int | None = None


def _extract_recommendations(state: dict) -> list[str]:
    anom_res = state.get("anomaly_result") or {}
    anoms = anom_res.get("anomalies") if isinstance(anom_res, dict) else None
    if anoms:
        return [
            "Audit the flagged outlier rows to verify whether they are valid high-value events or entry errors.",
            "Compare outlier metrics against category/segment medians before updating reporting benchmarks.",
        ]
    return [
        "Review the SQL breakdown and validate key drivers across segments.",
    ]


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

    anomaly_ctx = {
        "id": anomaly.id,
        "metric_name": anomaly.metric_name,
        "observed_value": float(anomaly.observed_value),
        "expected_value": float(anomaly.expected_value),
        "deviation_percentage": float(anomaly.deviation_percentage),
        "severity": anomaly.severity,
        "description": anomaly.description,
    }

    graph_state = run_investigation_graph(
        user_query=f"Investigate anomaly in '{anomaly.metric_name}' (observed {anomaly.observed_value}, expected {anomaly.expected_value}).",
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
    }
    explanation = graph_state.get("final_answer") or "Investigation completed."
    recommendations = _extract_recommendations(graph_state)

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
    return [
        {
            "id": inv.id,
            "anomaly_id": inv.anomaly_id,
            "investigation_status": inv.investigation_status,
            "explanation": inv.explanation,
            "recommendations": inv.recommendations,
            "created_at": inv.created_at.isoformat(),
        }
        for inv in items
    ]
