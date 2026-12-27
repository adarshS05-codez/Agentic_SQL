from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database.session import get_db
from src.middleware.auth_middleware import get_current_user
from src.models.user import User
from src.controllers import investigation_controller
from src.controllers.investigation_controller import AskQuestionRequest

router = APIRouter(prefix="/api/investigations", tags=["investigation"])


@router.post("/ask")
def ask_question(
    data: AskQuestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return investigation_controller.ask_analytics_question(
        data.query, current_user, db, dataset_id=data.dataset_id
    )


@router.post("/{anomaly_id}/run")
def run_investigation(
    anomaly_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return investigation_controller.run_investigation(anomaly_id, current_user, db)


@router.get("/{investigation_id}")
def get_investigation(
    investigation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return investigation_controller.get_investigation_detail(investigation_id, current_user, db)


@router.get("")
def list_investigations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return investigation_controller.list_investigations(current_user, db)


@router.delete("/{investigation_id}")
def delete_investigation(
    investigation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return investigation_controller.delete_investigation(investigation_id, current_user, db)
