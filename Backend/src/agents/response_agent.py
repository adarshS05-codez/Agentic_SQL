from langchain_core.messages import SystemMessage, HumanMessage

from src.agents.llm_factory import get_llm
from src.orchestration.state import InvestigationState

RESPONSE_SYSTEM_PROMPT = (
    "Combine specialist findings into one concise, evidence-backed answer (max 180 words). "
    "Cite exact numbers from the specialist outputs. Do not invent facts."
)


def clarification_node(state: InvestigationState) -> dict:
    """Terminal node reached when ambiguous dataset columns require user confirmation."""
    prompt = state.get("clarification_prompt") or "Dataset schema has ambiguous columns. Please confirm their meanings."
    return {"final_answer": prompt}


def response_aggregator_node(state: InvestigationState) -> dict:
    """Combines findings from all executed specialist agents into one final user response."""
    # Step 1: Collect all specialist summaries accumulated in shared state
    outputs = state.get("specialist_outputs") or []
    if not outputs:
        return {"final_answer": "No specialist output was produced for this request."}

    # Step 2: Token optimization — if only one specialist ran, return its grounded answer directly
    if len(outputs) == 1:
        return {"final_answer": outputs[0].get("summary", "")}

    # Step 3: Merge multiple specialist outputs using the LLM (with plain concatenation fallback)
    combined_text = "\n\n".join(
        f"[{o.get('agent', 'specialist')}]: {o.get('summary', '')}" for o in outputs
    )

    llm = get_llm(max_tokens=350, temperature=0.1)
    if llm is not None:
        try:
            resp = llm.invoke([
                SystemMessage(content=RESPONSE_SYSTEM_PROMPT),
                HumanMessage(content=f"Question: {state.get('user_query', '')}\n\nFindings:\n{combined_text}"),
            ])
            if resp.content and resp.content.strip():
                return {"final_answer": resp.content.strip()}
        except Exception:
            pass

    return {"final_answer": combined_text}
