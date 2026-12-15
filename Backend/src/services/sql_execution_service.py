import threading
from typing import Any
from sqlalchemy.orm import Session

from src.services.database_service import get_duckdb_connection_for_dataset
from src.utils.sql_validator import validate_read_only_sql, MAX_ROW_LIMIT

QUERY_TIMEOUT_SECONDS = 5.0


def _json_safe(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, (int, float, bool, str)):
        return val
    return str(val)


def execute_sql_query(user_id: int, dataset_id: int, sql: str, db: Session) -> dict[str, Any]:
    """Validate read-only SQL, enforce user/dataset isolation & timeout, and execute in DuckDB."""
    is_valid, safe_sql, error_msg = validate_read_only_sql(sql, allowed_tables={"dataset"})
    if not is_valid:
        return {"ok": False, "error": error_msg, "columns": [], "rows": [], "row_count": 0}

    conn, _ = get_duckdb_connection_for_dataset(db, user_id, dataset_id)
    timer = threading.Timer(QUERY_TIMEOUT_SECONDS, conn.interrupt)
    timer.start()
    try:
        cursor = conn.execute(safe_sql)
        col_names = [desc[0] for desc in cursor.description] if cursor.description else []
        raw_rows = cursor.fetchmany(MAX_ROW_LIMIT)
        rows = [
            {col: _json_safe(val) for col, val in zip(col_names, row)}
            for row in raw_rows
        ]
        return {
            "ok": True,
            "sql": safe_sql,
            "columns": col_names,
            "rows": rows,
            "row_count": len(rows),
            "truncated": len(rows) >= MAX_ROW_LIMIT,
        }
    except Exception as exc:
        return {"ok": False, "error": f"SQL execution error: {exc}", "columns": [], "rows": [], "row_count": 0}
    finally:
        timer.cancel()
        conn.close()
