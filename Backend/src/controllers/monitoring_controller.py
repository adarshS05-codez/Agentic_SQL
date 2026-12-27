from sqlalchemy.orm import Session

from src.models.user import User
from src.services import monitoring_service


def get_business_overview(current_user: User, db: Session) -> dict:
    return monitoring_service.get_business_overview(db, current_user.id)


def get_sales_trends(
    current_user: User,
    db: Session,
    period: str = "daily",
    metric_col: str | None = None,
) -> dict:
    return monitoring_service.get_sales_trends(db, current_user.id, period=period, metric_col=metric_col)


def run_anomaly_detection_controller(current_user: User, db: Session, batch_id: int | None = None) -> list[dict]:
    return monitoring_service.run_validation_for_dataset(db, current_user.id, batch_id=batch_id)


def get_monitoring_results(current_user: User, db: Session, batch_id: int | None = None) -> list[dict]:
    return monitoring_service.get_validation_results(db, current_user.id, batch_id=batch_id)


def get_custom_chart(
    current_user: User,
    db: Session,
    x_col: str | None = None,
    y_col: str | None = None,
    agg: str = "sum",
    limit: int = 10,
) -> dict:
    return monitoring_service.get_custom_chart(db, current_user.id, x_col=x_col, y_col=y_col, agg=agg, limit=limit)
