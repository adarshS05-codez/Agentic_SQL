from pathlib import Path
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from src.models.import_batch import ImportBatch
from src.services.file_service import parse_file_to_dataframe
from src.services.profiling_service import profile_dataframe
from src.services.validation_service import validate_dataset_quality
from src.services.schema_validation_service import validate_schema_proposals
from src.services import schema_service
from src.agents.schema_understanding_agent import infer_schema_with_agent


def process_universal_import(
    db: Session,
    user_id: int,
    file_path: Path,
    original_filename: str,
) -> tuple[ImportBatch, dict]:
    """Deterministic upload -> parse -> profile (raw preserved) -> Schema Understanding -> validate -> persist metadata."""
    batch = ImportBatch(
        user_id=user_id,
        file_name=original_filename,
        file_path=str(file_path),
        total_rows=0,
        successful_rows=0,
        rejected_rows=0,
        status="processing",
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)

    try:
        # 1. Read original upload safely without mutating/overwriting source file
        df = parse_file_to_dataframe(file_path)
        raw_rows = len(df)
        batch.total_rows = raw_rows

        # 2. Factual profiling + quality check on original data
        profile = profile_dataframe(df)
        quality = validate_dataset_quality(df)

        # 3. Schema Understanding Agent + validation + DB persistence
        proposal = infer_schema_with_agent(profile)
        validated_schema = validate_schema_proposals(proposal, profile.get("columns", []))
        schema_service.save_inferred_schema(
            db=db,
            batch_id=batch.id,
            user_id=user_id,
            physical_profile=profile,
            validated_schema=validated_schema,
        )

        batch.successful_rows = raw_rows
        batch.rejected_rows = 0
        batch.status = "completed"
        db.commit()
        db.refresh(batch)

        ambiguous_names = [c["name"] for c in validated_schema["ambiguous_columns"]]
        semantics_compat = {
            "domain": validated_schema["domain"],
            "domain_confidence": validated_schema["domain_confidence"],
            "column_roles": validated_schema["columns"],
            "ambiguous_columns": ambiguous_names,
            "has_ambiguity": validated_schema["clarification_needed"],
            "clarification_prompt": (
                f"Columns {ambiguous_names} need clarification. Please confirm their business meaning."
                if ambiguous_names else None
            ),
        }

        result_payload = {
            "batch": {
                "id": batch.id,
                "file_name": batch.file_name,
                "total_rows": batch.total_rows,
                "successful_rows": batch.successful_rows,
                "rejected_rows": batch.rejected_rows,
                "status": batch.status,
                "uploaded_at": batch.uploaded_at.isoformat(),
            },
            "profile": profile,
            "semantics": semantics_compat,
            "schema": validated_schema,
            "quality": quality,
            "summary": (
                f"Dataset contains {profile.get('total_rows', 0)} rows and {profile.get('total_columns', 0)} columns. "
                f"Inferred domain: {validated_schema['domain']} ({validated_schema['domain_confidence']:.0%}). "
                f"Quality score: {quality.get('quality_score', 100)}/100."
            ),
        }
        return batch, result_payload

    except HTTPException:
        db.rollback()
        batch.status = "failed"
        db.commit()
        raise
    except Exception as e:
        db.rollback()
        batch.status = "failed"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process dataset: {e}",
        )


def get_user_import_history(db: Session, user_id: int) -> list[ImportBatch]:
    return (
        db.query(ImportBatch)
        .filter(ImportBatch.user_id == user_id)
        .order_by(ImportBatch.uploaded_at.desc())
        .all()
    )


def get_user_import_batch(db: Session, user_id: int, batch_id: int) -> ImportBatch:
    batch = (
        db.query(ImportBatch)
        .filter(ImportBatch.id == batch_id, ImportBatch.user_id == user_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import batch not found")
    return batch
