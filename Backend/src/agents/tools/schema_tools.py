import json
from langchain_core.tools import tool
from sqlalchemy.orm import Session

from src.services.profiling_service import get_dataset_profile, format_compact_profile_for_llm
from src.services.schema_service import (
    get_dataset_schema,
    save_column_meaning,
    format_compact_schema_for_llm,
)


def build_schema_tools(user_id: int, dataset_id: int, db: Session) -> list:
    """Factory that builds thin schema/profile tool wrappers.
    Trusted `user_id`, `dataset_id`, and `db` are locked in closure so the LLM cannot forge IDs.
    """

    @tool
    def get_dataset_profile_tool() -> str:
        """Return compact factual profile (row count, column types, nulls, sample values, numeric stats) for the dataset."""
        # Step 1: Delegate profiling to deterministic profiling_service
        profile = get_dataset_profile(dataset_id=dataset_id, user_id=user_id, db=db)
        # Step 2: Format into a compact summary to minimize LLM token usage
        return format_compact_profile_for_llm(profile)

    @tool
    def get_dataset_schema_tool() -> str:
        """Return the saved physical and semantic schema (confirmed and inferred column meanings)."""
        # Step 1: Fetch merged schema (confirmed + inferred) from PostgreSQL via schema_service
        schema = get_dataset_schema(dataset_id=dataset_id, user_id=user_id, db=db)
        return format_compact_schema_for_llm(schema)

    @tool
    def save_column_meaning_tool(column_name: str, meaning: str, role: str = "") -> str:
        """Persist a confirmed business meaning and optional role for a dataset column."""
        # Step 1: Persist confirmed meaning via schema_service
        updated = save_column_meaning(
            dataset_id=dataset_id,
            user_id=user_id,
            column_name=column_name,
            meaning=meaning,
            db=db,
            role=role or None,
        )
        return json.dumps({"ok": True, "status": updated["status"], "column": column_name})

    return [get_dataset_profile_tool, get_dataset_schema_tool, save_column_meaning_tool]
