from langchain_core.runnables import RunnableConfig

from src.agents.llm_factory import run_specialist_loop
from src.agents.tools.visualization_tools import build_visualization_tools
from src.orchestration.state import InvestigationState
from src.services.visualization_service import create_chart_data

VIZ_SYSTEM_PROMPT = (
    "You are the Cereon Visualization Specialist. "
    "Call create_chart_data_tool with appropriate chart_type ('bar'|'line'|'pie'), x_key, y_key, and title."
)


def visualization_node(state: InvestigationState, config: RunnableConfig) -> dict:
    """LangGraph node for the Visualization Specialist.
    Converts SQL result rows from shared state into a compact Recharts-ready payload.
    """
    # Step 1: Check whether upstream SQL Analyst produced rows to visualize
    sql_rows = (state.get("sql_result") or {}).get("rows") or []
    if not sql_rows:
        return {
            "visualization_result": {"ok": False, "error": "No tabular rows available to chart."},
            "completed_agents": ["visualization"],
            "specialist_outputs": [{"agent": "visualization", "summary": "Skipped chart: no tabular query rows available."}],
        }

    # Step 2: Build the visualization tool bound to those SQL rows
    sink: dict = {}
    tools = build_visualization_tools(shared_rows=sql_rows, result_sink=sink)
    cols = list(sql_rows[0].keys())

    # Step 3: Let the LLM choose chart type and axes (max 2 hops)
    answer = run_specialist_loop(
        system_prompt=VIZ_SYSTEM_PROMPT,
        user_prompt=f"Query: {state.get('user_query', '')}\nColumns: {cols}",
        tools=tools,
        max_steps=2,
        max_tokens=250,
    )

    # Step 4: Deterministic fallback if LLM skipped calling the chart tool
    chart = sink.get("chart") or create_chart_data(rows=sql_rows, title="Analysis Chart")
    summary = answer or f"Prepared {chart.get('chart_type', 'bar')} chart with {chart.get('points_count', 0)} point(s)."

    # Step 5: Store chart specification in state and mark this specialist done
    return {
        "visualization_result": chart,
        "completed_agents": ["visualization"],
        "specialist_outputs": [{"agent": "visualization", "summary": summary}],
    }
