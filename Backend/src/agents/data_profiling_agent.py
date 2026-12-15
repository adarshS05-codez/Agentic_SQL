from langchain_core.runnables import RunnableConfig

from src.agents.llm_factory import run_specialist_loop
from src.agents.tools.schema_tools import build_schema_tools
from src.orchestration.state import InvestigationState
from src.services.profiling_service import get_dataset_profile, format_compact_profile_for_llm

PROFILING_SYSTEM_PROMPT = (
    "You are the Cereon Data Profiling Specialist. "
    "Use your tools to inspect factual row counts, nulls, duplicates, and column types. "
    "Never guess numbers. Answer concisely based only on tool outputs."
)


def data_profiling_node(state: InvestigationState, config: RunnableConfig) -> dict:
    """LangGraph node for the Data Profiling Specialist.
    Answers structural dataset questions (row count, missing values, duplicates, column types)
    using trusted profile and schema tools.
    """
    # Step 1: Extract trusted runtime context and user query
    db = config["configurable"]["db"]
    user_id = state["user_id"]
    dataset_id = state["dataset_id"]
    query = state.get("user_query", "")

    # Step 2: Build thin schema/profile tools bound to this user and dataset
    tools = build_schema_tools(user_id=user_id, dataset_id=dataset_id, db=db)

    # Step 3: Run bounded ToolNode loop so the LLM inspects factual profile data (max 2 hops)
    answer = run_specialist_loop(
        system_prompt=PROFILING_SYSTEM_PROMPT,
        user_prompt=f"Question: {query}",
        tools=tools,
        max_steps=2,
        max_tokens=400,
    )

    # Step 4: Load deterministic profile summary for state persistence and fallback text
    profile = get_dataset_profile(dataset_id=dataset_id, user_id=user_id, db=db)
    if not answer:
        answer = f"Dataset summary:\n{format_compact_profile_for_llm(profile)}"

    # Step 5: Return compact profile metadata and mark this specialist completed
    return {
        "profile_summary": {
            "total_rows": profile.get("total_rows", 0),
            "total_columns": profile.get("total_columns", 0),
            "duplicate_rows": profile.get("duplicate_rows", 0),
        },
        "profiling_result": {"answer": answer},
        "completed_agents": ["data_profiling"],
        "specialist_outputs": [{"agent": "data_profiling", "summary": answer}],
    }
