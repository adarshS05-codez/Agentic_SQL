from fastapi import UploadFile
from sqlalchemy.orm import Session

from src.models.user import User
from src.schemas.ingestion_schema import IngestionResult, ImportBatchResponse
from src.services.file_service import save_uploaded_file
from src.services import ingestion_service


def upload_business_data(file: UploadFile, current_user: User, db: Session) -> dict:
    file_path, filename = save_uploaded_file(file)
    batch, result = ingestion_service.process_universal_import(db, current_user.id, file_path, filename)
    return result


def get_import_history(current_user: User, db: Session) -> list[ImportBatchResponse]:
    batches = ingestion_service.get_user_import_history(db, current_user.id)
    return [ImportBatchResponse.model_validate(b) for b in batches]


def get_import_batch_detail(batch_id: int, current_user: User, db: Session) -> ImportBatchResponse:
    batch = ingestion_service.get_user_import_batch(db, current_user.id, batch_id)
    return ImportBatchResponse.model_validate(batch)
