from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database.session import get_db
from src.middleware.auth_middleware import get_current_user
from src.models.user import User
from src.schemas.alert_schema import AlertResponse
from src.controllers import alert_controller

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertResponse])
def get_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return alert_controller.get_user_alerts(current_user, db)


@router.patch("/{alert_id}/read")
def mark_read(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return alert_controller.mark_alert_as_read(alert_id, current_user, db)
