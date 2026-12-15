from typing import Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from src.models.dataset_schema import DatasetSchema
from src.models.import_batch import ImportBatch
from src.schemas.dataset_schema import ClarificationAnswer


def save_inferred_schema(
    db: Session,
    batch_id: int,
    user_id: int,
    physical_profile: dict,
    validated_schema: dict,
) -> DatasetSchema:
    record = (
        db.query(DatasetSchema)
        .filter(DatasetSchema.batch_id == batch_id, DatasetSchema.user_id == user_id)
        .first()
    )
    clarification_needed = bool(validated_schema.get("clarification_needed", False))
    schema_status = "needs_clarification" if clarification_needed else "inferred"

    if not record:
        record = DatasetSchema(
            batch_id=batch_id,
            user_id=user_id,
            domain=validated_schema.get("domain", "General"),
            domain_confidence=validated_schema.get("domain_confidence", 0.5),
            physical_profile=physical_profile,
            inferred_columns=validated_schema.get("columns", []),
            confirmed_columns={},
            clarification_needed=clarification_needed,
            status=schema_status,
        )
        db.add(record)
    else:
        record.domain = validated_schema.get("domain", record.domain)
        record.domain_confidence = validated_schema.get("domain_confidence", record.domain_confidence)
        record.physical_profile = physical_profile
        record.inferred_columns = validated_schema.get("columns", [])
        record.clarification_needed = clarification_needed
        if record.status != "confirmed":
            record.status = schema_status

    db.commit()
    db.refresh(record)
    return record


def get_dataset_schema(dataset_id: int, user_id: int, db: Session) -> dict[str, Any]:
    """Return authorized dataset physical & semantic schema (merging confirmed meanings over inferred)."""
    batch = (
        db.query(ImportBatch)
        .filter(ImportBatch.id == dataset_id, ImportBatch.user_id == user_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found or access denied.")

    record = (
        db.query(DatasetSchema)
        .filter(DatasetSchema.batch_id == dataset_id, DatasetSchema.user_id == user_id)
        .first()
    )
    if not record:
        return {
            "batch_id": dataset_id,
            "file_name": batch.file_name,
            "domain": "General",
            "domain_confidence": 0.5,
            "clarification_needed": False,
            "status": "missing",
            "columns": [],
            "ambiguous_columns": [],
        }

    confirmed = record.confirmed_columns or {}
    merged_columns = []
    ambiguous_columns = []

    for col in record.inferred_columns or []:
        c = dict(col)
        user_entry = confirmed.get(c["name"])
        if user_entry:
            c["confirmed_meaning"] = user_entry.get("meaning")
            c["proposed_meaning"] = user_entry.get("meaning")
            if user_entry.get("role"):
                c["inferred_role"] = user_entry["role"]
            c["status"] = "confirmed"
            c["needs_clarification"] = False
        else:
            c["confirmed_meaning"] = None
            if c.get("needs_clarification"):
                ambiguous_columns.append(c)
        merged_columns.append(c)

    return {
        "batch_id": record.batch_id,
        "file_name": batch.file_name,
        "domain": record.domain,
        "domain_confidence": record.domain_confidence,
        "clarification_needed": len(ambiguous_columns) > 0,
        "status": "confirmed" if len(ambiguous_columns) == 0 and confirmed else record.status,
        "columns": merged_columns,
        "ambiguous_columns": ambiguous_columns,
    }


def save_column_meaning(
    dataset_id: int,
    user_id: int,
    column_name: str,
    meaning: str,
    db: Session,
    role: str | None = None,
) -> dict[str, Any]:
    record = (
        db.query(DatasetSchema)
        .filter(DatasetSchema.batch_id == dataset_id, DatasetSchema.user_id == user_id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schema not found for dataset.")

    confirmed = dict(record.confirmed_columns or {})
    confirmed[column_name] = {
        "meaning": meaning.strip(),
        "role": role,
    }
    record.confirmed_columns = confirmed

    # Check if any ambiguous column remains unconfirmed
    remaining = [
        c["name"] for c in (record.inferred_columns or [])
        if c.get("needs_clarification") and c["name"] not in confirmed
    ]
    record.clarification_needed = len(remaining) > 0
    record.status = "needs_clarification" if remaining else "confirmed"

    db.commit()
    db.refresh(record)
    return get_dataset_schema(dataset_id, user_id, db)


def confirm_dataset_schema(
    dataset_id: int,
    user_id: int,
    answers: list[ClarificationAnswer],
    db: Session,
) -> dict[str, Any]:
    for ans in answers:
        final_meaning = (
            ans.custom_text.strip()
            if ans.meaning.lower() == "other" and ans.custom_text
            else ans.meaning.strip()
        )
        save_column_meaning(
            dataset_id=dataset_id,
            user_id=user_id,
            column_name=ans.column_name,
            meaning=final_meaning,
            db=db,
            role=ans.role,
        )
    return get_dataset_schema(dataset_id, user_id, db)


def format_compact_schema_for_llm(schema_data: dict[str, Any]) -> str:
    """Create a token-compact table schema summary for SQL/Specialist prompts."""
    lines = [
        f"Table: dataset | Domain: {schema_data.get('domain', 'General')}",
        "Columns:",
    ]
    for col in schema_data.get("columns", []):
        meaning = col.get("confirmed_meaning") or col.get("proposed_meaning") or col.get("inferred_role", "unknown")
        status_tag = "confirmed" if col.get("confirmed_meaning") else col.get("status", "inferred")
        samples = ", ".join(str(v) for v in col.get("sample_values", [])[:3])
        lines.append(
            f"- {col['name']} ({col.get('physical_type', 'str')}, role={col.get('inferred_role', 'unknown')}, {status_tag}: {meaning}) samples=[{samples}]"
        )
    return "\n".join(lines)
