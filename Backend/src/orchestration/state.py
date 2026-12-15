from typing import Annotated, Any, TypedDict


def _merge_lists(left: list | None, right: list | None) -> list:
    """Reducer function that safely appends concurrent or sequential list updates in LangGraph state."""
    return (left or []) + (right or [])


class InvestigationState(TypedDict, total=False):
    """Shared typed state passed across the Supervisor, Specialist nodes, and Aggregator."""
    # Request & trusted backend context (never supplied by LLM)
    user_query: str
    user_id: int
    dataset_id: int

    # Supervisor routing decision
    intent: str
    selected_agents: list[str]
    completed_agents: Annotated[list[str], _merge_lists]

    # Schema context (compact summary avoids dumping raw CSV data into prompts)
    dataset_schema: dict[str, Any]
    compact_schema: str

    # Structured specialist outputs
    profile_summary: dict[str, Any]
    sql_result: dict[str, Any]
    profiling_result: dict[str, Any]
    anomaly_result: dict[str, Any]
    visualization_result: dict[str, Any]
    anomaly_context: dict[str, Any] | None
    specialist_outputs: Annotated[list[dict[str, Any]], _merge_lists]

    # Clarification & error handling
    clarification_needed: bool
    clarification_prompt: str
    errors: Annotated[list[str], _merge_lists]

    # Final aggregated answer returned to API caller
    final_answer: str
