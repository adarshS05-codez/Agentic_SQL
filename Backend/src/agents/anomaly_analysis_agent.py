import json
from langchain_core.runnables import RunnableConfig

from src.agents.llm_factory import run_specialist_loop
from src.agents.tools.analytics_tools import build_analytics_tools
from src.orchestration.state import InvestigationState
from src.services.analytics_service import calculate_statistics, analyze_query_results

# Short system instruction to keep token usage low on free-tier LLMs
ANOMALY_SYSTEM_PROMPT = (
    "You are the Cereon Anomaly & Analytics Investigator. "
    "Call analyze_query_results_tool and/or calculate_statistics_tool to find statistical outliers or shifts. "
    "Explain root-cause evidence concisely and give 2-3 actionable recommendations."
)


def anomaly_analysis_node(state: InvestigationState, config: RunnableConfig) -> dict:
    """LangGraph node for the Anomaly Analysis specialist.
    Inspects SQL query results or the full authorized dataset for outliers,
    and returns structured findings back to the shared graph state.
    """
    # Step 1: Extract trusted runtime context (DB session, user_id, dataset_id) and prior SQL rows from state
    db = config["configurable"]["db"]
    user_id = state["user_id"]
    dataset_id = state["dataset_id"]
    query = state.get("user_query", "")
    anomaly_ctx = state.get("anomaly_context")
    sql_rows = (state.get("sql_result") or {}).get("rows") or []

    # Step 2: Build thin context-bound analytics tools; `sink` captures raw structured tool output
    sink: dict = {}
    tools = build_analytics_tools(
        user_id=user_id,
        dataset_id=dataset_id,
        db=db,
        shared_rows=sql_rows or None,
        result_sink=sink,
        anomaly_context=anomaly_ctx,
    )

    # Step 3: Run the bounded LangGraph ToolNode loop so the LLM chooses and executes tools (max 3 hops)
    ctx_text = f"\nAnomaly Context: {json.dumps(anomaly_ctx)}" if anomaly_ctx else ""
    answer = run_specialist_loop(
        system_prompt=ANOMALY_SYSTEM_PROMPT,
        user_prompt=f"Question: {query}{ctx_text}",
        tools=tools,
        max_steps=3,
        max_tokens=500,
    )

    # Step 4: Deterministic fallback — if the LLM skipped calling a tool or failed, run analytics directly
    anomaly_res = sink.get("anomaly")
    if anomaly_res is None:
        anomaly_res = analyze_query_results(sql_rows) if sql_rows else calculate_statistics(dataset_id, user_id, db)

    if not answer:
        count = len(anomaly_res.get("anomalies", [])) if isinstance(anomaly_res, dict) else 0
        answer = f"Anomaly check completed. Flagged {count} unusual outlier pattern(s)."

    # Step 5: Return partial state update so LangGraph merges results and marks this specialist done
    return {
        "anomaly_result": anomaly_res,
        "completed_agents": ["anomaly_analysis"],
        "specialist_outputs": [{"agent": "anomaly_analysis", "summary": answer}],
    }
