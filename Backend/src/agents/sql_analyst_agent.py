from langchain_core.runnables import RunnableConfig

from src.agents.llm_factory import run_specialist_loop
from src.agents.tools.sql_tools import build_sql_tools
from src.orchestration.state import InvestigationState

SQL_SYSTEM_PROMPT = (
    "You are the Cereon SQL Analyst. Write safe DuckDB read-only SELECT queries on table 'dataset' "
    "using execute_sql_query_tool. Use double quotes for column names if needed. "
    "Always summarize exact numbers returned by SQL. Never invent data."
)


def sql_analyst_node(state: InvestigationState, config: RunnableConfig) -> dict:
    """LangGraph node for the SQL Analyst Specialist.
    Consults the compact schema already in state, generates safe DuckDB SELECT queries,
    and executes them through the AST-validated SQL execution tool.
    """
    # Step 1: Extract trusted runtime context, user query, and pre-formatted schema
    db = config["configurable"]["db"]
    user_id = state["user_id"]
    dataset_id = state["dataset_id"]
    query = state.get("user_query", "")
    compact_schema = state.get("compact_schema", "")

    # Step 2: Create context-bound SQL tools; `sink` stores the last successful SQL table result
    sink: dict = {}
    tools = build_sql_tools(user_id=user_id, dataset_id=dataset_id, db=db, result_sink=sink)

    # Step 3: Run bounded ToolNode loop so the LLM writes and executes DuckDB SQL (max 3 hops)
    user_prompt = f"Schema:\n{compact_schema}\n\nUser Question: {query}"
    answer = run_specialist_loop(
        system_prompt=SQL_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        tools=tools,
        max_steps=3,
        max_tokens=500,
    )

    # Step 4: Provide a safe deterministic message if LLM synthesis returned empty text
    sql_res = sink.get("last_sql", {})
    if not answer:
        if sql_res.get("ok"):
            answer = f"Executed SQL ({sql_res.get('row_count', 0)} rows returned)."
        else:
            answer = "Could not execute an SQL answer for this query."

    # Step 5: Save SQL rows in state so downstream specialists (Anomaly / Visualization) can reuse them
    return {
        "sql_result": sql_res,
        "completed_agents": ["sql_analyst"],
        "specialist_outputs": [{"agent": "sql_analyst", "summary": answer, "sql": sql_res.get("sql")}],
    }
