from typing import Literal
from pydantic import BaseModel, Field


class ColumnProposal(BaseModel):
    name: str
    physical_type: str = "string"
    inferred_role: Literal["id", "metric", "dimension", "date", "status", "text", "unknown"] = "unknown"
    proposed_meaning: str = "unknown"
    description: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    needs_clarification: bool = False
    clarification_options: list[str] = Field(default_factory=list)
    status: Literal["inferred", "confirmed", "unknown"] = "inferred"


class SchemaInferenceOutput(BaseModel):
    domain: str = "General"
    domain_confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    columns: list[ColumnProposal] = Field(default_factory=list)


class ClarificationAnswer(BaseModel):
    column_name: str
    meaning: str
    role: str | None = None
    custom_text: str | None = None


class SchemaConfirmRequest(BaseModel):
    answers: list[ClarificationAnswer]


class DatasetSchemaResponse(BaseModel):
    batch_id: int
    domain: str
    domain_confidence: float
    clarification_needed: bool
    status: str
    columns: list[dict]
    ambiguous_columns: list[dict]
