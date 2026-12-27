from typing import Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.models.anomaly import Anomaly
from src.models.import_batch import ImportBatch
from src.models.investigation import Investigation
from src.orchestration.investigation_graph import run_investigation_graph
from src.services import anomaly_service, investigation_context_service


def create_investigation_report(
    db: Session,
    user_id: int,
    anomaly_id: int,
    evidence: dict[str, Any],
    explanation: str,
    recommendations: list[str],
) -> Investigation:
    investigation = Investigation(
        anomaly_id=anomaly_id,
        user_id=user_id,
        collected_evidence=evidence,
        explanation=explanation,
        recommendations=recommendations,
        investigation_status="completed",
    )
    db.add(investigation)

    anomaly = db.query(Anomaly).filter(Anomaly.id == anomaly_id).first()
    if anomaly:
        anomaly.status = "investigated"

    db.commit()
    db.refresh(investigation)
    return investigation


def get_investigation_by_id(db: Session, user_id: int, investigation_id: int) -> Investigation | None:
    return (
        db.query(Investigation)
        .filter(Investigation.id == investigation_id, Investigation.user_id == user_id)
        .first()
    )


def list_user_investigations(db: Session, user_id: int) -> list[Investigation]:
    return (
        db.query(Investigation)
        .filter(Investigation.user_id == user_id)
        .order_by(Investigation.created_at.desc())
        .all()
    )


def delete_investigation_report(db: Session, user_id: int, investigation_id: int) -> bool:
    inv = get_investigation_by_id(db, user_id, investigation_id)
    if not inv:
        return False

    anomaly_id = inv.anomaly_id
    db.delete(inv)
    db.flush()

    remaining = db.query(Investigation).filter(Investigation.anomaly_id == anomaly_id).count()
    if remaining == 0:
        anomaly = db.query(Anomaly).filter(Anomaly.id == anomaly_id, Anomaly.user_id == user_id).first()
        if anomaly:
            anomaly.status = "open"

    db.commit()
    return True


def execute_anomaly_investigation(db: Session, user_id: int, anomaly_id: int) -> dict[str, Any]:
    """Coordinate context preparation, LangGraph investigation, and report persistence."""
    anomaly = (
        db.query(Anomaly)
        .filter(Anomaly.id == anomaly_id, Anomaly.user_id == user_id)
        .first()
    )
    if not anomaly:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Anomaly not found")

    batch = (
        db.query(ImportBatch)
        .filter(ImportBatch.id == anomaly.import_batch_id, ImportBatch.user_id == user_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated dataset not found")

    anomaly_ctx = investigation_context_service.build_anomaly_context(anomaly, batch)

    graph_state = run_investigation_graph(
        user_query=(
            f"Investigate {anomaly_ctx['record_key']} ({anomaly_ctx['issue_title']}). "
            f"Issue details: {anomaly_ctx['description']}"
        ),
        user_id=user_id,
        dataset_id=batch.id,
        db=db,
        anomaly_context=anomaly_ctx,
    )

    evidence = investigation_context_service.build_evidence_payload(graph_state, anomaly_ctx)
    explanation = graph_state.get("final_answer") or anomaly_ctx["description"] or "Investigation completed."
    recommendations = investigation_context_service.extract_recommendations(
        graph_state,
        issues=anomaly_ctx.get("issues"),
    )

    inv_record = create_investigation_report(
        db=db,
        user_id=user_id,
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


def execute_analytics_question(
    db: Session,
    user_id: int,
    query: str,
    dataset_id: int | None = None,
) -> dict[str, Any]:
    """Resolve the authorized dataset and run the LangGraph multi-agent analyst."""
    if dataset_id is not None:
        batch = (
            db.query(ImportBatch)
            .filter(ImportBatch.id == dataset_id, ImportBatch.user_id == user_id)
            .first()
        )
    else:
        batch = (
            db.query(ImportBatch)
            .filter(ImportBatch.user_id == user_id, ImportBatch.status == "completed")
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
        user_id=user_id,
        dataset_id=batch.id,
        db=db,
    )

    return {
        "query": query,
        "dataset_id": batch.id,
        "selected_agents": graph_state.get("selected_agents", []),
        "clarification_needed": graph_state.get("clarification_needed", False),
        "explanation": graph_state.get("final_answer", ""),
        "recommendations": investigation_context_service.extract_recommendations(graph_state),
        "sql_result": graph_state.get("sql_result"),
        "chart": graph_state.get("visualization_result"),
        "evidence": {
            "selected_agents": graph_state.get("selected_agents", []),
            "sql": (graph_state.get("sql_result") or {}).get("sql"),
            "anomaly_result": graph_state.get("anomaly_result"),
            "profile_summary": graph_state.get("profile_summary"),
        },
    }


def get_investigation_detail_for_user(db: Session, user_id: int, investigation_id: int) -> dict[str, Any]:
    inv = get_investigation_by_id(db, user_id, investigation_id)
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


def list_investigations_with_context(db: Session, user_id: int) -> list[dict[str, Any]]:
    items = list_user_investigations(db, user_id)
    anomaly_ids = {inv.anomaly_id for inv in items if inv.anomaly_id is not None}
    anomalies_map = (
        {a.id: a for a in db.query(Anomaly).filter(Anomaly.id.in_(anomaly_ids)).all()}
        if anomaly_ids else {}
    )

    batch_ids = {a.import_batch_id for a in anomalies_map.values() if a.import_batch_id is not None}
    batches_map = (
        {b.id: b for b in db.query(ImportBatch).filter(ImportBatch.id.in_(batch_ids)).all()}
        if batch_ids else {}
    )

    result = []
    for inv in items:
        ev = inv.collected_evidence or {}
        ctx = ev.get("anomaly_context") or {}
        anom = anomalies_map.get(inv.anomaly_id)
        batch = batches_map.get(anom.import_batch_id) if anom else None
        meta = anomaly_service.parse_anomaly_metadata(anom.description) if anom else {}

        result.append({
            "id": inv.id,
            "anomaly_id": inv.anomaly_id,
            "dataset_name": ctx.get("dataset_name") or (batch.file_name if batch else None),
            "record_key": ctx.get("record_key") or meta.get("record_key"),
            "issue_title": ctx.get("issue_title") or meta.get("issue_title") or (anom.metric_name if anom else None),
            "investigation_status": inv.investigation_status,
            "explanation": inv.explanation,
            "recommendations": inv.recommendations,
            "created_at": inv.created_at.isoformat(),
        })
    return result


def remove_investigation_for_user(db: Session, user_id: int, investigation_id: int) -> dict[str, Any]:
    deleted = delete_investigation_report(db, user_id, investigation_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation report not found")
    return {"ok": True, "deleted_id": investigation_id}
