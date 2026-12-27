from typing import Any
from sqlalchemy.orm import Session
from src.models.investigation import Investigation
from src.models.anomaly import Anomaly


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

    # Update anomaly status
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

