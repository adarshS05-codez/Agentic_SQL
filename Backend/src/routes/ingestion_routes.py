from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session

from src.database.session import get_db
from src.middleware.auth_middleware import get_current_user
from src.models.user import User
from src.schemas.ingestion_schema import ImportBatchResponse
from src.controllers import ingestion_controller

router = APIRouter(prefix="/api/ingestion", tags=["ingestion"])


@router.post("/upload")
def upload_data(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return ingestion_controller.upload_business_data(file, current_user, db)


@router.get("/history", response_model=list[ImportBatchResponse])
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return ingestion_controller.get_import_history(current_user, db)


@router.get("/{batch_id}", response_model=ImportBatchResponse)
def get_batch(
    batch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return ingestion_controller.get_import_batch_detail(batch_id, current_user, db)
