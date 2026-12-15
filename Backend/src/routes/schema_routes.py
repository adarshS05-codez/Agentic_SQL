from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database.session import get_db
from src.middleware.auth_middleware import get_current_user
from src.models.user import User
from src.schemas.dataset_schema import SchemaConfirmRequest
from src.services import schema_service

router = APIRouter(prefix="/api/schemas", tags=["schemas"])


@router.get("/{batch_id}")
def get_schema(
    batch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return schema_service.get_dataset_schema(dataset_id=batch_id, user_id=current_user.id, db=db)


@router.post("/{batch_id}/confirm")
def confirm_schema(
    batch_id: int,
    payload: SchemaConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return schema_service.confirm_dataset_schema(
        dataset_id=batch_id,
        user_id=current_user.id,
        answers=payload.answers,
        db=db,
    )
