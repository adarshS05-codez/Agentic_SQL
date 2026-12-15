from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from src.models.user import User
from src.models.alert import Alert
from src.schemas.alert_schema import AlertResponse


def get_user_alerts(current_user: User, db: Session) -> list[AlertResponse]:
    alerts = (
        db.query(Alert)
        .filter(Alert.user_id == current_user.id)
        .order_by(Alert.created_at.desc())
        .all()
    )
    return [AlertResponse.model_validate(a) for a in alerts]


def mark_alert_as_read(alert_id: int, current_user: User, db: Session) -> dict:
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id, Alert.user_id == current_user.id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    alert.is_read = True
    db.commit()
    return {"status": "success", "id": alert_id, "is_read": True}

