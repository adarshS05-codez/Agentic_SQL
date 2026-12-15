from datetime import datetime
from pydantic import BaseModel


class InvestigationResponse(BaseModel):
    id: int
    anomaly_id: int
    investigation_status: str
    explanation: str | None
    recommendations: list | None
    created_at: datetime

    model_config = {"from_attributes": True}

