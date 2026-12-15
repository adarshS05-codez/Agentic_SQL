import json
from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.runnables import RunnableConfig

from src.agents.llm_factory import get_llm
from src.orchestration.state import InvestigationState
from src.services.schema_service import get_dataset_schema, format_compact_schema_for_llm

# Fixed allow-list of valid specialist node names; prevents arbitrary LLM routing
ALLOWED_SPECIALISTS = {
    "data_profiling",
    "sql_analyst",
    "anomaly_analysis",
    "visualization",
}

SUPERVISOR_PROMPT = (
    "You are the Cereon Supervisor router. Pick ONLY the minimal ordered list of specialist(s) needed for the user query:\n"
    "- data_profiling: row counts, nulls, duplicates, column types, dataset summary\n"
    "- sql_analyst: totals, averages, filters, rankings, breakdowns, trends, specific records\n"
    "- anomaly_analysis: outliers, spikes, drops, unusual patterns, investigating an anomaly\n"
    "- visualization: ONLY when user asks for chart/plot/graph/trend visualization\n"
    "Keep the list minimal (usually 1-2 agents) to save compute. Never invent agent names."
)


class RouteDecision(BaseModel):
    intent: str = Field(default="analysis")
    selected_agents: list[Literal["data_profiling", "sql_analyst", "anomaly_analysis", "visualization"]]


def _deterministic_route(query: str, has_anomaly_ctx: bool) -> list[str]:
    """Keyword-based fallback router used when LLM routing is unavailable or fails."""
    q = (query or "").lower()
    if has_anomaly_ctx:
        return ["sql_analyst", "anomaly_analysis"] if any(w in q for w in ("trend", "breakdown", "why", "cause")) else ["anomaly_analysis"]

    selected: list[str] = []
    if any(w in q for w in ("how many rows", "row count", "columns", "null", "missing", "duplicate", "profile", "schema", "data quality")):
        selected.append("data_profiling")
    if any(w in q for w in ("total", "sum", "average", "avg", "top", "highest", "lowest", "count", "group", "by ", "trend", "monthly", "daily", "sales", "revenue", "salary", "show ")):
        if "sql_analyst" not in selected:
            selected.append("sql_analyst")
    if any(w in q for w in ("anomal", "outlier", "unusual", "spike", "drop", "fraud", "weird", "extreme")):
        if "sql_analyst" not in selected and any(w in q for w in ("monthly", "daily", "trend", "sales", "department", "category")):
            selected.append("sql_analyst")
        selected.append("anomaly_analysis")
    if any(w in q for w in ("chart", "plot", "graph", "visual")):
        selected.append("visualization")

    return selected or ["sql_analyst"]


def supervisor_node(state: InvestigationState, config: RunnableConfig) -> dict:
    """Graph-level Supervisor node.
    Reads the saved dataset schema, checks for unresolved ambiguous columns,
    and picks the minimal ordered list of specialist agents to run.
    """
    # Step 1: Load trusted runtime context and dataset schema from PostgreSQL
    db = config["configurable"]["db"]
    user_id = state["user_id"]
    dataset_id = state["dataset_id"]
    query = state.get("user_query", "")

    schema_data = state.get("dataset_schema") or get_dataset_schema(dataset_id=dataset_id, user_id=user_id, db=db)
    compact_schema = format_compact_schema_for_llm(schema_data)

    # Step 2: Pause and ask user for clarification if the query asks about an ambiguous column
    ambiguous_cols = [c for c in schema_data.get("ambiguous_columns", [])]
    q_lower = query.lower()
    referenced_ambig = [c for c in ambiguous_cols if c["name"].lower() in q_lower]
    if referenced_ambig and any(w in q_lower for w in ("what does", "mean", "meaning", "clarify")):
        col_names = ", ".join(c["name"] for c in referenced_ambig)
        return {
            "dataset_schema": schema_data,
            "compact_schema": compact_schema,
            "intent": "clarification",
            "selected_agents": [],
            "clarification_needed": True,
            "clarification_prompt": f"Column(s) [{col_names}] have ambiguous meaning. Please confirm via /api/schemas/{dataset_id}/confirm.",
        }

    # Step 3: Ask the Supervisor LLM (with tiny token budget) to classify intent & pick specialists
    has_anom = bool(state.get("anomaly_context"))
    llm = get_llm(max_tokens=180, temperature=0.0)
    selected: list[str] = []
    intent = "analysis"

    if llm is not None:
        # Send only column names (no raw CSV data) to keep Supervisor token usage minimal
        col_names_only = ", ".join(c["name"] for c in schema_data.get("columns", []))
        prompt = f"Columns: [{col_names_only}]\nHas anomaly context: {has_anom}\nQuery: {query}"
        try:
            structured = llm.with_structured_output(RouteDecision)
            decision = structured.invoke([
                SystemMessage(content=SUPERVISOR_PROMPT),
                HumanMessage(content=prompt),
            ])
            selected = [a for a in decision.selected_agents if a in ALLOWED_SPECIALISTS]
            intent = decision.intent
        except Exception:
            try:
                resp = llm.invoke([
                    SystemMessage(content=SUPERVISOR_PROMPT + ' Return JSON: {"intent": str, "selected_agents": [...]}'),
                    HumanMessage(content=prompt),
                ])
                raw = resp.content.strip().strip("`").removeprefix("json").strip()
                parsed = json.loads(raw)
                selected = [a for a in parsed.get("selected_agents", []) if a in ALLOWED_SPECIALISTS]
                intent = parsed.get("intent", "analysis")
            except Exception:
                selected = []

    # Step 4: Fall back to deterministic routing if LLM routing failed or returned empty
    if not selected:
        selected = _deterministic_route(query, has_anom)

    # Step 5: Enforce dependency execution order (profiling -> sql -> anomaly -> visualization)
    order = ["data_profiling", "sql_analyst", "anomaly_analysis", "visualization"]
    ordered_selected = [a for a in order if a in set(selected)]

    return {
        "dataset_schema": schema_data,
        "compact_schema": compact_schema,
        "intent": intent,
        "selected_agents": ordered_selected,
        "clarification_needed": False,
    }


def route_next_step(state: InvestigationState) -> str:
    """Conditional edge router: sends execution to clarification, the next pending specialist, or final response."""
    if state.get("clarification_needed"):
        return "clarification"

    completed = set(state.get("completed_agents") or [])
    for agent in state.get("selected_agents") or []:
        if agent not in completed:
            return agent
    return "response"
