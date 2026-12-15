import json
from langchain_core.tools import tool
from sqlalchemy.orm import Session

from src.services.schema_service import get_dataset_schema, format_compact_schema_for_llm
from src.services.sql_execution_service import execute_sql_query


def build_sql_tools(user_id: int, dataset_id: int, db: Session, result_sink: dict | None = None) -> list:
    """Factory that builds thin SQL tool wrappers bound to the authorized user dataset."""

    @tool
    def get_database_schema_tool() -> str:
        """Return the DuckDB table name ('dataset') and compact column meanings/types."""
        schema = get_dataset_schema(dataset_id=dataset_id, user_id=user_id, db=db)
        return format_compact_schema_for_llm(schema)

    @tool
    def execute_sql_query_tool(sql_query: str) -> str:
        """Execute a read-only DuckDB SELECT query against table 'dataset'. Keep queries concise with GROUP BY/LIMIT."""
        # Step 1: Run AST validation + read-only DuckDB query via sql_execution_service
        res = execute_sql_query(user_id=user_id, dataset_id=dataset_id, sql=sql_query, db=db)

        # Step 2: Store full result in `result_sink` for UI tables and downstream agents
        if result_sink is not None and res.get("ok"):
            result_sink["last_sql"] = res

        # Step 3: Send at most 30 rows back to the LLM to protect free-tier token limits
        compact = {
            "ok": res.get("ok"),
            "error": res.get("error"),
            "columns": res.get("columns", []),
            "row_count": res.get("row_count", 0),
            "rows": (res.get("rows") or [])[:30],
        }
        return json.dumps(compact, default=str)

    return [get_database_schema_tool, execute_sql_query_tool]
