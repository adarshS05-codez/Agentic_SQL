from pathlib import Path
import duckdb
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.models.import_batch import ImportBatch
from src.services.file_service import parse_file_to_dataframe


def get_authorized_batch(db: Session, user_id: int, dataset_id: int) -> ImportBatch:
    """Verify dataset ownership so no cross-user data access can occur."""
    batch = (
        db.query(ImportBatch)
        .filter(ImportBatch.id == dataset_id, ImportBatch.user_id == user_id)
        .first()
    )
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found or access denied.",
        )
    return batch


def get_duckdb_connection_for_dataset(db: Session, user_id: int, dataset_id: int) -> tuple[duckdb.DuckDBPyConnection, ImportBatch]:
    """Create an isolated in-memory DuckDB connection exposing ONLY the authorized original dataset as table 'dataset'."""
    batch = get_authorized_batch(db, user_id, dataset_id)
    file_path = Path(batch.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Original dataset file missing.")

    df = parse_file_to_dataframe(file_path)
    conn = duckdb.connect(database=":memory:")
    conn.register("_raw_df", df)
    conn.execute("CREATE TABLE dataset AS SELECT * FROM _raw_df")
    conn.unregister("_raw_df")
    conn.execute("SET enable_external_access = false")
    return conn, batch
