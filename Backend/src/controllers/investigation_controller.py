from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.models.user import User
from src.services import investigation_service


class AskQuestionRequest(BaseModel):
    query: str
    dataset_id: int | None = None


def run_investigation(anomaly_id: int, current_user: User, db: Session) -> dict:
    return investigation_service.execute_anomaly_investigation(db, current_user.id, anomaly_id)


def ask_analytics_question(
    query: str,
    current_user: User,
    db: Session,
    dataset_id: int | None = None,
) -> dict:
    return investigation_service.execute_analytics_question(db, current_user.id, query, dataset_id=dataset_id)


def get_investigation_detail(investigation_id: int, current_user: User, db: Session) -> dict:
    return investigation_service.get_investigation_detail_for_user(db, current_user.id, investigation_id)


def list_investigations(current_user: User, db: Session) -> list[dict]:
    return investigation_service.list_investigations_with_context(db, current_user.id)


def delete_investigation(investigation_id: int, current_user: User, db: Session) -> dict:
    return investigation_service.remove_investigation_for_user(db, current_user.id, investigation_id)
