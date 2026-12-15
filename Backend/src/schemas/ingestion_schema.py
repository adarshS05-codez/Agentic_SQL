from datetime import datetime
from pydantic import BaseModel


class ImportBatchResponse(BaseModel):
    id: int
    file_name: str
    total_rows: int
    successful_rows: int
    rejected_rows: int
    status: str
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class ValidationError(BaseModel):
    row: int
    field: str
    message: str


class IngestionResult(BaseModel):
    batch: ImportBatchResponse
    errors: list[ValidationError] = []

