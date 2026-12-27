from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database.session import get_db
from src.middleware.auth_middleware import get_current_user
from src.models.user import User
from src.controllers import monitoring_controller

router = APIRouter(prefix="/api/monitoring", tags=["monitoring"])


@router.get("/overview")
def get_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return monitoring_controller.get_business_overview(current_user, db)


@router.get("/sales-trends")
def get_sales_trends(
    period: str = "daily",
    metric: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return monitoring_controller.get_sales_trends(current_user, db, period, metric or None)


@router.post("/run-detection")
def run_detection(
    batch_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return monitoring_controller.run_anomaly_detection_controller(current_user, db, batch_id=batch_id)


@router.get("/results")
def get_results(
    batch_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return monitoring_controller.get_monitoring_results(current_user, db, batch_id=batch_id)


@router.get("/custom-chart")
def get_custom_chart(
    x_col: str = "",
    y_col: str = "",
    agg: str = "sum",
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return monitoring_controller.get_custom_chart(
        current_user, db, x_col=x_col or None, y_col=y_col or None, agg=agg, limit=limit
    )
