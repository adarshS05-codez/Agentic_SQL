from typing import Any
from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from src.orchestration.state import InvestigationState
from src.agents.supervisor_agent import supervisor_node, route_next_step
from src.agents.data_profiling_agent import data_profiling_node
from src.agents.sql_analyst_agent import sql_analyst_node
from src.agents.anomaly_analysis_agent import anomaly_analysis_node
from src.agents.visualization_agent import visualization_node
from src.agents.response_agent import clarification_node, response_aggregator_node


def build_investigation_graph():
    """Builds and compiles the outer Supervisor-based LangGraph workflow."""
    graph = StateGraph(InvestigationState)

    # Step 1: Register Supervisor, Specialist nodes, Clarification, and Aggregator
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("data_profiling", data_profiling_node)
    graph.add_node("sql_analyst", sql_analyst_node)
    graph.add_node("anomaly_analysis", anomaly_analysis_node)
    graph.add_node("visualization", visualization_node)
    graph.add_node("clarification", clarification_node)
    graph.add_node("response", response_aggregator_node)

    # Step 2: Always enter at the Supervisor node for intent & route classification
    graph.add_edge(START, "supervisor")

    # Step 3: Conditional routing map (executes only the specialists selected by Supervisor)
    route_map = {
        "data_profiling": "data_profiling",
        "sql_analyst": "sql_analyst",
        "anomaly_analysis": "anomaly_analysis",
        "visualization": "visualization",
        "clarification": "clarification",
        "response": "response",
    }

    graph.add_conditional_edges("supervisor", route_next_step, route_map)
    graph.add_conditional_edges("data_profiling", route_next_step, route_map)
    graph.add_conditional_edges("sql_analyst", route_next_step, route_map)
    graph.add_conditional_edges("anomaly_analysis", route_next_step, route_map)
    graph.add_conditional_edges("visualization", route_next_step, route_map)

    # Step 4: Terminal nodes end the graph run
    graph.add_edge("clarification", END)
    graph.add_edge("response", END)

    return graph.compile()


investigation_app = build_investigation_graph()


def run_investigation_graph(
    user_query: str,
    user_id: int,
    dataset_id: int,
    db: Session,
    anomaly_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Entrypoint called by FastAPI controller to run the multi-agent investigation graph."""
    # Step 1: Seed initial state with trusted user/dataset IDs
    initial_state: InvestigationState = {
        "user_query": user_query,
        "user_id": user_id,
        "dataset_id": dataset_id,
        "anomaly_context": anomaly_context,
        "completed_agents": [],
        "specialist_outputs": [],
        "errors": [],
    }

    # Step 2: Pass DB session via LangGraph `configurable` and cap recursion_limit for safety
    return investigation_app.invoke(
        initial_state,
        config={"configurable": {"db": db}, "recursion_limit": 15},
    )
