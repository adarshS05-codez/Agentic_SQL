from pathlib import Path
from typing import TypedDict, Any
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableConfig

from src.services.file_service import parse_file_to_dataframe
from src.services.profiling_service import profile_dataframe
from src.services.validation_service import validate_dataset_quality
from src.services.schema_validation_service import validate_schema_proposals
from src.services import schema_service
from src.agents.schema_understanding_agent import infer_schema_with_agent


class IngestionState(TypedDict, total=False):
    """Shared state for the optional CSV ingestion and schema-understanding workflow."""
    user_id: int
    batch_id: int
    file_path: str
    profile: dict[str, Any]
    quality: dict[str, Any]
    validated_schema: dict[str, Any]


def _profile_node(state: IngestionState) -> dict:
    """Step 1: Parse the preserved CSV and compute factual profile + quality score."""
    df = parse_file_to_dataframe(Path(state["file_path"]))
    return {
        "profile": profile_dataframe(df),
        "quality": validate_dataset_quality(df),
    }


def _infer_and_validate_node(state: IngestionState) -> dict:
    """Step 2: Run Schema Understanding Agent and enforce ambiguity rules."""
    proposal = infer_schema_with_agent(state["profile"])
    validated = validate_schema_proposals(proposal, state["profile"].get("columns", []))
    return {"validated_schema": validated}


def _persist_schema_node(state: IngestionState, config: RunnableConfig) -> dict:
    """Step 3: Persist physical profile and inferred column meanings to PostgreSQL."""
    db = config["configurable"]["db"]
    schema_service.save_inferred_schema(
        db=db,
        batch_id=state["batch_id"],
        user_id=state["user_id"],
        physical_profile=state["profile"],
        validated_schema=state["validated_schema"],
    )
    return {}


def build_ingestion_graph():
    """Builds the deterministic-plus-LLM ingestion graph: profile -> infer_validate -> persist."""
    graph = StateGraph(IngestionState)
    graph.add_node("profile", _profile_node)
    graph.add_node("infer_validate", _infer_and_validate_node)
    graph.add_node("persist", _persist_schema_node)

    graph.add_edge(START, "profile")
    graph.add_edge("profile", "infer_validate")
    graph.add_edge("infer_validate", "persist")
    graph.add_edge("persist", END)
    return graph.compile()


ingestion_app = build_ingestion_graph()
